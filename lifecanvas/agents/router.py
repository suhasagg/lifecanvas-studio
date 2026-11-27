import re
ROUTES=('experiences','dining','community','blog','social','general')
def route(query):
    q=query.lower()
    if re.search(r'\b(blog|article|newsletter|write a guide)\b',q): return 'blog'
    if re.search(r'\b(post|caption|tweet|publish|reel|social media)\b',q): return 'social'
    if re.search(r'\b(friends?|meet people|community|similar interests|companions?)\b',q): return 'community'
    if re.search(r'\b(concert|music|sports?|cricket|football|match|movies?|film|event|book|tickets?|plan|weekend|trip|playlist|weather|outing|date night|show|gig|festival)\b',q): return 'experiences'
    if re.search(r'\b(cafes?|restaurants?|food|dinner|lunch|brunch|pizza|sushi|coffee|eat|dining)\b',q): return 'dining'
    return 'general'
