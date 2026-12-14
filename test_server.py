"""Run with python3 -B -m unittest test_server."""
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

import server


class DemoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old_db = server.DB
        cls.tmp = tempfile.TemporaryDirectory()
        server.DB = str(Path(cls.tmp.name) / 'demo.sqlite3')
        cls.http = server.ThreadingHTTPServer(('127.0.0.1', 0), server.Handler)
        cls.base = f'http://127.0.0.1:{cls.http.server_port}/api/'
        threading.Thread(target=cls.http.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.http.shutdown()
        cls.http.server_close()
        cls.tmp.cleanup()
        server.DB = cls.old_db

    def request(self, action=None, **kwargs):
        path = 'action' if action else 'state'
        body = json.dumps(dict(action=action, **kwargs)).encode() if action else None
        req = urllib.request.Request(self.base + path, data=body, headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req) as response:
            return json.load(response)

    def setUp(self):
        self.request('reset')

    def test_exchange(self):
        start = self.request()
        self.assertEqual([p['id'] for p in start['people']], ['ankit','sara','alex'])
        self.assertEqual(start['seconds'], 30)
        self.request('approve', id='ankit')
        self.assertFalse(self.request('counter', seconds=45)['approved'])
        with self.assertRaises(urllib.error.HTTPError):
            self.request('approve', id='sara', revision=start['revision'])
        self.request('approve', id='sara')
        proposal = self.request('withdraw', id='alex')
        self.assertFalse(proposal['approved'])
        self.assertEqual(proposal['seconds'], 45)
        self.assertEqual(proposal['people'][-1]['id'], 'riya')
        with self.assertRaises(urllib.error.HTTPError):
            self.request('approve', id='alex')
        for action in ['approve', 'deliver', 'accept']:
            for key in ['ankit', 'riya', 'sara']:
                self.request(action, id=key)
        self.assertEqual(self.request()['status'], 'completed')

    def test_pause(self):
        for key in ['ankit', 'sara', 'alex']:
            self.request('approve', id=key)
        self.request('deliver', id='ankit')
        with self.assertRaises(urllib.error.HTTPError):
            self.request('accept', id='ankit')
        s = self.request('withdraw', id='sara')
        self.assertTrue(s['paused'])
        self.assertEqual(s['delivered'], ['ankit'])

    def test_search(self):
        self.assertEqual(len(self.request('search', need='Logo design')['people']), 2)
        self.assertEqual(self.request('search', hours=1)['status'], 'searching')
        self.assertEqual(self.request('search', minimum=60)['seconds'], 60)
        with self.assertRaises(urllib.error.HTTPError):
            self.request('counter', seconds=30)
        self.assertEqual(self.request('withdraw', id='sara')['status'], 'searching')
