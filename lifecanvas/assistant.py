from lifecanvas.agents.router import route
from lifecanvas.agents.research import research_brief
from lifecanvas.tools.discovery import Discovery
from lifecanvas.tools.http import ProviderError
from lifecanvas.store import Store

class Assistant:
    def __init__(self,settings,discovery=None,store=None):
        self.settings=settings; self.discovery=discovery or Discovery(settings.live); self.store=store or Store(settings.db)
    def ask(self,thread,query,city='Delhi',country='IN'):
        history=self.store.history(thread); r=route(query); q=query.lower(); cards=[]; trace=[]; errors=[]
        def fetch(name,fn,*args):
            trace.append(name)
            try: cards.extend(fn(*args))
            except (ValueError,ProviderError,KeyError,TypeError): errors.append(name+' unavailable; verify in provider app')
        if r=='experiences':
            fetch('event_discovery',self.discovery.events,query,city,country)
            if any(x in q for x in ('movie','film','cinema')): fetch('movie_search',self.discovery.movies,query)
            if any(x in q for x in ('music','concert','playlist','gig')): fetch('music_search',self.discovery.music,query)
            if any(x in q for x in ('cafe','restaurant','food','dinner','weekend','plan','outing')): fetch('places_search',self.discovery.places,'restaurants and cafes',city)
            if any(x in q for x in ('weekend','outdoor','weather','plan')): fetch('weather',self.discovery.weather,city)
            fetch('video_search',self.discovery.videos,query+' '+city)
            fetch('app_handoffs',self.discovery.handoffs,city)
            answer=f'Experience plan for {city}: review the discovered events, choose a verified venue and time, then open the ticketing app to check seats and price. Add a nearby meal and travel time after confirming the event. No ticket has been purchased.'
        elif r=='dining':
            fetch('places_search',self.discovery.places,query,city)
            fetch('food_research',self.discovery.web,query+' '+city)
            answer=f'Dining discovery in {city}. Compare recent provider information, menus and ratings. Verify opening hours, reservations and dietary needs with the venue. No table booked.'
        elif r=='community':
            from lifecanvas.tools.community import Community
            terms=[t for t in ('music','coffee','art','cricket','sports','food','film','travel') if t in q] or ['music','coffee','food']
            matches=Community(self.store,self.settings.live).match(thread,city,terms)
            cards.extend({'provider':'Community demo' if m['demo'] else 'Opt-in community','title':m['name'],'note':m['bio'],'common':m['common'],'score':m['score'],'demo':m['demo']} for m in matches)
            trace.append('consent_filtered_interest_match')
            answer='These matches are based on shared interests and city, not precise location. Open Circles to send an invitation. No private contact data is shared.'
        elif r in ('blog','social'):
            trace.append('deep_research_subagent' if r=='blog' else 'web_search')
            try: cards.extend(research_brief(self.discovery,query,city)['sources'] if r=='blog' else self.discovery.web(query))
            except (ValueError,ProviderError,KeyError,TypeError): errors.append('Research unavailable; draft requires fact checking')
            topic=query.replace('\n',' ')[:180]
            answer=(f'Draft guide: {topic}\n\nExplore experiences in {city}. Check the organizer’s official schedule, venue, accessibility, ticket terms and transport before committing. Share confirmed details with friends and keep a flexible backup plan.\n\nSources: see research cards; verify all facts before publishing.' if r=='blog' else f'Explore {city} with me! Looking for a great experience: {topic[:105]}. Check official details before booking. #WeekendPlans')
        else:
            last=next((x['body'] for x in reversed(history) if x['role']=='user'),None)
            answer=('Your previous request was: '+last if last and any(x in q for x in ('last','previous','recent','remember')) else 'I can find events, plan outings, research blogs and draft social updates. Tell me a city and what you would like to experience.')
        if not self.settings.live and r!='general': answer+='\nDemo mode: sample evidence only, not real availability.'
        self.store.add(thread,'user',query); self.store.add(thread,'assistant',answer)
        return {'route':r,'answer':answer,'cards':cards,'trace':trace,'warnings':errors,'mode':'live' if self.settings.live else 'demo'}
