import pytest, uuid, httpx, json, time
from fastapi.testclient import TestClient
from lifecanvas.main import create_app
from lifecanvas.config import Settings
from lifecanvas.store import Store
from lifecanvas.tools.actions import Publisher,validate,TARGETS
from lifecanvas.tools.discovery import Discovery
from lifecanvas.tools.http import Transport,ProviderError
from lifecanvas.tools.community import Community
from lifecanvas.agents.router import route

@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(Settings(db=str(tmp_path/'test.sqlite'))))
def h():return {'X-Session-ID':str(uuid.uuid4())}
@pytest.mark.parametrize('q,r',[('Find cricket events','experiences'),('Find music concerts','experiences'),('Book a movie','experiences'),('Find restaurants','dining'),('Find friends with similar interests','community'),('Write a blog','blog'),('Write a tweet','social'),('hello','general')])
def test_route(q,r): assert route(q)==r
@pytest.mark.parametrize('q,r',[('Plan a weekend with music and dinner','experiences'),('Find new cafes','dining'),('Find friends who like music','community'),('Write a blog about music','blog'),('Write a tweet about coffee','social')])
def test_ask(client,q,r):
    x=client.post('/api/ask',headers=h(),json={'query':q}).json();assert x['route']==r and x['cards'] and x['mode']=='demo' and x['trace']
def test_history(client):
    a=h();client.post('/api/ask',headers=a,json={'query':'Find music concerts'});r=client.post('/api/ask',headers=a,json={'query':'What was my last request?'}).json();assert 'Find music concerts' in r['answer'];assert client.get('/api/history',headers=h()).json()==[]
@pytest.mark.parametrize('t,p',[('x',{'text':'Hello'}),('bluesky',{'text':'Hello'}),('linkedin',{'text':'Hello'}),('mastodon',{'text':'Hello'}),('facebook',{'text':'Hello'}),('instagram',{'text':'Hello','image_url':'https://example.com/a.png'}),('wordpress',{'text':'Hello','title':'Guide','status':'publish'}),('telegram',{'text':'Hello'}),('calendar',{'title':'Show','start':'2027-01-01T12:00:00+05:30','end':'2027-01-01T13:00:00+05:30'}),('spotify',{'name':'Weekend'})])
def test_approval(client,t,p):
    a=h();x=client.post('/api/actions',headers=a,json={'target':t,'payload':p}).json(); assert x['status']=='pending'; path='/api/actions/'+x['id']+'/approve'; body={'digest':x['digest'],'nonce':x['nonce']};assert client.post(path,headers=h(),json=body).status_code==409;assert client.post(path,headers=a,json={**body,'nonce':'wrong'}).status_code==409;res=client.post(path,headers=a,json=body).json();assert res['status']=='simulated' and res['mode']=='demo';assert client.post(path,headers=a,json=body).status_code==409
@pytest.mark.parametrize('t,p',[('x',{'text':'x'*281}),('instagram',{'text':'hi','image_url':'file:///tmp/x'}),('wordpress',{'text':'hi'}),('calendar',{'title':'x','start':'2027-01-01','end':'2027-01-02'}),('spotify',{'name':''}),('unsupported',{'text':'x'})])
def test_bad(t,p):
    with pytest.raises(ValueError):validate(t,p)
def test_cancel(client):
    a=h();x=client.post('/api/actions',headers=a,json={'target':'x','payload':{'text':'Hi'}}).json();path='/api/actions/'+x['id'];assert client.post(path+'/cancel',headers=a).json()['status']=='cancelled';assert client.post(path+'/approve',headers=a,json={'digest':x['digest'],'nonce':x['nonce']}).status_code==409
def test_community(client):
    a,b,c=h(),h(),h();base={'city':'Delhi','interests':['music','coffee'],'bio':'Music fan','discoverable':True,'adult_confirmed':True};
    client.post('/api/community/profile',headers=a,json={**base,'name':'A'});client.post('/api/community/profile',headers=b,json={**base,'name':'B'});client.post('/api/community/profile',headers=c,json={**base,'name':'C','adult_confirmed':False});matches=client.post('/api/community/match',headers=a,json={'city':'Delhi','interests':['music']}).json();x=next(x for x in matches if x['name']=='B');assert x['id']!=b['X-Session-ID'];assert not any(x['name']=='C' for x in matches);assert client.post('/api/community/invite',headers=a,json={'recipient':x['id']}).json()['status']=='pending';inbox=client.get('/api/community/inbox',headers=b).json();assert len(inbox)==1;assert client.post('/api/community/inbox/'+inbox[0]['id'],headers=b,json={'accept':True}).json()['status']=='accepted'
def test_no_live_demo(monkeypatch):
    def fail(*a,**kw): raise AssertionError('Network attempted')
    monkeypatch.setattr(Transport,'call',fail);d=Discovery(False);assert d.events('music','Delhi')[0]['demo'];assert Publisher(False).execute('x',{'text':'hi'},'id')['mode']=='demo'
def test_provider_contract(monkeypatch):
    monkeypatch.setenv('TICKETMASTER_API_KEY','test'); monkeypatch.setenv('GOOGLE_PLACES_KEY','test')
    def handler(req):
        if 'ticketmaster' in req.url.host:
            assert req.url.params['city']=='Delhi';return httpx.Response(200,json={'_embedded':{'events':[{'name':'Concert','url':'https://example.com/event'}]}})
        assert req.method=='POST' and req.headers['X-Goog-FieldMask'];return httpx.Response(200,json={'places':[{'displayName':{'text':'Cafe'},'rating':4.5}]})
    d=Discovery(True,Transport(httpx.Client(transport=httpx.MockTransport(handler))));assert d.events('concert','Delhi')[0]['title']=='Concert';assert d.places('coffee','Delhi')[0]['rating']==4.5
def test_post_contract(monkeypatch):
    monkeypatch.setenv('X_USER_ACCESS_TOKEN','test');seen=[]
    def handler(req):seen.append(req);assert json.loads(req.content)=={'text':'Approved exact text'};return httpx.Response(201,json={'data':{'id':'123'}})
    p=Publisher(True,Transport(httpx.Client(transport=httpx.MockTransport(handler))));assert p.execute('x',{'text':'Approved exact text'},'id')['receipt']=='123';assert len(seen)==1
def test_uncertain_no_retry(tmp_path):
    s=Store(str(tmp_path/'db'));a=s.propose('session','x',{'text':'hi'})
    class Broken:
        live=True
        def execute(self,*args):raise ProviderError('timeout')
    assert s.approve('session',a['id'],a['digest'],a['nonce'],Broken())['status']=='needs_review'
    with pytest.raises(ValueError):s.approve('session',a['id'],a['digest'],a['nonce'],Broken())
def test_origin(client):assert client.post('/api/ask',headers={**h(),'origin':'https://evil.example'},json={'query':'hello'}).status_code==403
