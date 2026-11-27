"""Durable supervisor: explicit stage snapshots, bounded fan-out, critic, composer.
Read-only runs can be manually resumed after an interruption; writes never replay.
"""
import json,uuid,time,re
from concurrent.futures import ThreadPoolExecutor
from lifecanvas.security import audit,verify,clean,scan,redact
from lifecanvas.tools.lifestyle import LifestyleDiscovery
from lifecanvas.subgraphs.discovery import execute
from lifecanvas.subgraphs.creative import draft
from lifecanvas.providers.router import ModelRouter

SCOPES={'experiences':r'concert|cricket|football|event|movie|cinema|festival|music|sports|gig|outing|weekend','dining':r'restaurant|cafe|coffee|food|dinner|lunch|brunch|meal','culture':r'\bbook[s]?\b(?!\s+(?:a|an|the|tickets?))|reading|novel|museum|gallery|artwork|trending movie|watchlist','fitness':r'fitness|strava|cycling|running|workout|5k','travel':r'flight|travel|trip|holiday|airport|itinerary','community':r'friend|circle|meet people|similar interests','research':r'research|blog|sources|guide|trends','creative':r'write|draft|caption|publish|post|blog|campaign'}
GRAPH='flowchart TD\n  Start --> Recall --> Sentinel --> Planner\n  Planner --> Experiences & Dining & Culture & Fitness & Travel & Community & Research & Creative\n  Experiences & Dining & Culture & Fitness & Travel & Community & Research & Creative --> Critic --> Composer --> Remember --> End\n  Critic -. bounded revision .-> Planner\n  Composer -. separate explicit form .-> Approval --> Execution --> Receipt'

def plan(goal):
    matches=[k for k,v in SCOPES.items() if re.search(v,goal,re.I)]
    return [{'id':f't{i+1}','agent':a} for i,a in enumerate(matches[:8])]

class Runtime:
    def __init__(self,assistant):
        self.store=assistant.store;self.settings=assistant.settings;self.discovery=LifestyleDiscovery(self.settings.live);self.model=ModelRouter();self.assistant=assistant
        with self.store.db() as c:
            c.executescript('''CREATE TABLE IF NOT EXISTS studio_runs(id TEXT PRIMARY KEY,thread TEXT,goal TEXT,city TEXT,country TEXT,strategy TEXT,status TEXT,created REAL,updated REAL,data TEXT);
            CREATE TABLE IF NOT EXISTS studio_events(seq INTEGER PRIMARY KEY AUTOINCREMENT,run TEXT,stage TEXT,ts REAL,detail TEXT);
            CREATE TABLE IF NOT EXISTS studio_memory(thread TEXT,layer TEXT,key TEXT,value TEXT,updated REAL,PRIMARY KEY(thread,layer,key));
            CREATE TABLE IF NOT EXISTS studio_audit(seq INTEGER PRIMARY KEY AUTOINCREMENT,thread TEXT,run TEXT,kind TEXT,ts REAL,payload TEXT,previous TEXT,digest TEXT);''')
    def get(self,thread,rid):
        with self.store.db() as c:
            r=c.execute('SELECT * FROM studio_runs WHERE id=? AND thread=?',(rid,thread)).fetchone()
            if not r:raise ValueError('Run not found')
            out=dict(r);out.update(json.loads(out.pop('data')));out.pop('thread');out['events']=[{**dict(e),'detail':json.loads(e['detail'])} for e in c.execute('SELECT stage,ts,detail FROM studio_events WHERE run=? ORDER BY seq',(rid,))];return out
    def list(self,thread):
        with self.store.db() as c:return [dict(x) for x in c.execute('SELECT id,goal,status,updated FROM studio_runs WHERE thread=? ORDER BY updated DESC LIMIT 50',(thread,))]
    def stage(self,thread,rid,status,stage,data,detail=None):
        with self.store.db() as c:
            c.execute('BEGIN IMMEDIATE');c.execute('UPDATE studio_runs SET status=?,updated=?,data=? WHERE thread=? AND id=?',(status,time.time(),json.dumps(clean(data)),thread,rid));c.execute('INSERT INTO studio_events(run,stage,ts,detail) VALUES(?,?,?,?)',(rid,stage,time.time(),json.dumps(clean(detail or {}))));audit(c,thread,rid,stage,detail or {})
    def start(self,thread,goal,city,country,strategy='offline'):
        rid=uuid.uuid4().hex; goal=redact(goal); now=time.time()
        with self.store.db() as c:c.execute('INSERT INTO studio_runs VALUES(?,?,?,?,?,?,?,?,?,?)',(rid,thread,goal,city,country,strategy,'queued',now,now,'{}'))
        return self.run(thread,rid)
    def resume(self,thread,rid):
        with self.store.db() as c:
            c.execute('BEGIN IMMEDIATE');r=c.execute('SELECT status,updated FROM studio_runs WHERE thread=? AND id=?',(thread,rid)).fetchone()
            if not r or r['status'] not in ('failed','queued','interrupted'):raise ValueError('Only interrupted read-only runs may resume')
            c.execute('UPDATE studio_runs SET status=? WHERE id=?',('recovering',rid))
        return self.run(thread,rid)
    def run(self,thread,rid):
        with self.store.db() as c:
            c.execute('BEGIN IMMEDIATE');r=c.execute('SELECT * FROM studio_runs WHERE id=? AND thread=?',(rid,thread)).fetchone()
            if not r or r['status'] not in ('queued','recovering'):raise ValueError('Run cannot execute')
            c.execute('UPDATE studio_runs SET status=?,updated=? WHERE id=?',('running',time.time(),rid))
        goal,city,country,strategy=r['goal'],r['city'],r['country'],r['strategy'];data={'mode':'live' if self.settings.live else 'demo','plan':[],'results':[],'warnings':[],'answer':'','critique':{},'model':{'provider':'offline'}}
        try:
            memory=self.memory(thread); data['recall']={'layers':{k:len(v) for k,v in memory.items()},'previous_goal':memory['past_tasks'][0]['value']['goal'] if memory['past_tasks'] else None}
            self.stage(thread,rid,'running','recall',data,data['recall'])
            self.stage(thread,rid,'running','sentinel',data,{'blocked':scan(goal)})
            if scan(goal):
                data['answer']='Request blocked by the instruction and credential protection policy.';self.stage(thread,rid,'blocked','blocked',data);return self.get(thread,rid)
            effective_goal=goal
            if not plan(goal) and re.search(r'\b(again|more|similar|another|same|continue)\b',goal,re.I) and data['recall']['previous_goal']:
                effective_goal=data['recall']['previous_goal']+'; '+goal
            tasks=plan(effective_goal);data['plan']=tasks;self.stage(thread,rid,'running','planner',data,{'tasks':tasks})
            # Parallel branches own their results; only supervisor writes the checkpoint.
            def work(task):
                if task['agent']=='creative':
                    return draft(effective_goal,city)
                return execute(self,task,effective_goal,city,country,thread)
            if strategy=='native-supervisor':
                from lifecanvas.supervisor import build_supervisor
                result=build_supervisor(self).invoke({'goal':effective_goal,'city':city,'country':country,'thread':thread,'results':[]})
                results=result.get('results',[]);data['model']={'provider':'native LangGraph · deterministic'}
            else:
                with ThreadPoolExecutor(max_workers=4) as pool: results=list(pool.map(work,tasks))
            data['results']=results
            for x in results:self.stage(thread,rid,'running','specialist:'+x['agent'],data,{'tools':x['tools'],'cards':len(x['cards']),'latency_ms':x['latency_ms']})
            # Critic checks plan coverage, not semantic correctness. Retry once only in offline mode;
            # external provider errors are surfaced instead of repeating requests.
            missing=[t for t in tasks if not any(x['agent']==t['agent'] for x in results)]
            if missing and not self.settings.live:
                results.extend(work(t) for t in missing);self.stage(thread,rid,'running','revision',data,{'count':len(missing)})
            warnings=[w for x in results for w in x['warnings']];data['warnings']=warnings
            data['critique']={'planned':len(tasks),'completed':len(results),'provider_warnings':len(warnings),'checks':{'branch_coverage':len(tasks)==len(results),'no_external_writes':True,'demo_labels':all(c.get('demo') or c.get('url') or c.get('provider') for x in results for c in x['cards'])},'note':'Structural checks only; not an independent semantic score.'}
            self.stage(thread,rid,'running','critic',data,data['critique'])
            if any(x['agent']=='creative' for x in results) and self.settings.live and strategy not in ('offline','native-supervisor'):
                text,trace=self.model.complete(goal+' in '+city,strategy);data['model']=trace
                if text:next(x for x in results if x['agent']=='creative')['draft']=text
            parts=[f"{x['agent'].title()}: {len(x['cards'])} discovery results"+(f", {len(x['warnings'])} warning(s)" if x['warnings'] else '') for x in results if x['agent']!='creative']
            creative=next((x['draft'] for x in results if x['agent']=='creative'),None)
            data['answer']=('Your plan for '+city+':\n'+'\n'.join(parts) if parts else 'Tell me what you would like to explore.')+ ('\n\nDraft: '+creative if creative else '')+'\n\nVerify provider details before committing. Nothing has been booked, sent or purchased.'
            if not self.settings.live:data['answer']+=' Demo results are illustrative.'
            self.stage(thread,rid,'running','composer',data)
            self.remember(thread,rid,goal,city,data);self.stage(thread,rid,'completed','remember',data,{'memory':'updated'})
        except Exception as exc:
            data['warnings'].append('Run stopped: '+type(exc).__name__);self.stage(thread,rid,'failed','error',data,{'error':type(exc).__name__})
        return self.get(thread,rid)
    def remember(self,thread,rid,goal,city,data):
        if scan(goal):return
        now=time.time();entries=[('conversation',rid,{'goal':goal,'answer':data['answer']}),('past_tasks',rid,{'goal':goal,'agents':[t['agent'] for t in data['plan']]}),('skills',','.join(t['agent'] for t in data['plan']) or 'general',{'workflow':[t['agent'] for t in data['plan']]}),('preferences','city',{'city':city})]
        # Source references only, no private fitness activity or unverified demo claims.
        for x in data['results']:
            if x['agent'] in ('fitness','community'):continue
            for card in x['cards']:
                if card.get('url') and not card.get('demo') and card.get('provider') not in ('App handoff','Handoff'):entries.append(('knowledge',card['url'],{'title':card.get('title'),'url':card['url'],'status':'provider_reference_not_independently_verified'}))
        with self.store.db() as c:
            for layer,key,value in entries:c.execute('INSERT OR REPLACE INTO studio_memory VALUES(?,?,?,?,?)',(thread,layer,key,json.dumps(clean(value)),now))
    def memory(self,thread):
        result={k:[] for k in ('working','conversation','past_tasks','knowledge','skills','preferences')};result['working']=self.list(thread)[:5]
        with self.store.db() as c:
            for row in c.execute('SELECT layer,key,value FROM studio_memory WHERE thread=? ORDER BY updated DESC LIMIT 100',(thread,)):result[row['layer']].append({'key':row['key'],'value':json.loads(row['value'])})
        return result
    def audit(self,thread):
        with self.store.db() as c:rows=[dict(x) for x in c.execute('SELECT * FROM studio_audit WHERE thread=? ORDER BY seq',(thread,))]
        return {'verified':verify(rows),'count':len(rows),'entries':rows[-50:]}
    def recovery(self,thread):
        # Explicit recovery only after operator has stopped the old process; no forced takeover of a live run.
        with self.store.db() as c:return [dict(x) for x in c.execute("SELECT id,goal,status,updated FROM studio_runs WHERE thread=? AND status IN ('running','recovering','queued','failed','interrupted')",(thread,))]
