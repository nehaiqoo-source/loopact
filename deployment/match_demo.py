"""Pure demo logic, without database or account access."""
import time
from itertools import permutations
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
