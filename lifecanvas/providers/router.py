"""Configurable text-only provider fallback. No tools, secrets, or private activity in prompts."""
import os
from lifecanvas.tools.http import Transport
from lifecanvas.security import redact,scan

SPECS={'openai':('https://api.openai.com/v1/chat/completions','OPENAI_API_KEY','gpt-4o-mini'), 'groq':('https://api.groq.com/openai/v1/chat/completions','GROQ_API_KEY','llama-3.3-70b-versatile'),'openrouter':('https://openrouter.ai/api/v1/chat/completions','OPENROUTER_API_KEY','openai/gpt-4o-mini')}
class ModelRouter:
    def __init__(self,transport=None):self.transport=transport or Transport()
    def complete(self,prompt,strategy='offline'):
        if strategy=='offline' or scan(prompt):return None,{'provider':'offline','attempts':[]}
        order=['openai','groq','openrouter'] if strategy!='speed' else ['groq','openai','openrouter']; attempted=[]
        for name in order:
            url,key,model=SPECS[name]
            if not os.getenv(key):continue
            attempted.append(name)
            try:
                d,_=self.transport.call('POST',url,headers={'Authorization':'Bearer '+os.environ[key]},json={'model':(os.getenv(name.upper()+'_CHAT_MODEL') or model),'messages':[{'role':'system','content':'Draft creative text only. Never claim actions occurred or invent specific facts.'},{'role':'user','content':redact(prompt)}],'max_tokens':400,'temperature':0.3})
                out=redact(d['choices'][0]['message']['content']);return out,{'provider':name,'attempts':attempted,'usage':d.get('usage',{})}
            except Exception:continue
        return None,{'provider':'offline','attempts':attempted}
