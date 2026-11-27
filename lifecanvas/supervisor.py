"""Optional native LangGraph supervisor with independently compiled specialist subgraphs.
Uses the same restricted read-only executors as the offline durable runtime.
"""
from typing import TypedDict,Annotated
import operator
from lifecanvas.runtime import plan
from lifecanvas.security import scan
from lifecanvas.subgraphs.discovery import execute
from lifecanvas.subgraphs.creative import draft
class State(TypedDict,total=False):
    goal:str;city:str;country:str;thread:str;task:dict;tasks:list;results:Annotated[list,operator.add];blocked:bool;critique:dict

def build_supervisor(runtime,checkpointer=None):
    from langgraph.graph import StateGraph,START,END
    from langgraph.types import Send
    from lifecanvas.runtime import SCOPES
    def subgraph(name):
        g=StateGraph(State)
        def collect(s):
            x=draft(s['goal'],s['city']) if name=='creative' else execute(runtime,s['task'],s['goal'],s['city'],s['country'],s['thread'])
            return {'results':[x]}
        g.add_node('collect',collect);g.add_edge(START,'collect');g.add_edge('collect',END);return g.compile()
    g=StateGraph(State);g.add_node('recall',lambda s:{});g.add_node('sentinel',lambda s:{'blocked':scan(s['goal'])});g.add_node('planner',lambda s:{'tasks':plan(s['goal'])});g.add_node('critic',lambda s:{'critique':{'coverage':len(s.get('tasks',[]))==len(s.get('results',[]))}});g.add_node('composer',lambda s:{});g.add_edge(START,'recall');g.add_edge('recall','sentinel');g.add_conditional_edges('sentinel',lambda s:END if s['blocked'] else 'planner');g.add_conditional_edges('planner',lambda s:[Send(t['agent'],{**s,'task':t,'results':[]}) for t in s['tasks']] or 'critic',list(SCOPES)+['critic'])
    for name in SCOPES:g.add_node(name,subgraph(name));g.add_edge(name,'critic')
    g.add_edge('critic','composer');g.add_edge('composer',END);return g.compile(checkpointer=checkpointer)
