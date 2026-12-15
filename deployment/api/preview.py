"""Run a trade with fictional participants in a disposable database."""
import os
import sqlite3
from contextlib import closing
import exchange
from sandbox import Sandbox
from skills import parse, draft_link

class handler(Sandbox):
    def result(self, state, data):
        if 'simulate' in data:
            from manager import simulate
            if not isinstance(data['simulate'],dict):raise ValueError('Expected a project.')
            return simulate(data['simulate'])
        if 'projectBrief' in data:
            from manager import draft
            return draft(data['projectBrief'])
        if 'text' in data:
            text=data['text']
            if not isinstance(text,str) or len(text)>350:
                raise ValueError('Describe the trade in under 350 characters.')
            result=parse(text)
            if not result:
                raise ValueError('Try “I offer photography and need SEO” or “Photography → SEO”.')
            return result
        members=data.get('members')
        if not isinstance(members,list) or not 2<=len(members)<=5:
            raise ValueError('Choose two to five members.')
        os.environ['LOOPACT_DELEGATES']='1'
        with closing(sqlite3.connect(':memory:')) as db:
            for i,person in enumerate(members):
                if not isinstance(person,dict):
                    raise ValueError('Enter each skill.')
                values={k:person.get(k) for k in ('offer','need','hours','target','floor')}
                exchange.execute(db,str(i),['You','Mira','Sam','Zoe','Kai'][i],dict(action='search',**values))
            s=exchange.execute(db,'0','You')
            if s['status']!='proposed':
                return {'status':'searching'}
            s['draft']=draft_link({k:members[0][k] for k in ('offer','need','hours','target','floor')})
            return s
