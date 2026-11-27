"""Read-only integrations. All external facts are labeled with provider and URL."""
from urllib.parse import quote, urlencode
from lifecanvas.config import secret
from lifecanvas.tools.http import Transport

HANDOFFS = {
    "BookMyShow": "https://in.bookmyshow.com/", "District": "https://www.district.in/",
    "Uber": "https://m.uber.com/", "Swiggy": "https://www.swiggy.com/",
    "Zomato": "https://www.zomato.com/", "Google Maps": "https://www.google.com/maps",
    "MakeMyTrip": "https://www.makemytrip.com/", "Airbnb": "https://www.airbnb.com/",
    "WhatsApp": "https://www.whatsapp.com/", "Instagram": "https://www.instagram.com/",
    "Meetup":"https://www.meetup.com/", "AllTrails":"https://www.alltrails.com/", "Strava":"https://www.strava.com/", "Goodreads":"https://www.goodreads.com/", "Letterboxd":"https://letterboxd.com/", "Tripadvisor":"https://www.tripadvisor.com/", "Google Flights":"https://www.google.com/travel/flights", "Klook":"https://www.klook.com/", "GetYourGuide":"https://www.getyourguide.com/", "OpenTable":"https://www.opentable.com/", "Eventbrite":"https://www.eventbrite.com/", "Discord":"https://discord.com/", "Pinterest":"https://www.pinterest.com/", "Reddit":"https://www.reddit.com/", "Notion":"https://www.notion.so/", "Google Tasks":"https://tasks.google.com/",
}

def item(provider, title, url="", **details):
    return {"provider":provider,"title":str(title),"url":str(url), **details}

class Discovery:
    def __init__(self, live=False, transport=None):
        self.live, self.http = live, transport or Transport()
    def get(self, url, **kw): return self.http.call("GET", url, **kw)[0]
    def post(self, url, **kw): return self.http.call("POST", url, **kw)[0]
    def events(self, query, city, country="IN"):
        if not self.live:
            return [item("Demo fixture", "Sample acoustic evening", city=city, note="Illustrative, not a scheduled event", demo=True), item("Demo fixture", "Sample independent film screening", city=city, demo=True, note="Illustrative only")]
        d=self.get("https://app.ticketmaster.com/discovery/v2/events.json",params={"apikey":secret("TICKETMASTER_API_KEY"),"keyword":query,"city":city,"countryCode":country,"size":8})
        return [item("Ticketmaster", e.get("name","Untitled"),e.get("url",""),date=e.get("dates",{}).get("start",{}).get("localDate"),status=e.get("dates",{}).get("status",{}).get("code"), city=city) for e in d.get("_embedded",{}).get("events",[])]
    def movies(self, query):
        if not self.live: return [item("Demo fixture", "Sample independent film", demo=True, note="No live screening or availability")]
        d=self.get("https://api.themoviedb.org/3/search/movie",headers={"Authorization":"Bearer "+secret("TMDB_READ_TOKEN")},params={"query":query,"include_adult":"false"})
        return [item("TMDB", e["title"],f"https://www.themoviedb.org/movie/{e['id']}",release_date=e.get("release_date"),overview=e.get("overview","")) for e in d.get("results",[])[:5]]
    def music(self, query):
        if not self.live: return [item("Demo fixture","Sample acoustic playlist",demo=True)]
        d=self.get("https://api.spotify.com/v1/search",headers={"Authorization":"Bearer "+secret("SPOTIFY_ACCESS_TOKEN")},params={"q":query,"type":"track","limit":5})
        return [item("Spotify", e["name"],e.get("external_urls",{}).get("spotify",""),artists=[a["name"] for a in e["artists"]]) for e in d.get("tracks",{}).get("items",[])]
    def places(self, query, city):
        if not self.live: return [item("Demo fixture","Sample neighbourhood cafe",city=city,demo=True,note="Not a real business")]
        d=self.post("https://places.googleapis.com/v1/places:searchText",headers={"X-Goog-Api-Key":secret("GOOGLE_PLACES_KEY"),"X-Goog-FieldMask":"places.displayName,places.formattedAddress,places.googleMapsUri,places.rating"},json={"textQuery":f"{query} in {city}","maxResultCount":5})
        return [item("Google Places",e.get("displayName",{}).get("text","Unknown"),e.get("googleMapsUri",""),address=e.get("formattedAddress"),rating=e.get("rating")) for e in d.get("places",[])]
    def videos(self, query):
        if not self.live: return [item("Demo fixture","Sample neighbourhood guide video",demo=True)]
        d=self.get("https://www.googleapis.com/youtube/v3/search",params={"key":secret("YOUTUBE_API_KEY"),"q":query,"type":"video","part":"snippet","maxResults":5})
        return [item("YouTube",e["snippet"]["title"],"https://www.youtube.com/watch?v="+e["id"]["videoId"],channel=e["snippet"].get("channelTitle")) for e in d.get("items",[])]
    def weather(self, city):
        if not self.live: return [item("Demo fixture", "Weather not checked", demo=True,city=city)]
        g=self.get("https://geocoding-api.open-meteo.com/v1/search",params={"name":city,"count":3,"language":"en"}).get("results",[])
        if not g: return []
        if len(g)>1: return [item("Open-Meteo", "Multiple matching cities; verify location", choices=[f"{x['name']}, {x.get('admin1','')}, {x.get('country','')}" for x in g])]
        x=g[0]; d=self.get("https://api.open-meteo.com/v1/forecast",params={"latitude":x["latitude"],"longitude":x["longitude"],"daily":"temperature_2m_max,precipitation_probability_max","timezone":"auto","forecast_days":5})
        return [item("Open-Meteo",f"Forecast for {x['name']}","https://open-meteo.com/",daily=d.get("daily",{}),timezone=d.get("timezone"))]
    def web(self, query, deep=False):
        if not self.live: return [item("Demo fixture", "Research unavailable in demo mode", demo=True, note="No verified web evidence")]
        d=self.post("https://api.tavily.com/search",headers={"Authorization":"Bearer "+secret("TAVILY_API_KEY")},json={"query":query,"max_results":6 if deep else 3,"search_depth":"advanced" if deep else "basic","include_answer":False})
        return [item("Tavily",e.get("title",""),e.get("url",""),snippet=e.get("content","")[:1400]) for e in d.get("results",[])]
    def handoffs(self, city):
        result=[item("App handoff", name,url,note="Open app to verify availability and complete any transaction yourself") for name,url in HANDOFFS.items()]
        result.append(item("App handoff","Maps search", "https://www.google.com/maps/search/?"+urlencode({"api":1,"query":city+" entertainment"})))
        return result
