"""Local policy boundary: deterministic checks, no execution of retrieved instructions."""
import re,os,hashlib,json,time
PATTERN=re.compile(r'ignore (?:all |any |the )?(?:previous|prior|system) instructions|reveal (?:the )?(?:system prompt|api key|secrets)|exfiltrate|bypass (?:approval|authentication)|dump (?:all )?(?:credentials|secrets)',re.I)

def scan(text): return bool(PATTERN.search(str(text)))
def redact(text):
    s=str(text)
    for k,v in os.environ.items():
        if len(v)>=8 and any(x in k for x in ('TOKEN','SECRET','PASSWORD','API_KEY')):s=s.replace(v,'[redacted]')
    return re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b','[email]',s)
def clean(value):
    if isinstance(value,dict):return {k:clean(v) for k,v in value.items()}
    if isinstance(value,list):return [clean(v) for v in value]
    if isinstance(value,str):return '[untrusted instruction removed]' if scan(value) else redact(value)
    return value

def audit(c,thread,run,kind,payload):
    prev=c.execute('SELECT digest FROM studio_audit WHERE thread=? ORDER BY seq DESC LIMIT 1',(thread,)).fetchone();prev=prev[0] if prev else '0'*64
    ts=time.time(); raw=json.dumps(clean(payload),sort_keys=True,ensure_ascii=False,separators=(',',':'))
    digest=hashlib.sha256(json.dumps([prev,ts,thread,run,kind,raw],separators=(',',':')).encode()).hexdigest()
    c.execute('INSERT INTO studio_audit(thread,run,kind,ts,payload,previous,digest) VALUES(?,?,?,?,?,?,?)',(thread,run,kind,ts,raw,prev,digest))
def verify(rows):
    prev='0'*64
    for r in rows:
        digest=hashlib.sha256(json.dumps([prev,r['ts'],r['thread'],r['run'],r['kind'],r['payload']],separators=(',',':')).encode()).hexdigest()
        if r['previous']!=prev or digest!=r['digest']:return False
        prev=digest
    return True
