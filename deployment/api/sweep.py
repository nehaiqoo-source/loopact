import base64
import os
import time
from http.server import BaseHTTPRequestHandler
from cryptography.hazmat.primitives.serialization import load_der_public_key
from cloud import execute

class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            stamp = self.headers['X-Tick']
            if abs(int(stamp)-int(time.time()))>45:
                raise ValueError()
            key = load_der_public_key(base64.b64decode(os.environ['LOOPACT_TICK_PUBLIC']))
            key.verify(base64.b64decode(self.headers['X-Signature']),('loopact/sweep/'+stamp).encode())
        except Exception:
            self.send_error(403)
            return
        execute('sweep','',{},None)
        self.send_response(204)
        self.end_headers()
