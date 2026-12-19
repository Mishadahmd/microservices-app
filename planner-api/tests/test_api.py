import unittest
from app import app, init


class PlannerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init()
        init()

    def setUp(self):
        self.c = app.test_client()

    def goal(self, end='2027-01-30'):
        return self.c.post('/api/goals',json=dict(name="CKA", starts="2027-01-01",ends=end))

    def test_dates(self):
        self.assertEqual(self.goal('2027-01-31').status_code,400)
        self.assertEqual(self.goal('2026-12-31').status_code,400)
        self.assertEqual(self.goal('not-a-date').status_code,400)
        g=self.goal('2027-01-01')
        self.assertEqual(g.status_code,201)
        self.c.delete('/api/goals/'+str(g.json['id']))

    def test_plan(self):
        response=self.goal()
        self.assertEqual(response.status_code,201)
        gid=response.json['id']
        path='/api/goals/'+str(gid)
        def task(day,title):
            return self.c.post(path+'/tasks',json=dict(title=title,day=day))
        def read():
            return next(g for g in self.c.get('/api/goals').json if g['id']==gid)
        self.assertEqual(task('2027-02-01','outside').status_code,400)
        self.assertEqual(task('2027-01-01',' ').status_code,400)
        t=task('2027-01-01','Pods')
        self.assertEqual(t.status_code,201)
        tid='/api/tasks/'+str(t.json['id'])
        task('2027-01-01','Nodes')
        task('2027-01-30','Exam')
        self.assertEqual(len(read()['tasks']),3)
        self.assertEqual(self.c.patch(tid,json={'done':'false'}).status_code,400)
        self.assertEqual(self.c.patch(tid,json=dict(done=True,title='Probes')).status_code,204)
        self.assertTrue(read()['tasks'][0]['done'])
        self.assertEqual(read()['tasks'][0]['title'],'Probes')
        self.c.patch(tid,json={'done':False})
        self.assertFalse(read()['tasks'][0]['done'])
        self.assertEqual(self.c.delete(tid).status_code,204)
        self.assertEqual(len(read()['tasks']),2)
        last=read()['tasks'][-1]['id']
        self.assertEqual(self.c.delete(path).status_code,204)
        self.assertEqual(self.c.delete('/api/tasks/'+str(last)).status_code,404)

    def test_health(self):
        for url in ['/health','/ready']:
            self.assertEqual(self.c.get(url).status_code,200)
