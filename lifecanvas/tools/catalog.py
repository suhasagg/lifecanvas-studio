"""Connector inventory; credentials configured is not a verified connection."""
import os
from lifecanvas.tools.discovery import HANDOFFS
READS={
 'Ticketmaster':('event discovery',('TICKETMASTER_API_KEY',)), 'Google Places':('local dining and experiences',('GOOGLE_PLACES_KEY',)), 'TMDB':('movie search and trends',('TMDB_READ_TOKEN',)), 'Spotify':('music discovery',('SPOTIFY_ACCESS_TOKEN',)), 'YouTube':('video discovery',('YOUTUBE_API_KEY',)), 'Tavily':('research and trends',('TAVILY_API_KEY',)), 'Open-Meteo':('weather',()), 'Open Library':('book search',()), 'Strava':('own activity summaries',('STRAVA_ACCESS_TOKEN',)), 'Art Institute':('art collections',()), 'Wikipedia':('background research',()), 'Amadeus':('test flight offers',('AMADEUS_CLIENT_ID','AMADEUS_CLIENT_SECRET'))}
WRITES={
 'X':('post',('X_USER_ACCESS_TOKEN',)), 'Bluesky':('post',('BLUESKY_HANDLE','BLUESKY_APP_PASSWORD')), 'LinkedIn':('post',('LINKEDIN_ACCESS_TOKEN','LINKEDIN_AUTHOR_URN','LINKEDIN_VERSION')), 'Mastodon':('post',('MASTODON_BASE_URL','MASTODON_ACCESS_TOKEN')), 'Facebook Page':('post',('FACEBOOK_PAGE_ID','FACEBOOK_PAGE_TOKEN','META_GRAPH_VERSION')), 'Instagram':('image publish',('INSTAGRAM_USER_ID','INSTAGRAM_ACCESS_TOKEN','META_GRAPH_VERSION')), 'WordPress':('draft or publish',('WORDPRESS_BASE_URL','WORDPRESS_USER','WORDPRESS_APP_PASSWORD')), 'Telegram':('message',('TELEGRAM_BOT_TOKEN','TELEGRAM_CHAT_ID')), 'Google Calendar':('create event',('GOOGLE_CALENDAR_ACCESS_TOKEN',)), 'Spotify playlist':('private playlist',('SPOTIFY_WRITE_TOKEN',)), 'Gmail':('send email',('GMAIL_ACCESS_TOKEN',)), 'Google Tasks':('create task',('GOOGLE_TASKS_ACCESS_TOKEN',)), 'Slack':('send message',('SLACK_BOT_TOKEN',)), 'Notion':('append block',('NOTION_TOKEN',))}
def inventory(live):
    out=[]
    for kind,providers in [('read',READS),('approval',WRITES)]:
        for name,(cap,keys) in providers.items():
            status='demo' if not live else ('public endpoint' if not keys else 'credentials present · unverified' if all(os.getenv(k) for k in keys) else 'configuration required')
            out.append({'name':name,'kind':kind,'capability':cap,'status':status,'required':list(keys)})
    return out+[{'name':name,'kind':'handoff','capability':'open provider site','status':'external app','url':url,'required':[]} for name,url in HANDOFFS.items()]
