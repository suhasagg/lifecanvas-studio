"""More lifestyle connectors. No credential or personal activity is passed to a model."""
from lifecanvas.tools.discovery import Discovery,item
from lifecanvas.config import secret
from urllib.parse import quote

class LifestyleDiscovery(Discovery):
    def books(self,q):
        if not self.live:return [item('Demo fixture','The Art of Slow Travel',note='Illustrative reading list',demo=True),item('Demo fixture','City stories: a weekend reader',demo=True)]
        d=self.get('https://openlibrary.org/search.json',params={'q':q,'limit':6,'fields':'key,title,author_name,first_publish_year'},headers={'User-Agent':'LifeCanvasStudio/0.2 (local personal assistant)'})
        return [item('Open Library',x['title'],'https://openlibrary.org'+x['key'],note=', '.join(x.get('author_name',[])),year=x.get('first_publish_year')) for x in d.get('docs',[]) if x.get('key','').startswith('/works/')]
    def trending(self,q):
        if not self.live:return [item('Demo fixture','An indie cinema weekend',demo=True,note='Illustrative movie discovery'),item('Demo fixture','A new documentary night',demo=True)]
        d=self.get('https://api.themoviedb.org/3/trending/movie/week',headers={'Authorization':'Bearer '+secret('TMDB_READ_TOKEN')})
        return [item('TMDB',x['title'],f'https://www.themoviedb.org/movie/{x["id"]}',overview=x.get('overview','')) for x in d.get('results',[])[:6]]
    def fitness(self,q):
        if not self.live:return [item('Demo fixture','Sunday morning 5K',demo=True,note='Illustrative personal activity · 5 km'),item('Demo fixture','Evening cycling',demo=True,note='Illustrative personal activity · 12 km')]
        d=self.get('https://www.strava.com/api/v3/athlete/activities',headers={'Authorization':'Bearer '+secret('STRAVA_ACCESS_TOKEN')},params={'per_page':6,'page':1},allow_list=True)
        return [item('Strava','Your '+str(x.get('sport_type','activity')),'https://www.strava.com/activities/'+str(x['id']),note=f'{x.get("distance",0)/1000:.1f} km · {x.get("moving_time",0)//60} min') for x in d]
    def museums(self,q):
        if not self.live:return [item('Demo fixture','A gallery afternoon',demo=True,note='Illustrative artwork discovery'),item('Demo fixture','Design and photography collection',demo=True)]
        d=self.get('https://api.artic.edu/api/v1/artworks/search',params={'q':q,'limit':6,'fields':'id,title,artist_display'})
        return [item('Art Institute of Chicago',x['title'],'https://www.artic.edu/artworks/'+str(x['id']),note=x.get('artist_display','')) for x in d.get('data',[])]
    def wiki(self,q):
        if not self.live:return [item('Demo fixture','Background reading',demo=True,note='Illustrative research source')]
        d=self.get('https://en.wikipedia.org/w/rest.php/v1/search/page',params={'q':q,'limit':5},headers={'User-Agent':'LifeCanvasStudio/0.2 (local research assistant)'})
        return [item('Wikipedia',x['title'],'https://en.wikipedia.org/wiki/'+quote(x['key']),note=x.get('description','')) for x in d.get('pages',[])]
    def flights(self,origin,destination,date):
        import re
        from datetime import date as Date
        if not re.fullmatch('[A-Z]{3}',origin) or not re.fullmatch('[A-Z]{3}',destination):raise ValueError('Use three-letter IATA codes')
        Date.fromisoformat(date)
        if not self.live:return [item('Demo fixture',f'{origin} → {destination}',demo=True,note='Illustrative itinerary, no fare or seat availability')]
        base='https://test.api.amadeus.com'
        token=self.post(base+'/v1/security/oauth2/token',data={'grant_type':'client_credentials','client_id':secret('AMADEUS_CLIENT_ID'),'client_secret':secret('AMADEUS_CLIENT_SECRET')})['access_token']
        d=self.get(base+'/v2/shopping/flight-offers',headers={'Authorization':'Bearer '+token},params={'originLocationCode':origin,'destinationLocationCode':destination,'departureDate':date,'adults':1,'max':5})
        return [item('Amadeus test',f'{origin} → {destination}',note=f"Test offer {x.get('price',{}).get('total','')} {x.get('price',{}).get('currency','')}",demo=True) for x in d.get('data',[])]
