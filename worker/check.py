"""Trigger the private matching sweep. No wallet or listing data leaves Vercel."""
import base64
import time
import urllib.request
import sys
from pathlib import Path
from cryptography.hazmat.primitives.serialization import load_pem_private_key

key = load_pem_private_key(Path(__file__).with_name('tick.key').read_bytes(),password=None)
url = 'https://loopact-skill-exchange.vercel.app/api/sweep'
while True:
    try:
        stamp = str(int(time.time()))
        sig = base64.b64encode(key.sign(('loopact/sweep/'+stamp).encode())).decode()
        request = urllib.request.Request(url,data=b'',headers={'X-Tick':stamp,'X-Signature':sig})
        with urllib.request.urlopen(request,timeout=45) as response:
            assert response.status == 204
        print(time.asctime(),'OK',flush=True)
    except Exception as error:
        print(time.asctime(),type(error).__name__,getattr(error,'code',None),flush=True)
        if '--once' in sys.argv:
            raise
    if '--once' in sys.argv:
        break
    time.sleep(900)
