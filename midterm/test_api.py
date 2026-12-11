"""Deterministic WSGI contract tests; run with STUDENT_MATRIC set."""
import io
import json
import os
import unittest
from urllib.parse import urlencode
from wsgiref.util import setup_testing_defaults
from app import InventoryAPI
from variant import proof, variant

MATRIC = os.environ['STUDENT_MATRIC']
V = variant(MATRIC)

class Contract(unittest.TestCase):
    def setUp(self):
        self.now = 1000.0
        self.api = InventoryAPI(MATRIC, lambda: self.now)

    def call(self, method, path, status, body=None, token=None, key=None, raw=None, step=0.11):
        self.now += step
        env = {}
        setup_testing_defaults(env)
        url, _, query = path.partition('?')
        env.update(REQUEST_METHOD=method, PATH_INFO='/api/v1'+url, QUERY_STRING=query)
        data = raw if raw is not None else json.dumps(body).encode() if body is not None else b''
        env.update(CONTENT_TYPE='application/json' if body is not None or raw is not None else '', CONTENT_LENGTH=str(len(data)), **{'wsgi.input':io.BytesIO(data)})
        if token is not None: env['HTTP_AUTHORIZATION']='Bearer '+token
        if key is not None: env['HTTP_IDEMPOTENCY_KEY']=key
        result = {}
        def start(s, headers): result.update(status=int(s.split()[0]), headers=dict(headers))
        payload = b''.join(self.api(env,start))
        self.assertEqual(result['status'],status,(method,path,payload))
        self.assertEqual(result['headers']['X-Student-Id'],V['student'])
        if status==204:
            self.assertEqual(payload,b''); return None
        self.assertEqual(result['headers']['Content-Type'],'application/json')
        data=json.loads(payload)
        if status>=400: self.assertIsInstance(data['error'],str)
        if status==429: self.assertGreaterEqual(int(result['headers']['Retry-After']),1)
        return data

    def login(self):
        return self.call('POST','/auth/login',200,{k:V[k] for k in ('username','password')})['token']

    def test_identity(self):
        self.assertEqual(self.call('GET','/health',200),{'status':'ok'})
        self.assertEqual(self.call('GET','/whoami',200),{k:V[k] for k in ('student','course','site')})
        for nonce in ('abc','a b+&?=é',''):
            self.assertEqual(self.call('GET','/proof?'+urlencode({'nonce':nonce}),200),{'nonce':nonce,'proof':proof(MATRIC,nonce)})
        self.call('GET','/proof',400)
        self.call('GET','/missing',404)

    def test_login_and_access(self):
        for body in ({},{'username':V['username'],'password':'wrong'},[],{'username':1,'password':None}): self.call('POST','/auth/login',401,body)
        self.call('POST','/auth/login',401,raw=b'bad')
        a,b=self.login(),self.login(); self.assertNotEqual(a,b)
        for path,method in [('/devices','POST'),('/devices/missing','PATCH'),('/devices/missing','DELETE'),('/vlans','POST'),('/lab/reset','POST'),('/lab/token-ttl','POST')]:
            self.call(method,path,401); self.call(method,path,401,token='invalid')
        self.call('POST','/lab/reset',200,token=a); self.call('POST','/lab/reset',200,token=b)
        self.call('GET','/devices',200,token='invalid')

    def test_pages_and_seeds(self):
        for path,items,key in [('/devices',V['devices'],'name'),('/vlans',V['vlans'],'id')]:
            want=sorted(items,key=lambda d:d[key]); page=self.call('GET',path,200)
            self.assertEqual(page,{'items':want,'total':len(want),'limit':10,'offset':0})
            pages=[self.call('GET',path+f'?limit=1&offset={i}',200)['items'][0] for i in range(len(want))]; self.assertEqual(pages,want)
            self.assertEqual(self.call('GET',path+'?limit=100&offset=999',200)['items'],[])
            for q in ('limit=0','limit=101','limit=-1','limit=x','limit=1.5','offset=-1','offset=','offset=x'):
                self.call('GET',path+'?'+q,400)

    def test_device_crud(self):
        t=self.login(); path='/devices'; d={'name':'test-sw99','role':'access','ip':'192.0.2.1'}
        for bad in ({},{**d,'name':'UPPER'},{**d,'name':'a'},{**d,'name':'a'*33},{**d,'role':'server'},{**d,'ip':'::1'},{**d,'ip':'999.1.1.1'},{**d,'ip':123},{**d,'model':None},[]):
            self.call('POST',path,422 if isinstance(bad,dict) else 400,bad,t)
        self.call('POST',path,400,token=t,raw=b'{')
        self.assertEqual(self.call('POST',path,201,d,t),d); self.call('POST',path,409,d,t)
        item=path+'/'+d['name']; self.assertEqual(self.call('GET',item,200),d)
        for bad in ({'ip':'bad'},{'role':[]},{'model':3},{'name':'new-name'}): self.call('PATCH',item,422,bad,t)
        self.assertEqual(self.call('GET',item,200),d)
        changed={**d,'role':'edge','ip':'192.0.2.2','model':'example'}
        self.assertEqual(self.call('PATCH',item,200,{'role':'edge','ip':'192.0.2.2','model':'example'},t),changed)
        self.call('DELETE',item,204,token=t); self.call('GET',item,404); self.call('PATCH',item,404,{},t); self.call('DELETE',item,404,token=t)

    def test_vlan_reset(self):
        t=self.login(); lo,hi=V['vlan_range']; path='/vlans'
        for bad in ({'id':lo-1,'name':'x'},{'id':hi+1,'name':'x'},{'id':str(lo),'name':'x'},{'id':True,'name':'x'},{'id':hi,'name':5},{'id':hi}): self.call('POST',path,422,bad,t)
        self.call('POST',path,409,V['vlans'][0],t); self.call('POST',path,201,{'id':hi,'name':'x'},t)
        self.call('DELETE','/devices/'+V['devices'][0]['name'],204,token=t)
        self.call('POST','/lab/reset',200,token=t)
        self.assertEqual(self.call('GET',path,200)['items'],V['vlans']); self.assertEqual(self.call('GET','/devices',200)['items'],sorted(V['devices'],key=lambda x:x['name']))

    def test_idempotency(self):
        t=self.login(); path='/devices'; d={'name':'idem-test','role':'core','ip':'192.0.2.3'}
        self.assertEqual(self.call('POST',path,201,d,t,key='a'),d)
        self.call('PATCH',path+'/'+d['name'],200,{'model':'changed'},t)
        self.assertEqual(self.call('POST',path,201,{**d,'name':'other-test'},t,key='a'),d)
        self.call('GET',path+'/other-test',404)
        self.call('POST',path,409,d,t,key='b')
        self.call('DELETE',path+'/'+d['name'],204,token=t)
        self.call('POST',path,409,d,t,key='b')
        self.now+=600
        self.call('POST',path,201,d,t,key='a')

    def test_ttl(self):
        t=self.login(); self.now+=601; self.call('POST','/lab/reset',200,token=t)
        t=self.login(); self.call('POST','/lab/token-ttl',422,{'seconds':-1},t)
        self.call('POST','/lab/token-ttl',200,{'seconds':2},t)
        self.call('POST','/lab/reset',200,token=t)
        self.now+=2; self.call('POST','/lab/reset',401,token=t)
        self.call('GET','/devices',200,token=t)
        fresh=self.login(); self.call('POST','/lab/token-ttl',200,{'seconds':3600},fresh)
        self.call('POST','/lab/reset',401,token=t)

    def test_rate(self):
        for i in range(10): self.call('GET','/health',200,step=0.01)
        self.call('GET','/health',429,step=0.01)
        self.call('GET','/health',200,step=1.01)

    def test_openapi(self):
        doc=self.call('GET','/openapi.json',200)
        self.assertTrue(doc['openapi'].startswith('3.'))
        self.assertEqual(set(doc['paths']),{'/health','/whoami','/proof','/auth/login','/devices','/devices/{name}','/vlans','/lab/reset','/lab/token-ttl','/openapi.json'})
        self.assertEqual(doc['paths']['/devices']['post']['security'],[{'bearerAuth':[]}]); self.assertEqual(doc['paths']['/devices']['get']['security'],[])

if __name__=='__main__': unittest.main(verbosity=2)
