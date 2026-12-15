"""Compare MP4 metadata and persist only the report on a private Archil disk."""
import asyncio
import hashlib
import json
import os
import re
import secrets
import tempfile
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlsplit

from video_check import inspect_video

LIMIT = 3 * 1024 * 1024


def inspect_bytes(body, expected):
    if len(body) < 12 or len(body)>LIMIT or body[4:8] != b'ftyp':
        raise ValueError("Choose a complete MP4 up to 3 MB.")
    if not 1 <= expected <= 60:
        raise ValueError("Choose a duration between 1 and 60 seconds.")
    with tempfile.NamedTemporaryFile(suffix='.mp4') as f:
        f.write(body)
        f.flush()
        report = inspect_video(f.name, expected)
    report.update(sha256=hashlib.sha256(body).hexdigest(), expected_seconds=expected)
    return report


async def on_disk(identifier, report=None):
    from archil import Archil
    if not re.fullmatch(r'[a-f0-9]{32}',identifier):
        raise ValueError("Invalid report ID.")
    client = Archil(region=os.environ.get('ARCHIL_REGION','aws-us-east-1'),timeout=10)
    try:
        disk = await client.disks.get(os.environ['ARCHIL_DISK_ID'])
        key = 'reports/'+identifier+'.json'
        if report is not None:
            data = dict(report, report_id=identifier, engine='Archil Disk')
            await disk.put_object(key,json.dumps(data).encode(),content_type='application/json')
        saved = json.loads(await disk.get_object(key))
        if saved.get('report_id') != identifier or (report is not None and saved != data):
            raise RuntimeError("Report readback mismatch")
        return saved
    finally:
        client.close()


class handler(BaseHTTPRequestHandler):
    def send_json(self,code,data):
        raw=json.dumps(data).encode()
        self.send_response(code)
        self.send_header('Content-Type','application/json')
        self.send_header('Cache-Control','private, no-store')
        self.send_header('Content-Length',str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def route(self):
        params=parse_qs(urlsplit(self.path).query)
        report=None
        try:
            if self.command=='POST':
                length=int(self.headers.get('Content-Length','0'))
                if self.headers.get_content_type()!='video/mp4' or not 0<length<=LIMIT:
                    raise ValueError("Choose an MP4 up to 3 MB.")
                expected=int(params.get('seconds',['0'])[0])
                report=inspect_bytes(self.rfile.read(length),expected)
                identifier=secrets.token_hex(16)
            else:
                identifier=params.get('id',[''])[0]
                if not re.fullmatch('[a-f0-9]{32}',identifier):
                    raise ValueError("Invalid report ID.")
        except ValueError as exc:
            return self.send_json(400,{'error':str(exc)[:100]})
        try:
            result=asyncio.run(on_disk(identifier,report))
        except Exception as exc:
            print('Archil report storage:',type(exc).__name__)
            if report is None:
                return self.send_json(503,{'error':'Report not found or storage unavailable.'})
            result=dict(report,report_id=None,engine='Unsaved check')
        self.send_json(200,result)

    do_GET=route
    do_POST=route
