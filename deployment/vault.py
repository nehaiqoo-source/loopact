"""Small pilot only. Immutable uploads, optimistic writes for the shared SQLite snapshot."""
import http.client, os, re
from urllib.parse import quote

class Conflict(Exception): pass

def transfer(key,body=None,etag=None):
    token=os.environ['BLOB_READ_WRITE_TOKEN']
    store=token.split('_')[3]
    if not re.fullmatch('[a-zA-Z0-9]+',store):
        raise RuntimeError('Invalid store')
    headers={'Authorization':'Bearer '+token}
    if body is None:
        host=store.lower()+'.private.blob.vercel-storage.com'
        path='/'+quote(key)+'?cache=0'
    else:
        host='vercel.com'
        path='/api/blob/?pathname='+quote(key,safe='')
        headers.update({'x-api-version':'13','x-vercel-blob-store-id':store,
                        'x-vercel-blob-access':'private','x-add-random-suffix':'0',
                        'x-content-type':'application/octet-stream',
                        'x-allow-overwrite':'1' if etag else '0'})
        if etag: headers['x-if-match']=etag
    conn=http.client.HTTPSConnection(host,timeout=10)
    try:
        conn.request('GET' if body is None else 'PUT',path,body,headers)
        res=conn.getresponse()
        data=res.read()
        if body is None and res.status==404: return None,None
        if res.status in (409,412) or (res.status==400 and b'already exists' in data):raise Conflict()
        if not 200<=res.status<300: raise RuntimeError('Storage response '+str(res.status))
        return data,res.getheader('etag')
    finally:
        conn.close()
