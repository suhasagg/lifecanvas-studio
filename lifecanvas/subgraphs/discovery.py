from lifecanvas.security import clean
from lifecanvas.tools.http import ProviderError
from lifecanvas.tools.community import Community
from time import perf_counter
import re

# Each specialist owns a fixed allowlist, not a model-selected arbitrary URL.
TOOL_ALLOWLIST={'experiences':('events','movies','music','weather','handoffs'),'dining':('places',),'culture':('books','trending','museums'),'fitness':('fitness',),'travel':('flights','weather','handoffs'),'research':('web','wiki'),'community':()}
def execute(runtime,task,goal,city,country,thread):
    name=task['agent'];d=runtime.discovery; cards=[]; warnings=[]; trace=[]; t=perf_counter()
    def call(tool,*args):
        if tool not in TOOL_ALLOWLIST[name]:raise PermissionError('Tool is not assigned to specialist')
        trace.append(tool)
        try:cards.extend(clean(getattr(d,tool)(*args)))
        except (ProviderError,ValueError,KeyError,TypeError,AttributeError):warnings.append(tool+' unavailable; no inferred result')
    if name=='experiences':
        call('events',goal,city,country)
        if re.search(r'movie|cinema|film',goal,re.I):call('movies',goal)
        if re.search(r'music|concert|playlist|gig',goal,re.I):call('music',goal)
        call('handoffs',city)
    elif name=='dining':call('places',goal,city)
    elif name=='culture':
        if re.search(r'book|read|novel',goal,re.I):call('books',goal)
        if re.search(r'movie|film|watch|cinema|trending',goal,re.I):call('trending',goal)
        if re.search(r'art|museum|gallery|culture',goal,re.I):call('museums',goal)
    elif name=='fitness':call('fitness',goal)
    elif name=='travel':
        match=re.search(r'\b([A-Z]{3})\s*(?:to|→|-)\s*([A-Z]{3}).*?(\d{4}-\d{2}-\d{2})',goal)
        if match:call('flights',*match.groups())
        else:warnings.append('For flight search specify IATA origin, destination and YYYY-MM-DD.')
        call('weather',city);call('handoffs',city)
    elif name=='research':call('wiki',goal);call('web',goal+' '+city)
    elif name=='community':
        trace.append('consent_filtered_match'); terms=[x for x in ('music','coffee','art','cricket','sports','food','film','travel') if x in goal.lower()] or ['music','coffee','food']
        cards.extend({'provider':'Opt-in community','title':x['name'],'note':x['bio'],'demo':x['demo'],'common':x['common']} for x in Community(runtime.store,runtime.settings.live).match(thread,city,terms))
    return {'agent':name,'cards':cards,'warnings':warnings,'tools':trace,'latency_ms':round((perf_counter()-t)*1000,2)}
