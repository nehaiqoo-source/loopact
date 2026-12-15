"""Wallet-only private workspace. Never return a session before the conditional write succeeds."""
import json,re,secrets,sqlite3
from contextlib import closing
from http.server import BaseHTTPRequestHandler
from http.cookies import SimpleCookie
from urllib.parse import urlsplit, parse_qs,quote
import exchange, wallet_auth
import os
os.environ['LOOPACT_DELEGATES']='1'
from vault import transfer,Conflict

ORIGIN='https://loopact-skill-exchange.vercel.app'
DBKEY='workspace/loopact-v1.db'
COOKIE='__Host-loopact'

def require(ok,msg):
    if not ok:raise ValueError(msg)

def perform(db,op,cookie,d,raw):
    if op=='sweep':
        exchange.sweep(db)
        return {},None
    if op=='auth':
        return wallet_auth.authenticate(db,d,ORIGIN,cookie)
    viewer=wallet_auth.user(db,cookie)
    if op=='deals':
        import manager
        return manager.perform(db,viewer,d,raw,transfer),None
    uid=viewer[0]
    s=exchange.execute(db,*viewer)
    if op=='trade':
        require(d.get('action') in ['search','adjust','counter','approve','accept','review','reject','withdraw'],'Invalid action.')
        require(d.get('room')==s['room'],'Match changed. Refresh to continue.')
        s=exchange.execute(db,*viewer,d)
    elif op in ('upload','download'):
        require(s['room'] and s['room']==d.get('room') and s['status'] in ('active','completed') and not s['paused'],'Exchange unavailable.')
        stage=d.get('stage')
        require(stage in ('preview','final'),'Invalid file type.')
        db.execute('CREATE TABLE IF NOT EXISTS files(room TEXT,uid TEXT,stage TEXT,filename TEXT,object TEXT,PRIMARY KEY(room,uid,stage))')
        if op=='upload':
            filename=d.get('file','')
            require(bool(re.fullmatch(r'[\w .()-]{1,100}\.(?:png|jpe?g|pdf|zip|webm|mp4|txt)',filename,re.I)),'Use a simple name with PNG, JPG, PDF, ZIP, MP4, WebM or TXT.')
            require(uid not in s['previews' if stage=='preview' else 'delivered'],'Already uploaded.')
            s=exchange.execute(db,*viewer,dict(room=s['room'],revision=int(d.get('revision','')),action='preview' if stage=='preview' else 'deliver'))
            obj='delivery/'+secrets.token_hex(24)
            transfer(obj,raw)
            db.execute('INSERT OR REPLACE INTO files VALUES(?,?,?,?,?)',(s['room'],uid,stage,filename,obj))
        else:
            previous=s['people'][-1]['id']
            require(previous in s['previews'] if stage=='preview' else len(s['delivered'])==len(s['people']),'File not released yet.')
            row=db.execute('SELECT filename,object FROM files WHERE room=? AND uid=? AND stage=?',(s['room'],previous,stage)).fetchone()
            require(row,'File unavailable.')
            content,_=transfer(row[1])
            require(content,'File unavailable.')
            return (row[0],content),None
    s.pop('maximum',None)
    s['private']=True
    return exchange.marketplace(db,s),None

def execute(op,cookie,d,raw):
    for _ in range(4):
        payload,tag=transfer(DBKEY)
        with closing(sqlite3.connect(':memory:')) as db:
            if payload:
                if not tag:raise RuntimeError('Storage ETag unavailable')
                db.deserialize(payload)
            with db:
                result=perform(db,op,cookie,d,raw)
            if db.total_changes:
                try:transfer(DBKEY,db.serialize(),tag)
                except Conflict:continue
            return result
    raise ValueError('Exchange changed during your request. Please refresh.')

class Workspace(BaseHTTPRequestHandler):
    def respond(self,code,obj,cookie=None):
        binary=isinstance(obj,tuple)
        body=obj[1] if binary else json.dumps(obj).encode()
        self.send_response(code)
        self.send_header('Cache-Control','private, no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Type','application/octet-stream' if binary else 'application/json')
        if binary:self.send_header('Content-Disposition',"attachment; filename*=UTF-8''"+quote(obj[0]))
        if cookie is not None:
            age=(300 if 'message' in obj else 86400) if cookie else 0
            self.send_header('Set-Cookie',f'{COOKIE}={cookie}; HttpOnly; Path=/; Secure; SameSite=Strict; Max-Age={age}')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def route(self):
        try:
            op=self.operation
            query={k:v[0] for k,v in parse_qs(urlsplit(self.path).query).items()}
            jar=SimpleCookie(self.headers.get('Cookie',''))
            cookie=jar[COOKIE].value if COOKIE in jar else ''
            raw=None
            if self.command=='POST':
                require(op in ('auth','trade','upload','deals') and self.headers.get('Origin')==ORIGIN,'Use the Loopact website.')
                binary=op=='upload' or (op=='deals' and query.get('action')=='deliver')
                length=int(self.headers.get('Content-Length',0))
                require(0<length<=(3*1024**2 if binary else 16384),'Invalid size. File limit is 3 MB.')
                raw=self.rfile.read(length)
                if not binary:
                    require(self.headers.get_content_type()=='application/json','Expected JSON.')
                    query=json.loads(raw)
                    require(isinstance(query,dict),'Invalid request.')
                    if op=='deals':require(query.get('action')!='deliver','Upload a file.')
            else:
                require(op in ('me','download','deals'),'POST required.')
                if op=='deals':require(query.get('action','view') in ('view','download'),'POST required.')
            result,cookie=execute(op,cookie,query,raw)
            self.respond(200,result,cookie)
        except PermissionError:self.respond(401,{'error':'Sign in again to continue.'})
        except ValueError as e:self.respond(400,{'error':str(e)[:170]})
        except (TypeError,KeyError,RecursionError,OverflowError):self.respond(400,{'error':'Invalid request.'})
        except Exception as exc:
            print('Workspace service:',type(exc).__name__)
            self.respond(503,{'error':'Workspace temporarily unavailable. Please retry.'})
    do_POST=route
    do_GET=route
