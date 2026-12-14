import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from sandbox import Sandbox


class handler(Sandbox):
    def result(self, state, data):
        text = data.get('text')
        if not isinstance(text, str) or not text.strip() or len(text) > 500:
            raise ValueError('Send a question between 1 and 500 characters.')
        if 'history' not in data:
            state = {'public_sample': True, 'status':'searching','people':[]}
        runner = Path(__file__).resolve().parents[1] / 'loopact.py'
        try:
            with tempfile.TemporaryDirectory() as folder:
                result = subprocess.run(
                    [sys.executable, '-B', str(runner)], cwd=folder,
                    env={'HOME':folder, 'PATH':os.defpath, 'PYTHONPATH':os.pathsep.join(sys.path)},
                    input=json.dumps([state, text.strip()]), text=True,
                    capture_output=True, timeout=20, check=True)
            return {'reply':json.loads(result.stdout.splitlines()[-1])}
        except (OSError, IndexError, ValueError, subprocess.SubprocessError):
            return {'error':'The Fetch.ai agents are unavailable. No quote was generated. You can still review the exchange or propose a duration manually.'}
