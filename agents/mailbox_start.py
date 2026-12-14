"""Run the mailbox on this Mac. Local credentials never enter the project."""
import os, secrets
from pathlib import Path
import uagents.asgi
from loopact import publish

def main():
    os.umask(0o077)
    folder=Path(os.environ.get('LOOPACT_RUNTIME', Path(__file__).resolve().parent.parent/'.runtime'))
    folder.mkdir(exist_ok=True, parents=True)
    os.chdir(folder)
    key=folder.resolve()/'agent.seed'
    if not key.exists():
        with key.open('x') as f:
            f.write(secrets.token_hex(32))
    os.environ['LOOPACT_AGENT_SEED']=key.read_text().strip()
    os.environ['LOOPACT_INSPECT']='1'
    uagents.asgi.HOST='127.0.0.1'
    publish(45)

if __name__=='__main__':
    main()
