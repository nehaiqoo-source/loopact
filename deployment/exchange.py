"""Account-bound exchanges. The caller owns a BEGIN IMMEDIATE transaction."""
import datetime as dt
import json
import secrets
import time
import os
import sys
import subprocess
import tempfile
from pathlib import Path
from skills import clean

# Local workspaces can calculate the same terms without a network runtime.
def agent_quotes(cycle):
    limits = [dict(hours=p['hours'], target=p.get('target',1), floor=p.get('floor',1)) for p in cycle]
    expected = [min(p['hours'], limits[(i+1)%len(cycle)]['target']) for i,p in enumerate(limits)]
    if not os.getenv('LOOPACT_DELEGATES'):
        return expected
    with tempfile.TemporaryDirectory() as folder:
        run = subprocess.run([sys.executable,'-B',str(Path(__file__).with_name('delegates.py').resolve())],
            input=json.dumps(limits), text=True, capture_output=True, timeout=22, cwd=folder,
            env={'HOME':folder,'PATH':os.defpath,'PYTHONPATH':os.pathsep.join(sys.path)})
    if run.returncode or not run.stdout.strip() or json.loads(run.stdout.splitlines()[-1]) != expected:
        raise ValueError('Agents could not confirm terms. Please retry.')
    return expected


PAGE, LOGO, VIDEO = 'Landing page', 'Logo design', 'Launch video'
SKILLS = (PAGE, LOGO, VIDEO)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def integer(value, low, high, field):
    require(type(value) is int and low <= value <= high,
            f'{field} must be a whole number from {low} to {high}.')
    return value


def utc_day():
    return dt.datetime.now(dt.timezone.utc).date()


def cutoff(day):
    return int(dt.datetime.fromisoformat(day).replace(tzinfo=dt.timezone.utc).timestamp()) + 86400


def setup(db):
    db.execute("""CREATE TABLE IF NOT EXISTS loop_listings (
        uid TEXT PRIMARY KEY, details TEXT NOT NULL, room TEXT NOT NULL,
        waiting INTEGER NOT NULL, updated INTEGER NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS loop_rooms (
        room TEXT PRIMARY KEY, state TEXT NOT NULL, expires INTEGER NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS loop_versions (
        revision INTEGER PRIMARY KEY, room TEXT, terms TEXT)""")


def version(db, state):
    terms = {k: state[k] for k in ('people', 'deadline', 'seconds', 'expires')}
    terms['effort'] = state.get('effort',[])
    return db.execute('INSERT INTO loop_versions(room,terms) VALUES (?,?)',
                      (state['room'], json.dumps(terms))).lastrowid


def listing(uid, name, data):
    offer = data.get('offer', PAGE)
    need = data.get('need', VIDEO)
    offer, need = clean(offer), clean(need)
    require(offer.casefold() != need.casefold(), 'Choose two different skills.')
    seconds = integer(data.get('seconds', 60), 1, 60, 'Video length')
    minimum = integer(data.get('minimum', min(seconds, 30)), 1, seconds, 'Minimum duration')
    hours = integer(data.get('hours', 5), 1, 168, 'Hours')
    target = integer(data.get('target',1),1,168,'Requested hours')
    floor = integer(data.get('floor',1),1,target,'Minimum hours')
    brief = data.get('brief','')
    require(isinstance(brief,str) and len(brief)<=220,'Keep the request under 221 characters.')
    deadline = data.get('deadline') or (utc_day() + dt.timedelta(days=7)).isoformat()
    require(isinstance(deadline, str) and len(deadline) == 10, 'Choose a deadline.')
    day = dt.date.fromisoformat(deadline)
    require(day.isoformat() == deadline and day >= utc_day(), 'Choose today or a later date.')
    return dict(id=uid, name=name, offer=offer, need=need, hours=hours, minimum=minimum,
                preferred=seconds, deadline=deadline, target=target, floor=floor,
                brief=brief.strip(), visible=data.get('visible') is True, note='Looking for compatible offers.')


def save_person(db, person, room='', waiting=True):
    db.execute('INSERT OR REPLACE INTO loop_listings VALUES (?,?,?,?,?)',
               (person['id'], json.dumps(person), room, int(waiting), time.time_ns()))


def save_room(db, s):
    expiry = s['expires'] if s['status'] == 'proposed' else 0
    db.execute('INSERT OR REPLACE INTO loop_rooms VALUES (?,?,?)',
               (s['room'], json.dumps(s), expiry))


def read_room(db, room):
    return json.loads(db.execute('SELECT state FROM loop_rooms WHERE room=?', (room,)).fetchone()[0])


def public(p):
    return {key: p[key] for key in ('id', 'name', 'offer', 'need')}


def empty():
    return dict(approved=[], delivered=[], accepted=[], previews=[], reviewed=[],
                paused=False, corrections={}, revision=0, room='', expires=0)


def view(db, uid, name):
    row = db.execute('SELECT details,room,waiting FROM loop_listings WHERE uid=?', (uid,)).fetchone()
    p = json.loads(row[0]) if row else listing(uid, name, {})
    if row and row[1]:
        s = read_room(db, row[1])
        s.pop('ratings',None)
        i = [x['id'] for x in s['people']].index(uid)
        s['people'] = s['people'][i:] + s['people'][:i]
    else:
        s = empty()
        waiting = bool(row and row[2])
        s.update(status='searching' if waiting else 'idle', people=[public(p)],
                 deadline=p['deadline'], seconds=p['preferred'], events=[p['note']] if row else [])
    s.setdefault('maximum', p['preferred'] if p['offer'] == VIDEO else 60)
    s.update(hours=p['hours'], preferred=p['preferred'], minimum=p['minimum'])
    s.update(target=p.get('target',1),floor=p.get('floor',1),brief=p.get('brief',''),visible=p.get('visible',False))
    if s.get('effort'):
        s['effort'] = s['effort'][i:]+s['effort'][:i]
    return s


def fit(cycle):
    """Return duration and common delivery date if the directed edges fit."""
    if any(a['offer'].casefold() != b['need'].casefold() or a['hours'] < b.get('floor',1) for a, b in zip(cycle, cycle[1:] + cycle[:1])):
        return
    deadline = min(p['deadline'] for p in cycle)
    if cutoff(deadline) <= time.time():
        return
    video = [p for p in cycle if VIDEO in (p['need'], p['offer'])]
    duration = min((p['preferred'] for p in video), default=60)
    if any(p['minimum'] > duration for p in video):
        return
    return duration, deadline


def find_loop(db, me, replacing=False):
    rows = db.execute('SELECT details FROM loop_listings WHERE waiting=1 AND uid<>? ORDER BY updated',
                      (me['id'],))
    peers = [json.loads(row[0]) for row in rows]
    by_need = {}
    for person in peers:
        if cutoff(person['deadline']) > time.time():
            by_need.setdefault(person['need'].casefold(), []).append(person)

    def candidates():
        # Look for short loops first. Never reuse a member or service in a path.
        budget = 20000
        for size in range(2,6):
            def walk(path):
                nonlocal budget
                last = path[-1]
                for peer in by_need.get(last['offer'].casefold(), []):
                    budget -= 1
                    if budget < 0:
                        return
                    if last['hours'] < peer.get('floor',1):
                        continue
                    if any(peer['id']==p['id'] or peer['offer'].casefold()==p['offer'].casefold() for p in path):
                        continue
                    closes = peer['offer'].casefold()==me['need'].casefold()
                    if len(path)+1 == size:
                        if closes:
                            yield path+[peer]
                    elif not closes:
                        yield from walk(path+[peer])
            yield from walk([me])

    for cycle in candidates():
        compatible = fit(cycle)
        if not compatible:
            continue
        seconds, deadline = compatible
        state = empty()
        message = 'Direct match found.' if len(cycle) == 2 else f'Found a loop with {len(cycle)} people.'
        if replacing:
            message = 'A participant withdrew. Review the new match.'
        state.update(room=secrets.token_hex(16), people=list(map(public, cycle)),
                     expires=min(int(time.time()) + 86400, cutoff(deadline)),
                     status='proposed', seconds=seconds, deadline=deadline, events=[message])
        state['effort'] = agent_quotes(cycle)
        state['agents'] = bool(os.getenv('LOOPACT_DELEGATES'))
        for i, person in enumerate(cycle):
            receiver = cycle[(i+1)%len(cycle)]
            amount = state['effort'][i]
            state['people'][i]['brief'] = person.get('brief','')
            requested = receiver.get('target',1)
            change = f' (requested {requested}h)' if requested != amount else ''
            state['events'].append(f"{person['name']} → {receiver['name']} · {person['offer']} · {amount}h{change}")
        state['maximum'] = next((p['preferred'] for p in cycle if p['offer'] == VIDEO), 60)
        state['revision'] = version(db, state)
        if any(p['offer'] == VIDEO for p in cycle):
            state['events'].append(f'The proposed video length is {seconds} seconds.')
        state['events'].append('Every participant must approve before work begins.')
        save_room(db, state)
        for p in cycle:
            save_person(db, p, state['room'], False)
        return


def release(db, s, departing=None):
    peers = []
    for row in db.execute('SELECT details FROM loop_listings WHERE room=?', (s['room'],)).fetchall():
        p = json.loads(row[0])
        if departing is None or p['id'] == departing:
            p['note'] = 'Proposal expired. Start a new search.' if departing is None else 'You withdrew.'
            save_person(db, p, waiting=False)
        else:
            p['note'] = 'A member withdrew. Looking for another match.'
            save_person(db, p)
            peers.append(p)
    s['status'] = 'cancelled'
    save_room(db, s)
    for p in peers:
        if db.execute('SELECT waiting FROM loop_listings WHERE uid=?', (p['id'],)).fetchone()[0]:
            find_loop(db, p, True)


def advance(db, s, uid, name, action, data):
    ids = [p['id'] for p in s['people']]
    previous = ids[ids.index(uid) - 1]
    events = s['events']
    require(not s['paused'], 'This exchange is paused.')
    if s['status'] == 'proposed':
        if action == 'withdraw':
            release(db, s, uid)
            return
        if action == 'adjust':
            amount = integer(data.get('amount'),1,168,'Hours')
            require('effort' in s,'This older proposal has no hourly terms.')
            provider = previous if data.get('incoming') is True else uid
            index = ids.index(provider)
            members = {p['id']:p for p in (json.loads(r[0]) for r in db.execute('SELECT details FROM loop_listings WHERE room=?',(s['room'],)))}
            buyer = members[ids[(index+1)%len(ids)]]
            require(buyer.get('floor',1)<=amount<=min(members[provider]['hours'],buyer.get('target',1)),
                    'Outside the agreed range. Edit the listing to change your limits.')
            require(amount != s['effort'][index], 'Choose a different number of hours.')
            s['effort'][index] = amount
            s['approved'] = []
            events.append(f"{name} proposed {amount}h for {members[provider]['offer']}. Everyone needs to approve again.")
            s['revision'] = version(db,s)
        elif action == 'counter':
            rows = db.execute('SELECT details FROM loop_listings WHERE room=?', (s['room'],))
            members = [json.loads(r[0]) for r in rows]
            video = [p for p in members if VIDEO in (p['need'], p['offer'])]
            require(video, 'No video is included.')
            seconds = integer(data.get('seconds'), 1, 60, 'Duration')
            require(all(seconds >= p['minimum'] and
                        (p['offer'] != VIDEO or seconds <= p['preferred']) for p in video),
                    'This duration falls outside a participant’s limits.')
            require(seconds != s['seconds'], 'Choose a different duration.')
            events.append(f"{name} proposed {seconds}s instead of {s['seconds']}s. Please approve again.")
            s.update(seconds=seconds, approved=[])
            s['revision'] = version(db, s)
        elif action == 'approve':
            if uid not in s['approved']:
                s['approved'].append(uid)
                events.append(f"{name} approved v{s['revision']}.")
            if len(s['approved']) == len(ids):
                s['status'] = 'active'
                events.append('Everyone approved. Submit a preview of your work.')
        else:
            raise ValueError('The proposal needs everyone’s approval first.')
    elif s['status'] == 'active':
        if action == 'withdraw':
            s['paused'] = True
            events.append(f'{name} withdrew. The exchange is paused.')
        elif action == 'preview':
            require(uid not in s['previews'], 'Your preview is already submitted.')
            if uid in s['corrections']:
                s['revision'] = version(db, s)
            s['previews'].append(uid)
            events.append(f'{name} submitted a preview.')
        elif action in ('review', 'reject'):
            require(previous in s['previews'] and previous not in s['reviewed'], 'No pending preview.')
            if action == 'review':
                s['reviewed'].append(previous)
                events.append(f'{name} approved the preview.')
            else:
                reason = data.get('reason')
                require(isinstance(reason, str) and 1 <= len(reason.strip()) <= 500,
                        'Describe the issue in 1–500 characters.')
                if previous in s['corrections']:
                    s['paused'] = True
                    events.append('The revision limit was reached. Work is paused.')
                else:
                    s['previews'].remove(previous)
                s['corrections'][previous] = reason.strip()
                events.append(f'{name} requested a correction.')
        elif action == 'deliver':
            require(len(s['reviewed']) == len(ids), 'All previews must be approved first.')
            require(uid not in s['delivered'], 'Your final file is already submitted.')
            s['delivered'].append(uid)
            events.append(f'{name} submitted a final file.')
        elif action == 'accept':
            require(len(s['delivered']) == len(ids), 'Wait for all final submissions.')
            require(previous not in s['accepted'], 'You already accepted this delivery.')
            rating = data.get('rating')
            if rating is not None:
                integer(rating,1,5,'Rating')
                s.setdefault('ratings',{})[previous] = rating
            s['accepted'].append(previous)
            events.append(f'{name} accepted their delivery.')
            if len(s['accepted']) == len(ids):
                s['status'] = 'completed'
                events.append('All deliveries accepted. Exchange complete.')
        else:
            raise ValueError('Action unavailable during an active exchange.')
    else:
        raise ValueError('This exchange is closed.')
    save_room(db, s)


def execute(db, uid, name, data=None):
    setup(db)
    for row in db.execute('SELECT state FROM loop_rooms WHERE expires>0 AND expires<=?',
                          (int(time.time()),)).fetchall():
        release(db, json.loads(row[0]))
    s = view(db, uid, name)
    if s['status'] == 'active' and not s['paused'] and cutoff(s['deadline']) <= time.time():
        original = read_room(db, s['room'])
        original['paused'] = True
        original['events'].append('The deadline passed. Work is paused.')
        save_room(db, original)
        s = view(db, uid, name)
    if data is None:
        return s
    require(isinstance(data, dict), 'Expected an action.')
    action = data.get('action')
    require(data.get('id', uid) == uid, 'You can act only for your own account.')
    if action == 'search':
        require(s['status'] in ('idle', 'searching', 'completed'), 'Withdraw or finish your current exchange.')
        me = listing(uid, name, data)
        save_person(db, me)
        find_loop(db, me)
    elif action == 'withdraw' and s['status'] == 'searching':
        db.execute('DELETE FROM loop_listings WHERE uid=?', (uid,))
    else:
        require(s['room'] and data.get('room', s['room']) == s['room'], 'No matching exchange.')
        require(type(data.get('revision')) is int and data['revision'] == s['revision'],
                'The proposal changed. Refresh and review the latest terms.')
        advance(db, read_room(db, s['room']), uid, name, action, data)
    return view(db, uid, name)

def marketplace(db, state):
    scores = {}
    for row in db.execute('SELECT state FROM loop_rooms WHERE expires=0'):
        room = json.loads(row[0])
        if room['status'] != 'completed':
            continue
        for person in room['people']:
            uid = person['id']
            counts = scores.setdefault(uid,[0,0,0])
            counts[0] += 1
            if uid in room.get('ratings',{}):
                counts[1] += 1
                counts[2] += room['ratings'][uid]

    def stats(p):
        done, votes, total = scores.get(p['id'],[0,0,0])
        return dict(completed=done, votes=votes, stars=round(total/votes,1) if votes else None)
    for person in state['people']:
        person.update(stats(person))
    cards = []
    for row in db.execute('SELECT details FROM loop_listings WHERE waiting=1 ORDER BY updated DESC'):
        p = json.loads(row[0])
        if p.get('visible') and p['id']!=state['people'][0]['id'] and cutoff(p['deadline'])>time.time():
            cards.append(dict(name=p['name'],offer=p['offer'],need=p['need'],brief=p.get('brief',''),
                              deadline=p['deadline'],**stats(p)))
    state['market'] = cards[:100]
    return state


def sweep(db):
    setup(db)
    for row in db.execute('SELECT state FROM loop_rooms WHERE expires>0 AND expires<=?',(int(time.time()),)).fetchall():
        release(db,json.loads(row[0]))
    for uid,details in db.execute('SELECT uid,details FROM loop_listings WHERE waiting=1 ORDER BY updated').fetchall():
        person = json.loads(details)
        if cutoff(person['deadline'])<=time.time():
            person['note']='Your deadline passed. Choose a new date to resume searching.'
            save_person(db,person,waiting=False)
        else:
            find_loop(db,person)
            if not db.execute('SELECT waiting FROM loop_listings WHERE uid=?',(uid,)).fetchone()[0]:
                break
