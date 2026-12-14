"""Stateless action replay for the public sample."""
from http.server import BaseHTTPRequestHandler
import json
from match_demo import new, update


class Sandbox(BaseHTTPRequestHandler):
    def respond(self, status, data):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        try:
            length = int(self.headers.get('Content-Length', 0))
            if not 0 < length <= 65536 or self.headers.get_content_type() != 'application/json':
                raise ValueError('Expected a short JSON request.')
            data = json.loads(self.rfile.read(length))
            history = data.get('history', []) if isinstance(data, dict) else None
            if not isinstance(history, list) or len(history) > 250:
                raise ValueError('Reset the demo to start a fresh exchange.')
            state = new({})
            for entry in history:
                if not isinstance(entry, dict):
                    raise ValueError('Invalid demo action.')
                state = update(state, entry)
            self.respond(200, self.result(state, data))
        except (RecursionError, ValueError, TypeError) as exc:
            self.respond(400, {'error': str(exc)})
