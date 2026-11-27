"""Local single-operator application. Never expose on a public network without auth."""
import argparse, uuid, re, os
from pathlib import Path
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
import json, hmac
from lifecanvas.runtime import Runtime,GRAPH
from lifecanvas.subgraphs.action import ActionBatch
from lifecanvas.tools.catalog import inventory
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from lifecanvas.config import Settings
from lifecanvas.assistant import Assistant
from lifecanvas.tools.actions import Publisher,TARGETS
from lifecanvas.tools.community import Community
from lifecanvas.tools.discovery import HANDOFFS

STATIC=Path(__file__).parent/'static'
class Ask(BaseModel):
    query:str=Field(min_length=1,max_length=2000); city:str=Field(default='Delhi',max_length=100); country:str=Field(default='IN',pattern=r'^[A-Z]{2}$'); engine:str='standard'
class Proposal(BaseModel): target:str; payload:dict
class Approval(BaseModel): digest:str; nonce:str
class Match(BaseModel): city:str='Delhi'; interests:list[str]=Field(default_factory=list,max_length=20)
class Invite(BaseModel): recipient:str
class Respond(BaseModel): accept:bool

def create_app(settings=None,assistant=None,publisher=None):
    settings=settings or Settings.from_env(); assistant=assistant or Assistant(settings); store=assistant.store; community=Community(store,settings.live); publisher=publisher or Publisher(settings.live)
    runtime=Runtime(assistant); batches=ActionBatch(store,publisher)
    app=FastAPI(title='LifeCanvas Studio',version='0.2.0'); app.mount('/static',StaticFiles(directory=STATIC),name='static')
    def thread(req):
        v=req.headers.get('X-Session-ID','');
        if not re.fullmatch(r'[a-f0-9-]{32,36}',v): raise HTTPException(400,'Valid local session ID required')
        return v
    @app.middleware('http')
    async def local_only(req,call_next):
        # Host/origin checks protect local browser access from cross-site mutations.
        host=req.headers.get('host','').split(':')[0]; origin=req.headers.get('origin')
        if host not in ('localhost','127.0.0.1','testserver') or (origin and origin not in ('http://'+req.headers.get('host',''),'https://'+req.headers.get('host',''))):
            from fastapi.responses import JSONResponse
            return JSONResponse({'detail':'Local app only'},403)
        token=os.getenv('LIFECANVAS_API_TOKEN','')
        if token and req.url.path.startswith('/api/') and not hmac.compare_digest(req.headers.get('Authorization',''),'Bearer '+token):
            from fastapi.responses import JSONResponse
            return JSONResponse({'detail':'Unauthorized'},401)
        response=await call_next(req)
        response.headers['X-Content-Type-Options']='nosniff';response.headers['Referrer-Policy']='no-referrer';response.headers['X-Frame-Options']='DENY'
        response.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        return response
    @app.get('/')
    def index(): return FileResponse(STATIC/'index.html')
    @app.get('/api/status')
    def status(): return {'mode':'live' if settings.live else 'demo','targets':TARGETS,'handoffs':HANDOFFS,'native_agent':bool(os.getenv('OPENAI_API_KEY'))}
    @app.post('/api/ask')
    def ask(p:Ask,req:Request):
        tid=thread(req)
        if p.engine=='langgraph':
            if not settings.live: raise HTTPException(400,'Native model engine requires live mode and credentials')
            from lifecanvas.graph import ask_native
            return ask_native(assistant,tid,p.query,p.city,p.country)
        return assistant.ask(tid,p.query,p.city,p.country)
    @app.get('/api/history')
    def history(req:Request): return store.history(thread(req))
    @app.post('/api/actions')
    def propose(p:Proposal,req:Request):
        try: return store.propose(thread(req),p.target,p.payload)
        except (ValueError,TypeError) as e: raise HTTPException(400,str(e))
    @app.post('/api/actions/{aid}/approve')
    def approve(aid:str,p:Approval,req:Request):
        try: return store.approve(thread(req),aid,p.digest,p.nonce,publisher)
        except ValueError as e: raise HTTPException(409,str(e))
    @app.post('/api/actions/{aid}/cancel')
    def cancel(aid:str,req:Request):
        try: return store.cancel(thread(req),aid)
        except ValueError as e: raise HTTPException(409,str(e))
    @app.post('/api/community/profile')
    def profile(p:dict,req:Request):
        try: return community.profile(thread(req),p)
        except ValueError as e: raise HTTPException(400,str(e))
    @app.post('/api/community/match')
    def match(p:Match,req:Request): return community.match(thread(req),p.city,p.interests)
    @app.post('/api/community/invite')
    def invite(p:Invite,req:Request):
        try: return community.invite(thread(req),p.recipient)
        except ValueError as e: raise HTTPException(400,str(e))
    @app.get('/api/community/inbox')
    def inbox(req:Request): return community.inbox(thread(req))
    @app.post('/api/community/inbox/{iid}')
    def respond(iid:str,p:Respond,req:Request):
        try: return community.respond(thread(req),iid,p.accept)
        except ValueError as e: raise HTTPException(400,str(e))
    @app.post('/api/studio/runs')
    def run_studio(p:Ask,req:Request):
        strategy=p.engine if p.engine in ('offline','balanced','speed','quality','native-supervisor') else 'offline'
        return runtime.start(thread(req),p.query,p.city,p.country,strategy)
    @app.get('/api/studio/runs')
    def run_history(req:Request):return runtime.list(thread(req))
    @app.get('/api/studio/runs/{rid}')
    def run_detail(rid:str,req:Request):
        try:return runtime.get(thread(req),rid)
        except ValueError as e:raise HTTPException(404,str(e))
    @app.get('/api/studio/runs/{rid}/events')
    def run_events(rid:str,req:Request):
        try:events=runtime.get(thread(req),rid)['events']
        except ValueError as e:raise HTTPException(404,str(e))
        return StreamingResponse(iter('data: '+json.dumps(e)+'\n\n' for e in events),media_type='text/event-stream')
    @app.post('/api/studio/runs/{rid}/resume')
    def resume(rid:str,req:Request):
        try:return runtime.resume(thread(req),rid)
        except ValueError as e:raise HTTPException(409,str(e))
    @app.get('/api/studio/memory')
    def memory(req:Request):return runtime.memory(thread(req))
    @app.get('/api/studio/audit')
    def audit(req:Request):return runtime.audit(thread(req))
    @app.get('/api/studio/recovery')
    def recovery(req:Request):return runtime.recovery(thread(req))
    @app.get('/api/studio/connectors')
    def connectors():return inventory(settings.live)
    @app.get('/api/studio/graph')
    def graph():return {'mermaid':GRAPH}
    @app.post('/api/studio/batches')
    def batch(p:dict,req:Request):
        try:return batches.propose(thread(req),p.get('actions'))
        except (ValueError,TypeError,KeyError) as e:raise HTTPException(400,str(e))
    @app.get('/api/studio/batches')
    def batch_list(req:Request):return batches.list(thread(req))
    @app.post('/api/studio/batches/{bid}/decision')
    def batch_decide(bid:str,p:dict,req:Request):
        try:return batches.decide(thread(req),bid,p.get('approved'))
        except ValueError as e:raise HTTPException(409,str(e))
    return app

def main():
    import uvicorn
    parser=argparse.ArgumentParser(); parser.add_argument('--port',type=int,default=8765); parser.add_argument('--recover-stopped-runs',action='store_true',help='Mark interrupted reads after confirming old process is stopped'); args=parser.parse_args(); settings=Settings.from_env(); assistant=Assistant(settings); runtime=Runtime(assistant);
    if args.recover_stopped_runs:
        with assistant.store.db() as c: c.execute("UPDATE studio_runs SET status='interrupted' WHERE status IN ('running','recovering')")
    uvicorn.run(create_app(settings,assistant),host='127.0.0.1',port=args.port)
if __name__=='__main__': main()
