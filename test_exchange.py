import sqlite3
import unittest

import exchange as ex


class Accounts(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.db.execute('BEGIN IMMEDIATE')
        self.addCleanup(self.db.close)

    def state(self, uid):
        return ex.execute(self.db, uid, uid.title())

    def do(self, uid, action, **kw):
        kw.setdefault('revision', self.state(uid)['revision'])
        return ex.execute(self.db, uid, uid.title(), dict(action=action, **kw))

    def triple(self):
        self.do('a', 'search')
        self.do('b', 'search', offer=ex.LOGO, need=ex.PAGE)
        return self.do('c', 'search', offer=ex.VIDEO, need=ex.LOGO)

    def test_pair(self):
        self.assertEqual(self.state('a')['status'], 'idle')
        self.do('a', 'search', need=ex.LOGO)
        pair = self.do('b', 'search', offer=ex.LOGO, need=ex.PAGE)
        self.assertEqual(len(pair['people']), 2)
        self.assertEqual(pair['room'], self.state('a')['room'])
        with self.assertRaises(ValueError):
            self.do('b', 'approve', id='a')
        self.do('a', 'withdraw')
        self.assertEqual(self.state('b')['status'], 'searching')

    def test_replacement(self):
        old = self.triple()
        self.do('d', 'search', offer=ex.VIDEO, need=ex.LOGO)
        self.do('a', 'approve')
        self.do('c', 'withdraw')
        self.assertEqual(self.state('c')['room'], '')
        self.assertNotEqual(old['room'], self.state('a')['room'])
        self.assertEqual(self.state('a')['people'][-1]['id'], 'd')
        self.assertFalse(self.state('a')['approved'])
        with self.assertRaises(ValueError):
            self.do('b', 'approve', revision=old['revision'])

    def test_limits(self):
        self.do('a','search',minimum=60)
        self.do('b','search',offer=ex.LOGO,need=ex.PAGE)
        self.assertEqual(self.do('c','search',offer=ex.VIDEO,need=ex.LOGO,seconds=30)['status'], 'searching')
        self.do('c','search',offer=ex.VIDEO,need=ex.LOGO,seconds=60)
        self.assertEqual(self.state('a')['status'], 'proposed')
        with self.assertRaises(ValueError):
            self.do('c','counter',seconds=30)

    def test_review(self):
        self.triple()
        self.do('b','approve')
        self.assertFalse(self.do('a','counter',seconds=40)['approved'])
        for action in ['approve','preview']:
            for uid in 'abc':
                self.do(uid, action)
        rev = self.state('b')['revision']
        self.do('b', 'reject', reason='Fix alignment')
        self.assertNotIn('a', self.state('b')['previews'])
        self.do('a','preview')
        with self.assertRaises(ValueError):
            self.do('b','review',revision=rev)
        with self.assertRaises(ValueError):
            self.do('a','deliver')
        for uid in 'abc':
            self.do(uid,'review')
        self.do('a','deliver')
        with self.assertRaises(ValueError):
            self.do('b','accept')
        self.do('b','deliver')
        self.do('c','deliver')
        self.assertEqual(self.do('a','accept')['accepted'], ['c'])
        self.do('b','accept')
        self.assertEqual(self.do('c','accept')['status'], 'completed')

    def test_pause(self):
        self.triple()
        for uid in 'abc':
            self.do(uid, 'approve')
        self.do('c','withdraw')
        self.assertTrue(self.state('a')['paused'])
        with self.assertRaises(ValueError):
            self.do('a','preview')
