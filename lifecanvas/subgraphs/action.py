"""Batch proposals, immutable payload fingerprints and partial decisions.
Each selected action uses the existing durable, one-shot action ledger. An action
that was executing at a crash is never replayed automatically.
"""
import json,uuid,time
from lifecanvas.tools.actions import validate
from lifecanvas.security import audit
class ActionBatch:
    def __init__(self,store,publisher):
        self.store=store;self.publisher=publisher
        with store.db() as c:c.execute('CREATE TABLE IF NOT EXISTS studio_batches(id TEXT PRIMARY KEY,thread TEXT,actions TEXT,status TEXT,created REAL,result TEXT)')
    def propose(self,thread,actions):
        if not isinstance(actions,list) or not 1<=len(actions)<=10:raise ValueError('Review one to ten actions')
        for a in actions:validate(a['target'],a['payload'])
        steps=[self.store.propose(thread,a['target'],a['payload']) for a in actions];bid=uuid.uuid4().hex
        with self.store.db() as c:c.execute('INSERT INTO studio_batches VALUES(?,?,?,?,?,?)',(bid,thread,json.dumps(steps),'pending',time.time(),None));audit(c,thread,bid,'batch_proposed',{'targets':[a['target'] for a in steps]})
        return {'id':bid,'status':'pending','actions':steps}
    def get(self,thread,bid):
        with self.store.db() as c:
            r=c.execute('SELECT * FROM studio_batches WHERE thread=? AND id=?',(thread,bid)).fetchone()
            if not r:raise ValueError('Batch unavailable')
            steps=json.loads(r['actions']); statuses={x['id']:dict(x) for x in c.execute('SELECT id,status,result FROM actions WHERE thread=?',(thread,))}
            for a in steps:
                a['status']=statuses.get(a['id'],{}).get('status','unknown')
                if statuses.get(a['id'],{}).get('result'):a['result']=json.loads(statuses[a['id']]['result'])
            return {'id':bid,'status':r['status'],'actions':steps,'result':json.loads(r['result']) if r['result'] else []}
    def list(self,thread):
        with self.store.db() as c:ids=[x['id'] for x in c.execute('SELECT id FROM studio_batches WHERE thread=? ORDER BY created DESC LIMIT 30',(thread,))]
        return [self.get(thread,i) for i in ids]
    def decide(self,thread,bid,approved):
        if not isinstance(approved,list):raise ValueError('Provide approved action ids')
        with self.store.db() as c:
            c.execute('BEGIN IMMEDIATE');r=c.execute('SELECT * FROM studio_batches WHERE thread=? AND id=?',(thread,bid)).fetchone()
            if not r or r['status']!='pending' or time.time()-r['created']>600:raise ValueError('Batch unavailable, expired or already decided')
            steps=json.loads(r['actions']);ids={x['id'] for x in steps}
            if any(not isinstance(i,str) or i not in ids for i in approved):raise ValueError('Unknown approval ID')
            c.execute('UPDATE studio_batches SET status=? WHERE id=?',('executing',bid));audit(c,thread,bid,'batch_decided',{'approved':approved})
        out=[]
        for x in steps:
            try:
                res=self.store.approve(thread,x['id'],x['digest'],x['nonce'],self.publisher) if x['id'] in approved else self.store.cancel(thread,x['id'])
            except ValueError:res={'id':x['id'],'status':'needs_review'}
            out.append(res)
        with self.store.db() as c:c.execute('UPDATE studio_batches SET status=?,result=? WHERE id=?',('completed',json.dumps(out),bid));audit(c,thread,bid,'batch_receipts',out)
        return self.get(thread,bid)
