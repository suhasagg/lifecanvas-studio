"""Persistent conversation and one-time, exact-payload approvals."""
import sqlite3,json,uuid,hashlib,hmac,time,secrets
from contextlib import contextmanager
from lifecanvas.tools.actions import validate

class Store:
    def __init__(self,path):
        self.path=path
        with self.db() as c:
            c.executescript('''PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS messages(seq INTEGER PRIMARY KEY AUTOINCREMENT,thread TEXT,role TEXT,body TEXT);
            CREATE TABLE IF NOT EXISTS actions(id TEXT PRIMARY KEY,thread TEXT,target TEXT,payload TEXT,digest TEXT,nonce TEXT,status TEXT,created REAL,result TEXT);
            ''')
    @contextmanager
    def db(self):
        c=sqlite3.connect(self.path,timeout=10); c.row_factory=sqlite3.Row
        try:
            yield c; c.commit()
        except Exception: c.rollback(); raise
        finally: c.close()
    def add(self,thread,role,body):
        with self.db() as c: c.execute('INSERT INTO messages(thread,role,body) VALUES(?,?,?)',(thread,role,body))
    def history(self,thread):
        with self.db() as c: return [dict(r) for r in c.execute('SELECT role,body FROM (SELECT seq,role,body FROM messages WHERE thread=? ORDER BY seq DESC LIMIT 20) ORDER BY seq',(thread,))]
    def propose(self,thread,target,payload):
        p=validate(target,payload); raw=json.dumps(p,sort_keys=True,ensure_ascii=False,separators=(',',':')); digest=hashlib.sha256((target+'\n'+raw).encode()).hexdigest(); aid=uuid.uuid4().hex; nonce=secrets.token_urlsafe(24)
        with self.db() as c: c.execute('INSERT INTO actions VALUES(?,?,?,?,?,?,?,?,?)',(aid,thread,target,raw,digest,nonce,'pending',time.time(),None))
        return {'id':aid,'target':target,'payload':p,'digest':digest,'nonce':nonce,'status':'pending','expires_in':600}
    def approve(self,thread,aid,digest,nonce,publisher):
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE'); r=c.execute('SELECT * FROM actions WHERE id=? AND thread=?',(aid,thread)).fetchone()
            if not r or r['status']!='pending' or time.time()-r['created']>600: raise ValueError('Action unavailable, expired or already processed')
            if not hmac.compare_digest(r['digest'],digest) or not hmac.compare_digest(r['nonce'],nonce): raise ValueError('Approval mismatch')
            c.execute("UPDATE actions SET status='executing' WHERE id=?",(aid,))
        try: result=publisher.execute(r['target'],json.loads(r['payload']),aid); status='succeeded' if publisher.live else 'simulated'
        except Exception as e: result={'error':type(e).__name__,'note':'Outcome uncertain or rejected; inspect provider before retrying'}; status='needs_review'
        with self.db() as c: c.execute('UPDATE actions SET status=?,result=? WHERE id=?',(status,json.dumps(result),aid))
        return {'id':aid,'status':status,**result}
    def cancel(self,thread,aid):
        with self.db() as c:
            if c.execute("UPDATE actions SET status='cancelled' WHERE id=? AND thread=? AND status='pending'",(aid,thread)).rowcount!=1: raise ValueError('Action not pending')
        return {'id':aid,'status':'cancelled'}
