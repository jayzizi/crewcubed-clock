#!/usr/bin/env python3
"""Give every new Crew Cubed coworker a cube picture instead of initials.

The platform gives a new coworker two initials. On each clock tick this looks through every
workspace of the Crew Cubed organization for coworkers created in this run's window that still
have no picture, and gives each one a random cube from the organization's coworker image
library, preferring cubes that workspace does not wear yet.

It acts on each coworker once (Jason 2026-12-10). The window runs from --since (when the last
run that finished this step started) up to --until (when this run's step started), so the
windows of two runs never overlap and every coworker falls in exactly one. After that run, a
picture the customer removes or changes stays as they left it. The clock reads both times from
GitHub's run history, so nothing is stored. Without --since the window is the last
WINDOW_HOURS.

Dry run unless --apply. Needs CREWCUBED_ORG_KEY (an organization key). This repo is public and so
are its run logs: print counts only, never a workspace, coworker or picture name.
"""
import argparse
import datetime as dt
import json
import os
import random
import sys
import urllib.error
import urllib.request

BASE = os.environ.get('CREWCUBED_API_BASE', 'https://app.rerun.build/api/organization/v1').rstrip('/')
WINDOW_HOURS = 6
# The library also holds the Praesepe product agents; new coworkers only ever get cubes.
NOT_CUBES = {'Zee', 'Otto', 'Ruby', 'Magnus'}
STUDIO = 'crewcubed-template-studio'  # template workers, all pictured by hand: never touched


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header('Authorization', 'Bearer ' + os.environ['CREWCUBED_ORG_KEY'])
    if data is not None:
        req.add_header('Content-Type', 'application/json')
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = r.read()
    return json.loads(raw) if raw else {}


def workspaces():
    cursor = None
    while True:
        page = call('GET', '/workspaces' + ('?cursor=' + cursor if cursor else ''))
        yield from page.get('data', [])
        cursor = page.get('nextCursor')
        if not cursor:
            return


def picture_of(coworker):
    return ((coworker.get('look') or {}).get('image') or {}).get('id')


def created(coworker):
    s = coworker.get('created_at') or coworker.get('createdAt')
    return when(s) if s else None


def pick(cubes, worn, rng):
    fresh = [c for c in cubes if c not in worn]
    return rng.choice(fresh or cubes)


def when(s):
    return dt.datetime.fromisoformat(s.replace('Z', '+00:00'))


def run(apply, now=None, rng=None, since=None, until=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    until = until or now
    since = since or until - dt.timedelta(hours=WINDOW_HOURS)
    rng = rng or random.Random()
    lib = call('GET', '/organization/coworker-images').get('images', [])
    cubes = [i['id'] for i in lib if i.get('name') not in NOT_CUBES]
    if not cubes:
        print('No cube pictures in the image library: nothing to give.')
        return {'workspaces': 0, 'new': 0, 'given': 0, 'failed': 0}
    n = {'workspaces': 0, 'new': 0, 'given': 0, 'failed': 0}
    for ws in workspaces():
        if ws.get('externalId') == STUDIO or ws.get('status') not in (None, 'active', 'ready'):
            continue
        n['workspaces'] += 1
        agents = call('GET', '/workspaces/%s/coworkers' % ws['id']).get('agents', [])
        worn = {picture_of(a) for a in agents if picture_of(a)}
        for a in agents:
            made = created(a)
            if picture_of(a) or not made or not since <= made < until:
                continue
            n['new'] += 1
            cube = pick(cubes, worn, rng)
            if not apply:
                continue
            try:
                call('PATCH', '/workspaces/%s/coworkers/%s' % (ws['id'], a['id']), {'imageId': cube})
                worn.add(cube)
                n['given'] += 1
            except urllib.error.HTTPError as e:
                n['failed'] += 1
                print('A picture update failed with HTTP %s.' % e.code)
    verb = 'Gave' if apply else 'Would give'
    print('%d workspaces checked. %s %d of %d new coworkers a cube. %d failed.'
          % (n['workspaces'], verb, n['given'] if apply else n['new'], n['new'], n['failed']))
    return n


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--apply', action='store_true', help='set the pictures (default: dry run)')
    ap.add_argument('--since', default='', help='window start, ISO time (default: --until minus %d hours)' % WINDOW_HOURS)
    ap.add_argument('--until', default='', help='window end, ISO time (default: now)')
    a = ap.parse_args()
    if not os.environ.get('CREWCUBED_ORG_KEY'):
        print('CREWCUBED_ORG_KEY is not set: the cube checker is off.')
        return 0
    until = when(a.until) if a.until else None
    since = when(a.since) if a.since else None
    if since and until and since >= until:
        print('The window is empty: nothing to do.')
        return 0
    n = run(a.apply, since=since, until=until)
    return 1 if n['failed'] else 0


if __name__ == '__main__':
    sys.exit(main())
