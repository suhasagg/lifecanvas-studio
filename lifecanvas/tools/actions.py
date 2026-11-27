"""Explicitly approved writes only. Never expose these functions as model tools."""
import os, re
from datetime import datetime, timezone
from urllib.parse import quote, urlsplit
from lifecanvas.config import secret
from lifecanvas.tools.http import Transport, ProviderError

TARGETS=('x','bluesky','linkedin','mastodon','facebook','instagram','wordpress','calendar','spotify','telegram','gmail','tasks','slack','notion')

def https_base(key):
    value=secret(key).rstrip('/')
    u=urlsplit(value)
    if u.scheme!='https' or not u.hostname or u.username or u.password or u.query or u.fragment:
        raise ValueError(f'{key} must be a trusted HTTPS base URL')
    return value

def validate(target,p):
    if target not in TARGETS: raise ValueError('Unsupported action')
    if not isinstance(p,dict): raise ValueError('Payload must be an object')
    if target in ('gmail','tasks','slack','notion'):
        def field(k,limit):
            v=p.get(k,'')
            if not isinstance(v,str) or not v.strip() or len(v)>limit:raise ValueError('Invalid '+k)
            return v.strip()
        if target=='gmail':
            to=field('to',254)
            if not re.fullmatch(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}',to):raise ValueError('Single explicit email required')
            return {'to':to,'subject':field('subject',200),'text':field('text',10000)}
        if target=='tasks':return {'title':field('title',200),'notes':field('notes',5000)}
        if target=='slack':
            channel=field('channel',40)
            if not re.fullmatch('[CGD][A-Z0-9]{5,39}',channel):raise ValueError('Explicit Slack channel ID required')
            return {'channel':channel,'text':field('text',4000)}
        page=field('page_id',36)
        if not re.fullmatch(r'[a-fA-F0-9-]{32,36}',page):raise ValueError('Explicit Notion page ID required')
        return {'page_id':page,'text':field('text',1800)}
    if target=='calendar':
        if not all(isinstance(p.get(k),str) and p[k].strip() for k in ('title','start','end')): raise ValueError('Title, start and end required')
        start,end=(datetime.fromisoformat(p[k].replace('Z','+00:00')) for k in ('start','end'))
        if start.tzinfo is None or end.tzinfo is None or end<=start: raise ValueError('Use timezone-aware start/end; end must follow start')
        return {k:p[k] for k in ('title','start','end')}
    if target=='spotify':
        if not isinstance(p.get('name'),str) or not p['name'].strip(): raise ValueError('Playlist name required')
        return {'name':p['name'][:100]}
    text=p.get('text','')
    if not isinstance(text,str) or not text.strip() or len(text)>20000: raise ValueError('Nonempty text required; maximum 20000 characters')
    if target in ('x','bluesky') and len(text)>(280 if target=='x' else 300): raise ValueError('Text exceeds local character budget; provider may apply additional limits')
    if target=='mastodon' and len(text)>500: raise ValueError('Local 500-character budget exceeded')
    clean={'text':text}
    if target=='wordpress':
        if not isinstance(p.get('title'),str) or not p['title'].strip(): raise ValueError('Blog title required')
        clean['title']=p['title'][:200]
        clean['status']=p.get('status','draft')
        if clean['status'] not in ('draft','publish'): raise ValueError('Choose draft or publish')
    if target=='instagram':
        u=urlsplit(p.get('image_url',''))
        if u.scheme!='https' or not u.hostname or u.username or u.password: raise ValueError('Public HTTPS image URL required')
        clean['image_url']=p['image_url']
    return clean

class Publisher:
    def __init__(self,live=False,transport=None): self.live=live; self.http=transport or Transport()
    def execute(self,target,p,action_id):
        p=validate(target,p)
        if not self.live: return {'mode':'demo','provider':target,'receipt':'demo-'+action_id,'note':'No external request sent'}
        def post(url,token=None,**kw):
            if token: kw.setdefault('headers',{})['Authorization']='Bearer '+token
            return self.http.call('POST',url,**kw)[0]
        if target=='gmail':
            import base64
            from email.message import EmailMessage
            m=EmailMessage();m['To']=p['to'];m['Subject']=p['subject'];m.set_content(p['text'])
            d=post('https://gmail.googleapis.com/gmail/v1/users/me/messages/send',secret('GMAIL_ACCESS_TOKEN'),json={'raw':base64.urlsafe_b64encode(m.as_bytes()).decode()});receipt=d.get('id')
        elif target=='tasks':
            d=post('https://tasks.googleapis.com/tasks/v1/lists/@default/tasks',secret('GOOGLE_TASKS_ACCESS_TOKEN'),json={'title':p['title'],'notes':p['notes']});receipt=d.get('id')
        elif target=='slack':
            d=post('https://slack.com/api/chat.postMessage',secret('SLACK_BOT_TOKEN'),json={'channel':p['channel'],'text':p['text'],'mrkdwn':False});receipt=d.get('ts') if d.get('ok') else None
        elif target=='notion':
            d,h=self.http.call('PATCH','https://api.notion.com/v1/blocks/'+p['page_id']+'/children',headers={'Authorization':'Bearer '+secret('NOTION_TOKEN'),'Notion-Version':'2022-06-28'},json={'children':[{'object':'block','type':'paragraph','paragraph':{'rich_text':[{'type':'text','text':{'content':p['text']}}]}}]});receipt=d.get('results',[{}])[0].get('id') if d.get('results') else None
        elif target=='x':
            d=post('https://api.x.com/2/tweets',secret('X_USER_ACCESS_TOKEN'),json={'text':p['text']}); receipt=d.get('data',{}).get('id')
        elif target=='bluesky':
            b='https://bsky.social/xrpc/'
            s=post(b+'com.atproto.server.createSession',json={'identifier':secret('BLUESKY_HANDLE'),'password':secret('BLUESKY_APP_PASSWORD')})
            d=post(b+'com.atproto.repo.createRecord',s['accessJwt'],json={'repo':s['did'],'collection':'app.bsky.feed.post','record':{'$type':'app.bsky.feed.post','text':p['text'],'createdAt':datetime.now(timezone.utc).isoformat().replace('+00:00','Z')}}); receipt=d.get('uri')
        elif target=='linkedin':
            d,h=self.http.call('POST','https://api.linkedin.com/rest/posts',headers={'Authorization':'Bearer '+secret('LINKEDIN_ACCESS_TOKEN'),'LinkedIn-Version':secret('LINKEDIN_VERSION'),'X-Restli-Protocol-Version':'2.0.0'},json={'author':secret('LINKEDIN_AUTHOR_URN'),'commentary':p['text'],'visibility':'PUBLIC','distribution':{'feedDistribution':'MAIN_FEED','targetEntities':[],'thirdPartyDistributionChannels':[]},'lifecycleState':'PUBLISHED','isReshareDisabledByAuthor':False}); receipt=h.get('x-restli-id') or d.get('id')
        elif target=='mastodon':
            d=post(https_base('MASTODON_BASE_URL')+'/api/v1/statuses',secret('MASTODON_ACCESS_TOKEN'),headers={'Idempotency-Key':action_id},json={'status':p['text'],'visibility':'public'}); receipt=d.get('url') or d.get('id')
        elif target=='facebook':
            d=post('https://graph.facebook.com/'+quote(secret('META_GRAPH_VERSION'),safe='')+'/'+quote(secret('FACEBOOK_PAGE_ID'),safe='')+'/feed',secret('FACEBOOK_PAGE_TOKEN'),data={'message':p['text']}); receipt=d.get('id')
        elif target=='instagram':
            base='https://graph.facebook.com/'+quote(secret('META_GRAPH_VERSION'),safe='')+'/'+quote(secret('INSTAGRAM_USER_ID'),safe='')
            d=post(base+'/media',secret('INSTAGRAM_ACCESS_TOKEN'),data={'image_url':p['image_url'],'caption':p['text']})
            if not d.get('id'): raise ProviderError('Missing media container ID')
            d=post(base+'/media_publish',secret('INSTAGRAM_ACCESS_TOKEN'),data={'creation_id':d['id']}); receipt=d.get('id')
        elif target=='wordpress':
            d=post(https_base('WORDPRESS_BASE_URL')+'/wp-json/wp/v2/posts',auth=(secret('WORDPRESS_USER'),secret('WORDPRESS_APP_PASSWORD')),json={'title':p['title'],'content':p['text'],'status':p['status']}); receipt=d.get('id')
        elif target=='calendar':
            d=post('https://www.googleapis.com/calendar/v3/calendars/primary/events',secret('GOOGLE_CALENDAR_ACCESS_TOKEN'),json={'summary':p['title'],'start':{'dateTime':p['start']},'end':{'dateTime':p['end']}}); receipt=d.get('htmlLink') or d.get('id')
        elif target=='spotify':
            # Current API access can vary by app tier. Create an empty private playlist only.
            d=post('https://api.spotify.com/v1/me/playlists',secret('SPOTIFY_WRITE_TOKEN'),json={'name':p['name'],'public':False}); receipt=d.get('external_urls',{}).get('spotify') or d.get('id')
        else:
            d=post('https://api.telegram.org/bot'+secret('TELEGRAM_BOT_TOKEN')+'/sendMessage',json={'chat_id':secret('TELEGRAM_CHAT_ID'),'text':p['text']}); receipt=d.get('result',{}).get('message_id')
        if not receipt: raise ProviderError('Provider returned no usable receipt; reconcile manually')
        return {'mode':'live','provider':target,'receipt':str(receipt),'note':('WordPress '+p['status']+' acknowledged') if target=='wordpress' else 'Provider acknowledged action'}
