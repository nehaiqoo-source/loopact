"""Loopact single-community demo. Run with python3 server.py."""
import json
import os
import sqlite3
import time
from contextlib import closing
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from itertools import permutations
from pathlib import Path
from urllib.parse import urlsplit

BASE = Path(__file__).resolve().parent
DB = os.getenv('LOOPACT_DB', str(BASE / 'demo.sqlite3'))
PAGE, LOGO, VIDEO = 'Landing page', 'Logo design', 'Launch video'


def profile(key, offer, need):
    return dict(id=key, name=key.title(), offer=offer, need=need)


POOL = [profile('sara', LOGO, PAGE), profile('alex', VIDEO, LOGO),
        profile('riya', VIDEO, LOGO)]


def check(condition, message):
    if not condition:
        raise ValueError(message)


def number(data, key, default, low, high):
    value = data.get(key, default)
    check(type(value) is int and low <= value <= high,
          f'Choose a whole number between {low} and {high} for {key}.')
    return value


def reset_votes(s):
    s.update(approved=[], delivered=[], accepted=[], revision=s['revision'] + 1)


def match(s):
    owner = s['people'][0]
    available = [p for p in POOL if p['id'] not in s['excluded']]
    s.update(status='searching', people=[owner])
    reset_votes(s)
    # Enumerating paths from the requester deduplicates rotations of each cycle.
    for size in [1, 2]:
        for peers in permutations(available, size):
            cycle = [owner, *peers]
            if not all(a['offer'] == b['need'] for a, b in zip(cycle, cycle[1:] + [owner])):
                continue
            if s['hours'] < {PAGE: 3, LOGO: 2, VIDEO: 2}[owner['offer']]:
                s['events'].append('Your time budget is too short for this offer.')
                return
            s.update(status='proposed', people=cycle)
            s['events'].append('Direct match found.' if size == 1 else
                               'No direct match. Found a three-person loop.')
            if owner['need'] == VIDEO:
                provider = peers[-1]['name']
                target = s['preferred']
                # A first bid can be improved by a manual counter up to 60s.
                s['seconds'] = target if s['excluded'] else max(s['minimum'], min(target, 30))
                s['events'].append(f"{provider} offered a {s['seconds']}-second launch video.")
            s['events'].append(f"Proposal v{s['revision']} is ready for review.")
            return
    s['events'].append(f"No available loop connects {owner['offer']} to {owner['need']}.")


def new(data, revision=0):
    offer = data.get('offer', PAGE)
    need = data.get('need', VIDEO)
    check(offer in (PAGE, LOGO, VIDEO) and need in (PAGE, LOGO, VIDEO) and offer != need,
          'Choose two different supported skills.')
    seconds = number(data, 'seconds', 60, 1, 60)
    minimum = number(data, 'minimum', min(30, seconds), 1, seconds)
    hours = number(data, 'hours', 5, 1, 168)
    s = dict(people=[profile('ankit', offer, need)], seconds=seconds, preferred=seconds,
             minimum=minimum, hours=hours, revision=revision, paused=False, excluded=[],
             expires=int(time.time())+86400, events=[f'Looking for {need.lower()} in exchange for {offer.lower()}.'])
    match(s)
    return s


def update(s, data):
    action = data.get('action')
    check(data.get('revision', s['revision']) == s['revision'], 'Proposal changed. Refresh and review the latest terms.')
    if action == 'reset':
        return new({}, s['revision'])
    if action == 'search':
        check(s['status'] != 'active', 'Complete the current exchange or reset the demo first.')
        return new(data, s['revision'])
    check(not s['paused'], 'Work is paused. Reset the demo to start again.')
    members = {p['id']: p for p in s['people']}
    key = data.get('id', 'alex' if action == 'withdraw' else 'ankit')
    check(isinstance(key, str) and key in members, 'Choose a participant in this exchange.')
    name = members[key]['name']
    events = s['events']
    if action == 'withdraw':
        check(s['status'] in ('active', 'proposed'), 'There is no open exchange.')
        events.append(f'{name} withdrew.')
        if s['status'] == 'active':
            s['paused'] = True
            events.append('Work paused. Submitted work stays with the original participants.')
        elif key == 'ankit':
            reset_votes(s)
            s.update(status='searching', people=[s['people'][0]])
            events.append('Proposal declined. Start a new search when ready.')
        else:
            s['excluded'].append(key)
            s['preferred'] = s['seconds']
            match(s)
    elif action in ('counter', 'approve'):
        check(s['status'] == 'proposed', 'There is no proposal to review.')
        if action == 'counter':
            check(any(p['offer'] == VIDEO for p in s['people']), 'This exchange has no video.')
            seconds = number(data, 'seconds', None, s['minimum'], 60)
            check(seconds != s['seconds'], 'Choose a different duration.')
            events.append(f"{name} changed the video from {s['seconds']} to {seconds} seconds. Everyone must approve again.")
            s.update(seconds=seconds, preferred=seconds)
            reset_votes(s)
        elif key not in s['approved']:
            s['approved'].append(key)
            events.append(f"{name} approved v{s['revision']}.")
            if len(s['approved']) == len(members):
                s['status'] = 'active'
                events.append('Everyone approved. Work can begin.')
    elif action in ('deliver', 'accept'):
        check(s['status'] == 'active', 'Only active exchanges can receive work.')
        if action == 'deliver' and key not in s['delivered']:
            s['delivered'].append(key)
            events.append(f'{name} marked their work as submitted.')
        if action == 'accept' and key not in s['accepted']:
            check(len(s['delivered']) == len(members), 'Wait for everyone to submit their work.')
            index = list(members).index(key)
            recipient = s['people'][(index+1) % len(members)]['name']
            s['accepted'].append(key)
            events.append(f"{recipient} accepted {name}’s delivery.")
            if len(s['accepted']) == len(members):
                s['status'] = 'completed'
                events.append('All deliveries accepted. Exchange complete.')
    else:
        raise ValueError('Unknown action.')
    return s


def transaction(data=None):
    with closing(sqlite3.connect(DB)) as db, db:
        db.execute('BEGIN IMMEDIATE')
        db.execute('CREATE TABLE IF NOT EXISTS demo (id INTEGER PRIMARY KEY, body TEXT)')
        row = db.execute('SELECT body FROM demo WHERE id=1').fetchone()
        s = json.loads(row[0]) if row else new({})
        expired = s['status'] == 'proposed' and s['expires'] <= time.time()
        if expired:
            s.update(status='searching', people=s['people'][:1])
            reset_votes(s)
            s['events'].append('Proposal expired. Run a new search.')
        if data is not None:
            s = update(s, data)
        if not row or expired or data is not None:
            db.execute('INSERT OR REPLACE INTO demo VALUES (1, ?)', (json.dumps(s),))
        return s


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(BASE / 'public'), **kwargs)

    def reply(self, payload, code=200):
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def end_headers(self):
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("Referrer-Policy","same-origin")
        if getattr(self, "cookie", None):
            self.send_header("Set-Cookie", self.cookie)
        super().end_headers()

    def account(self):
        try:
            import accounts
            result=accounts.route(self,DB)
            if result is not None:
                self.reply(result)
        except PermissionError as e:
            self.reply({"error":str(e)},401)
        except (ValueError, KeyError, TypeError, RecursionError) as e:
            self.reply({"error":str(e)},400)

    def do_GET(self):
        if urlsplit(self.path).path in ("/api/me","/api/download"):
            return self.account()
        if urlsplit(self.path).path == '/api/state':
            self.reply(transaction())
        else:
            super().do_GET()

    def do_POST(self):
        if urlsplit(self.path).path in ("/api/auth","/api/trade","/api/upload"):
            return self.account()
        if urlsplit(self.path).path == "/api/negotiate":
            try:
                import accounts
                from agents.gateway import negotiate
                check(self.headers.get("Origin")=="http://"+self.headers["Host"],"Invalid origin.")
                check(self.headers.get_content_type()=="application/json","Expected JSON.")
                data=json.loads(accounts.read(self,16384))
                check(isinstance(data,dict),"Invalid request.")
                if data.get("private"):
                    current=accounts.route(self,DB,agent=True)
                else:
                    current=transaction()
                return self.reply({"reply":negotiate(current,data.get("text",""))})
            except (RuntimeError,ValueError,PermissionError,TypeError,RecursionError) as e:
                return self.reply({"error":str(e)},400)
        if urlsplit(self.path).path != '/api/action':
            return self.reply({'error': 'Unknown endpoint.'}, 404)
        try:
            origin = self.headers.get('Origin')
            check(not origin or origin == 'http://' + self.headers['Host'], 'Invalid origin.')
            check(self.headers.get_content_type() == 'application/json', 'Expected JSON.')
            length = int(self.headers.get('Content-Length', '0'))
            check(0 < length <= 16384, 'Invalid request size.')
            data = json.loads(self.rfile.read(length))
            check(isinstance(data, dict), 'Expected a JSON object.')
            self.reply(transaction(data))
        except (ValueError, RecursionError) as exc:
            self.reply({'error': str(exc)}, 400)


if __name__ == '__main__':
    os.umask(0o077)
    port = int(os.environ.get('PORT', 8743))
    print(f'Loopact demo at http://127.0.0.1:{port}', flush=True)
    ThreadingHTTPServer(('127.0.0.1', port), Handler).serve_forever()
