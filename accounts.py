"""Local, same-origin accounts and participant-scoped delivery vault."""
import hashlib, hmac, json, re, secrets, sqlite3, time
from contextlib import closing
from http.cookies import SimpleCookie
from urllib.parse import urlsplit, parse_qs, quote
from threading import Lock
import exchange

attempts = {}
guard = Lock()

def require(ok, message):
    if not ok:
        raise ValueError(message)

def digest(raw):
    return hashlib.sha256(raw.encode()).hexdigest()

def token(h):
    cookie = SimpleCookie()
    cookie.load(h.headers.get('Cookie',''))
    return digest(cookie['loopact'].value if 'loopact' in cookie else '')

def setup(db):
    db.execute('CREATE TABLE IF NOT EXISTS accounts (uid TEXT PRIMARY KEY, login TEXT UNIQUE, display TEXT, salt BLOB, passkey BLOB)')
    db.execute('CREATE TABLE IF NOT EXISTS logins (session TEXT PRIMARY KEY, account TEXT, expiry INTEGER)')
    db.execute('CREATE TABLE IF NOT EXISTS assets (room TEXT, provider TEXT, stage TEXT, filename TEXT, content BLOB, PRIMARY KEY(room,provider,stage))')
    db.execute('DELETE FROM logins WHERE expiry <= ?', (time.time(),))

def auth(db,h,d):
    login, name, pw = d.get('login'),d.get('name'),d.get('password')
    require(isinstance(login,str) and re.fullmatch('[a-zA-Z0-9_.-]{3,32}',login),'Use a 3 to 32 character username.')
    login=login.lower()
    require(isinstance(pw,str) and 10<=len(pw)<=200,'Use a password with 10 to 200 characters.')
    with guard:
        recent=[x for x in attempts.get(login,[]) if time.time()-x<60]
        require(len(recent)<8,'Too many attempts. Try again in a minute.')
        attempts[login]=recent+[time.time()]
    row=db.execute('SELECT uid,salt,passkey FROM accounts WHERE login=?',(login,)).fetchone()
    salt=row[1] if row else secrets.token_bytes(16)
    key=hashlib.pbkdf2_hmac('sha256',pw.encode(),salt,600000)
    if d['action']=='signup':
        require(not row,'Username already taken.')
        require(isinstance(name,str) and 1<=len(name.strip())<=16 and all(c.isalnum() or c in ' -.' for c in name),'Use up to 16 letters, spaces, numbers, dots or hyphens.')
        uid=secrets.token_hex(12)
        db.execute('INSERT INTO accounts VALUES (?,?,?,?,?)',(uid,login,name.strip(),salt,key))
    else:
        require(row and hmac.compare_digest(row[2],key),'Incorrect username or password.')
        uid=row[0]
    attempts.pop(login,None)
    raw=secrets.token_urlsafe(32)
    db.execute('DELETE FROM logins WHERE session=?',(token(h),))
    db.execute('INSERT INTO logins VALUES (?,?,?)',(digest(raw),uid,int(time.time())+86400))
    h.cookie='loopact='+raw+'; HttpOnly; SameSite=Strict; Path=/; Max-Age=86400'
    return {'ok':True}

def read(h,limit):
    size=int(h.headers.get('Content-Length',0))
    require(0<size<=limit,'Choose a nonempty file up to 10 MB.' if limit>20000 else 'Invalid request size.')
    return h.rfile.read(size)

def state(db,user,d=None):
    s=exchange.execute(db,*user,d)
    s['private']=True
    s.pop("maximum", None)
    return s

def route(h,dbpath,agent=False):
    path=urlsplit(h.path)
    q={k:v[0] for k,v in parse_qs(path.query).items()}
    post=h.command=='POST'
    marker=h.headers.get('Host','')
    require(marker in ('127.0.0.1:'+str(h.server.server_port),'localhost:'+str(h.server.server_port)),'Use the local Loopact address.')
    if post:
        require(h.headers.get('Origin','http://'+marker)=='http://'+marker,'Invalid origin.')
    d={}
    if post and not agent and path.path!='/api/upload':
        require(h.headers.get_content_type()=='application/json','Expected JSON.')
        d=json.loads(read(h,16384))
        require(isinstance(d,dict),'Invalid request.')
    with closing(sqlite3.connect(dbpath,timeout=10)) as db, db:
        db.execute('BEGIN IMMEDIATE')
        setup(db)
        if path.path=='/api/auth' and post:
            if d.get('action')=='logout':
                db.execute('DELETE FROM logins WHERE session=?',(token(h),))
                h.cookie='loopact=; Path=/; HttpOnly; SameSite=Strict; Max-Age=0'
                return {'ok':True}
            require(d.get('action') in ('signup','signin'),'Invalid action.')
            return auth(db,h,d)
        user=db.execute('SELECT uid,display FROM accounts JOIN logins ON uid=account WHERE session=?',(token(h),)).fetchone()
        if not user:
            raise PermissionError('Sign in to continue.')
        if agent:
            s=exchange.execute(db,*user)
            s['private']=True
            if s.get('room'):
                members=[json.loads(r[0]) for r in db.execute("SELECT details FROM loop_listings WHERE room=?",(s["room"],))]
                s["minimum"]=max((p["minimum"] for p in members if "Launch video" in (p["offer"],p["need"])),default=1)
            return s
        if path.path=='/api/me' and not post:
            return state(db,user)
        if path.path=='/api/trade' and post:
            require(d.get('action') in ('approve','counter','withdraw','accept','review','reject','search'),'Invalid action.')
            if d['action']!='search':
                require(d.get('room')==state(db,user).get('room'),'Exchange changed. Refresh first.')
            return state(db,user,d)
        s=state(db,user)
        room=s.get('room')
        require(room and room==q.get('room') and s['status'] in ('active','completed') and not s['paused'],'Exchange unavailable.')
        stage=q.get('stage')
        require(stage in ('preview','final'),'Unknown stage.')
        if path.path=='/api/upload' and post:
            filename=q.get('file','')
            require(bool(re.fullmatch(r'[\w .()-]{1,100}\.(?:png|jpe?g|pdf|zip|webm|mp4|txt)',filename,re.I)),'Use PNG, JPG, PDF, ZIP, MP4, WebM or TXT and a simple filename.')
            require(user[0] not in s['previews' if stage=='preview' else 'delivered'],'Already submitted.')
            body=read(h,10*1024**2)
            result=state(db,user,dict(action='preview' if stage=='preview' else 'deliver',room=room,revision=int(q['revision'])))
            db.execute('INSERT OR REPLACE INTO assets VALUES (?,?,?,?,?)',(room,user[0],stage,filename,body))
            return result
        if path.path=='/api/download' and not post:
            provider=s['people'][-1]['id']
            if stage=='final':
                require(len(s['delivered'])==len(s['people']),'Waiting for all final files.')
            else:
                require(provider in s['previews'],'Preview unavailable.')
            row=db.execute('SELECT filename,content FROM assets WHERE room=? AND provider=? AND stage=?',(room,provider,stage)).fetchone()
            require(row,'File unavailable.')
            h.send_response(200)
            h.send_header('Cache-Control','no-store')
            h.send_header('Content-Type','application/octet-stream')
            h.send_header('Content-Disposition',"attachment; filename*=UTF-8''"+quote(row[0]))
            h.send_header('Content-Length',str(len(row[1])))
            h.end_headers()
            h.wfile.write(row[1])
            return None
        raise ValueError('Invalid request.')
