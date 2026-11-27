"""Local, opt-in community matching. No third-party people scraping or precise location."""
import json, uuid, re, hashlib
from lifecanvas.store import Store
DEMO_PROFILES=[
 {'id':'demo-aya','name':'Aya','city':'Delhi','interests':['music','coffee','art'],'bio':'Indie gigs and weekend gallery walks.'},
 {'id':'demo-dev','name':'Dev','city':'Delhi','interests':['cricket','sports','food'],'bio':'Stadium evenings and street-food trails.'},
 {'id':'demo-mira','name':'Mira','city':'Delhi','interests':['film','coffee','food'],'bio':'Cinema clubs and new cafe discoveries.'},
 {'id':'demo-rio','name':'Rio','city':'Delhi','interests':['music','sports','travel'],'bio':'Concerts, cycling and spontaneous day trips.'},
]
def public_id(thread):
    return hashlib.sha256(("circle-profile:"+thread).encode()).hexdigest()[:24]
def tags(value):
    if not isinstance(value,list): raise ValueError('Provide a list of interests')
    return sorted({re.sub(r'[^\w -]','',str(x)).strip().casefold()[:32] for x in value[:20]}-{''})
class Community:
    def __init__(self,store,live=False):
        self.store=store; self.live=live
        with store.db() as c: c.executescript('''CREATE TABLE IF NOT EXISTS profiles(thread TEXT PRIMARY KEY,name TEXT,city TEXT,interests TEXT,bio TEXT,discoverable INTEGER); CREATE TABLE IF NOT EXISTS invitations(id TEXT PRIMARY KEY,sender TEXT,recipient TEXT,status TEXT,UNIQUE(sender,recipient));''')
    def profile(self,thread,p):
        name=str(p.get('name','')).strip()[:40]; city=str(p.get('city','')).strip()[:80]; interest=tags(p.get('interests',[])); bio=str(p.get('bio',''))[:160]
        if not name or not city or not interest: raise ValueError('Display name, city and interests required')
        if '@' in name or '@' in bio or re.search(r'\d{7,}',bio): raise ValueError('Do not put contact details in a public profile')
        visible=int(p.get('discoverable') is True and p.get('adult_confirmed') is True)
        with self.store.db() as c:
            c.execute('INSERT INTO profiles VALUES(?,?,?,?,?,?) ON CONFLICT(thread) DO UPDATE SET name=excluded.name,city=excluded.city,interests=excluded.interests,bio=excluded.bio,discoverable=excluded.discoverable',(thread,name,city,json.dumps(interest),bio,visible))
        return {'name':name,'city':city,'interests':interest,'discoverable':bool(visible)}
    def match(self,thread,city,interests):
        wanted=set(tags(interests)); out=[]
        with self.store.db() as c:
            rows=[{'id':public_id(r['thread']),'name':r['name'],'city':r['city'],'interests':json.loads(r['interests']),'bio':r['bio']} for r in c.execute('SELECT * FROM profiles WHERE discoverable=1 AND thread!=? AND lower(city)=lower(?)',(thread,city))]
        if not self.live: rows+=DEMO_PROFILES
        for r in rows:
            if r['city'].casefold()!=city.casefold(): continue
            common=sorted(wanted&set(r['interests']));
            if not common: continue
            out.append({**r,'common':common,'score':round(len(common)/len(wanted|set(r['interests']))*100),'demo':r['id'].startswith('demo-')})
        return sorted(out,key=lambda r:(-r['score'],r['name']))[:12]
    def invite(self,thread,recipient):
        if recipient==public_id(thread): raise ValueError('Cannot invite yourself')
        if recipient.startswith('demo-') and not self.live and recipient in {p['id'] for p in DEMO_PROFILES}: return {'status':'simulated','note':'Sample profile; no message sent'}
        with self.store.db() as c:
            sender=c.execute('SELECT * FROM profiles WHERE thread=? AND discoverable=1',(thread,)).fetchone(); target=next((r for r in c.execute('SELECT * FROM profiles WHERE discoverable=1') if public_id(r['thread'])==recipient),None)
            if not sender or not target or sender['city'].casefold()!=target['city'].casefold(): raise ValueError('Both profiles must opt in and share a city')
            c.execute('INSERT OR IGNORE INTO invitations VALUES(?,?,?,?)',(uuid.uuid4().hex,thread,target['thread'],'pending'))
        return {'status':'pending','note':'Invitation stored locally; recipient must accept'}
    def inbox(self,thread):
        with self.store.db() as c: return [dict(r) for r in c.execute('SELECT i.id,i.status,p.name FROM invitations i JOIN profiles p ON i.sender=p.thread WHERE i.recipient=? AND p.discoverable=1',(thread,))]
    def respond(self,thread,invitation,accept):
        status='accepted' if accept is True else 'declined'
        with self.store.db() as c:
            if c.execute("UPDATE invitations SET status=? WHERE id=? AND recipient=? AND status='pending'",(status,invitation,thread)).rowcount!=1: raise ValueError('Invitation not pending')
        return {'status':status}
