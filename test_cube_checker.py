"""Tests for cube_checker.py against a fake organization API. Run: python3 test_cube_checker.py"""
import datetime as dt
import io
import random
import unittest
from contextlib import redirect_stdout

import cube_checker as cc

NOW = dt.datetime(2026, 12, 10, 12, 0, tzinfo=dt.timezone.utc)
RECENT = '2026-12-10T11:00:00Z'
OLD = '2026-12-09T01:00:00Z'


def agent(i, when, image=None, cube=None):
    look = {'eyes': 'googly', 'color': '#123456'}
    if cube is not None:
        look.update(eyes=cc.EYES[cube % 17], mouth=cc.MOUTHS[cube // 17], material='knit')
    if image:
        look['image'] = {'id': image, 'url': 'https://x/' + image}
    return {'id': i, 'name': i, 'created_at': when, 'look': look}


class FakeAPI:
    def __init__(self, workspaces, agents, library):
        self.workspaces, self.agents, self.library = workspaces, agents, library
        self.patches = []

    def __call__(self, method, path, body=None):
        if method == 'GET' and path.startswith('/workspaces?cursor=2'):
            return {'data': self.workspaces[1:], 'nextCursor': None}
        if method == 'GET' and path == '/workspaces':
            return {'data': self.workspaces[:1], 'nextCursor': '2' if len(self.workspaces) > 1 else None}
        if method == 'GET' and path == '/organization/coworker-images':
            return {'images': [{'id': n.lower(), 'name': n, 'url': 'u'} for n in self.library]}
        if method == 'GET' and path.endswith('/coworkers'):
            ws = path.split('/')[2]
            return {'agents': self.agents.get(ws, []), 'chiefOfStaff': {'agentId': 'foreman'}}
        if method == 'PATCH':
            ws, cid = path.split('/')[2], path.split('/')[4]
            self.patches.append((ws, cid, body['imageId']))
            for a in self.agents[ws]:
                if a['id'] == cid:
                    a['look']['image'] = {'id': body['imageId']}
            return {}
        raise AssertionError('unexpected call %s %s' % (method, path))


def run(api, apply=True, seed=1, since=None, until=None):
    cc.call = api
    out = io.StringIO()
    with redirect_stdout(out):
        n = cc.run(apply, now=NOW, rng=random.Random(seed), since=since, until=until)
    return n, out.getvalue()


class CubeChecker(unittest.TestCase):
    def setUp(self):
        self.lib = ['Chase', 'Grace', 'Leo', 'Zee', 'Otto', 'Ruby', 'Magnus']

    def test_new_coworker_without_picture_gets_a_cube(self):
        api = FakeAPI([{'id': 1, 'externalId': 'a', 'status': 'active'}],
                      {'1': [agent('new', RECENT)]}, self.lib)
        n, _ = run(api)
        self.assertEqual(len(api.patches), 1)
        self.assertIn(api.patches[0][2], {'chase', 'grace', 'leo'})
        self.assertEqual(n['given'], 1)

    def test_never_a_product_agent(self):
        api = FakeAPI([{'id': 1, 'status': 'active'}],
                      {'1': [agent('n%d' % i, RECENT) for i in range(20)]}, self.lib)
        run(api)
        self.assertFalse({p[2] for p in api.patches} & {'zee', 'otto', 'ruby', 'magnus'})

    def test_old_coworker_left_alone(self):
        api = FakeAPI([{'id': 1, 'status': 'active'}], {'1': [agent('old', OLD)]}, self.lib)
        n, _ = run(api)
        self.assertEqual(api.patches, [])
        self.assertEqual(n['new'], 0)

    def test_pictured_coworker_left_alone(self):
        api = FakeAPI([{'id': 1, 'status': 'active'}], {'1': [agent('p', RECENT, 'leo')]}, self.lib)
        run(api)
        self.assertEqual(api.patches, [])

    def test_prefers_cubes_the_workspace_does_not_wear(self):
        api = FakeAPI([{'id': 1, 'status': 'active'}],
                      {'1': [agent('a', OLD, 'chase'), agent('b', RECENT), agent('c', RECENT)]}, self.lib)
        run(api)
        self.assertEqual(sorted(p[2] for p in api.patches), ['grace', 'leo'])

    def test_reuses_cubes_when_all_are_worn(self):
        api = FakeAPI([{'id': 1, 'status': 'active'}],
                      {'1': [agent(str(i), RECENT) for i in range(5)]}, self.lib)
        n, _ = run(api)
        self.assertEqual(n['given'], 5)

    def test_dry_run_changes_nothing(self):
        api = FakeAPI([{'id': 1, 'status': 'active'}], {'1': [agent('new', RECENT)]}, self.lib)
        n, out = run(api, apply=False)
        self.assertEqual(api.patches, [])
        self.assertIn('Would give 1 of 1', out)

    def test_template_studio_skipped_and_pages_followed(self):
        api = FakeAPI([{'id': 1, 'externalId': cc.STUDIO, 'status': 'active'},
                       {'id': 2, 'status': 'active'}],
                      {'1': [agent('s', RECENT)], '2': [agent('c', RECENT)]}, self.lib)
        n, _ = run(api)
        self.assertEqual([p[0] for p in api.patches], ['2'])
        self.assertEqual(n['workspaces'], 1)

    def test_logs_hold_no_names(self):
        api = FakeAPI([{'id': 1, 'name': 'Acme Barbers', 'status': 'active'}],
                      {'1': [agent('Secret Name', RECENT)]}, self.lib)
        _, out = run(api)
        for word in ('Acme', 'Secret', 'chase', 'grace', 'leo', 'Chase', 'Grace', 'Leo'):
            self.assertNotIn(word, out)


    def test_acts_once_across_runs_even_if_picture_removed(self):
        t = lambda h, m=0: dt.datetime(2026, 12, 10, h, m, tzinfo=dt.timezone.utc)
        api = FakeAPI([{'id': 1, 'status': 'active'}], {'1': [agent('a', '2026-12-10T11:05:00Z')]}, self.lib)
        run(api, since=t(11), until=t(11, 10))
        self.assertEqual(len(api.patches), 1)
        del api.agents['1'][0]['look']['image']  # the customer removes the cube
        run(api, since=t(11, 10), until=t(11, 20))
        self.assertEqual(len(api.patches), 1)

    def test_window_edges(self):
        t = lambda h, m=0: dt.datetime(2026, 12, 10, h, m, tzinfo=dt.timezone.utc)
        api = FakeAPI([{'id': 1, 'status': 'active'}],
                      {'1': [agent('before', '2026-12-10T10:59:59Z'), agent('start', '2026-12-10T11:00:00Z'),
                             agent('end', '2026-12-10T11:10:00Z')]}, self.lib)
        run(api, since=t(11), until=t(11, 10))
        self.assertEqual([p[1] for p in api.patches], ['start'])
        run(api, since=t(11, 10), until=t(11, 20))
        self.assertEqual(sorted(p[1] for p in api.patches), ['end', 'start'])

    def test_picked_cube_gets_its_picture_whatever_its_age(self):
        api = FakeAPI([{'id': 1, 'status': 'active'}],
                      {'1': [agent('old', OLD, cube=2), agent('new', RECENT, cube=1)]}, self.lib)
        n, out = run(api)
        self.assertEqual(sorted((p[1], p[2]) for p in api.patches), [('new', 'grace'), ('old', 'leo')])
        self.assertEqual((n['picked'], n['new']), (2, 0))
        self.assertNotIn('Leo', out)

    def test_a_new_pick_replaces_the_old_cube_picture(self):
        api = FakeAPI([{'id': 1, 'status': 'active'}], {'1': [agent('a', OLD, 'chase', cube=2)]}, self.lib)
        run(api)
        self.assertEqual(api.patches, [('1', 'a', 'leo')])

    def test_a_picture_that_is_not_a_cube_stays(self):
        api = FakeAPI([{'id': 1, 'status': 'active'}], {'1': [agent('a', RECENT, 'zee', cube=2)]}, self.lib)
        run(api)
        self.assertEqual(api.patches, [])

    def test_matching_picture_is_left_and_runs_settle(self):
        api = FakeAPI([{'id': 1, 'status': 'active'}], {'1': [agent('a', RECENT, cube=0)]}, self.lib)
        run(api)
        run(api)
        self.assertEqual(api.patches, [('1', 'a', 'chase')])

    def test_pick_numbering_matches_the_app(self):
        self.assertEqual(cc.picked_cube(agent('a', OLD, cube=39)), 'Ivy')
        self.assertEqual(cc.picked_cube({'look': {'eyes': 'line', 'mouth': 'cat', 'material': 'knit'}}), None)
        self.assertEqual(cc.picked_cube({'look': {'eyes': 'pill', 'mouth': 'none', 'material': 'chrome'}}), None)

    def test_picked_cube_missing_from_library_falls_back(self):
        api = FakeAPI([{'id': 1, 'status': 'active'}], {'1': [agent('a', RECENT, cube=39)]}, self.lib)
        n, _ = run(api)
        self.assertEqual((n['picked'], n['given']), (0, 1))

    def test_reads_every_time_the_api_writes(self):
        utc = dt.timezone.utc
        self.assertEqual(cc.when('2026-12-14T06:17:40.50849+00:00'), dt.datetime(2026, 12, 14, 6, 17, 40, 508490, tzinfo=utc))
        self.assertEqual(cc.when('2026-12-14T06:17:40Z'), dt.datetime(2026, 12, 14, 6, 17, 40, tzinfo=utc))
        self.assertEqual(cc.when('2026-12-14T06:17:40.1234567Z'), dt.datetime(2026, 12, 14, 6, 17, 40, 123456, tzinfo=utc))
        self.assertEqual(cc.when('2026-12-14T06:17:40.5+02:00').utcoffset(), dt.timedelta(hours=2))


if __name__ == '__main__':
    unittest.main()
