import os,sqlite3,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'deployment'))
import exchange as x
from skills import parse

class Market(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)

    def state(self,i):
        return x.marketplace(self.db,x.execute(self.db,str(i),str(i)))

    def act(self,i,a,**kw):
        return x.execute(self.db,str(i),str(i),dict(action=a,revision=self.state(i)['revision'],**kw))

    def loop(self,n):
        tags=['SEO','Photography','Podcast editing','Illustration','Music production'][:n]
        for i in range(n):
            s=self.act(i,'search',offer=tags[i],need=tags[i-1],hours=i+2,target=5,floor=1)
        self.assertEqual(len(s['people']),n)
        self.assertEqual(self.state(0)['effort'],[min(i+2,5) for i in range(n)])

    def test_four(self):
        self.loop(4)

    def test_five(self):
        self.loop(5)
        self.act(2,'approve')
        self.act(0,'adjust',incoming=True,amount=3)
        self.assertEqual(self.state(4)['effort'][0],3)
        self.assertFalse(self.state(2)['approved'])
        with self.assertRaises(ValueError):
            self.act(0,'adjust',amount=10)
        for action in ['approve','preview','review','deliver','accept']:
            for i in range(5):
                self.act(i,action,**({'rating':5} if action=='accept' else {}))
        self.assertEqual(self.state(0)['people'][0]['stars'],5)
        self.assertEqual(self.state(0)['people'][0]['completed'],1)
        self.assertNotIn('ratings',self.state(0))

    def test_opt_in(self):
        self.act(1,'search',offer='Pottery',need='Hindi translation')
        self.assertFalse(self.state(2)['market'])
        self.act(1,'search',offer='Pottery',need='Hindi translation',visible=True)
        card=self.state(2)['market'][0]
        self.assertNotIn('id',card)
        self.assertNotIn('floor',card)
        self.act(1,'withdraw')
        self.assertFalse(self.state(2)['market'])

    def test_hours(self):
        self.act(1,'search',offer='SEO',need='Hindi translation',hours=2)
        self.act(2,'search',offer='Hindi translator',need='seo',floor=3,target=4)
        self.assertEqual(self.state(2)['status'],'searching')
        self.act(1,'search',offer='SEO',need='Hindi translation',hours=3)
        self.assertEqual(self.state(2)['status'],'proposed')

    def test_drafts(self):
        self.assertEqual(parse('I offer copywriting and need a podcast edit.')['need'],'Podcast editing')
        self.assertEqual(parse('Main photography kar sakta hu mujhe SEO chahiye')['offer'],'Photography')
        self.assertEqual(parse('I offer a landing page and need a 60-second launch video.')['need'],'Launch video')
        self.assertEqual(parse('संगीत → फोटोग्राफी')['offer'],'संगीत')

    def test_sweep(self):
        x.setup(self.db)
        for uid,a,b in [('a','SEO','Python'),('b','Python','SEO')]:
            x.save_person(self.db,x.listing(uid,uid,dict(offer=a,need=b)))
        x.sweep(self.db)
        self.assertEqual(self.state('b')['status'],'proposed')

if __name__=='__main__':unittest.main()
