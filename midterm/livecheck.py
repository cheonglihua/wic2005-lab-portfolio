"""External HTTP checks against your own API. Run before submission, not during marking.
Usage: python livecheck.py <matric> <base-url>
"""
import concurrent.futures
import json
import os
import sys
import time
import unittest
import urllib.request
import urllib.error
from uuid import uuid4

if len(sys.argv) != 3:
    sys.exit('Usage: python livecheck.py <matric> <base-url>')
os.environ['STUDENT_MATRIC'] = sys.argv[1]
BASE = sys.argv[2].rstrip('/')
if not BASE.endswith('/api/v1'): BASE += '/api/v1'
from test_api import Contract, V


def request(method, path, body=None, token=None, key=None, raw=None):
    headers = {'User-Agent':'WIC2005-external-check', 'Cache-Control':'no-cache'}
    if token is not None: headers['Authorization']='Bearer '+token
    if key is not None: headers['Idempotency-Key']=key
    data=raw if raw is not None else json.dumps(body).encode() if body is not None else None
    if data is not None: headers['Content-Type']='application/json'
    req=urllib.request.Request(BASE+path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return r.status, {k.lower():v for k,v in r.headers.items()}, r.read()
    except urllib.error.HTTPError as r:
        return r.code, {k.lower():v for k,v in r.headers.items()}, r.read()

class Live(Contract):
    def setUp(self):
        self.now=0
        t=self.login()
        self.call('POST','/lab/token-ttl',200,{'seconds':3600},t)
        self.call('POST','/lab/reset',200,token=t)
    def tearDown(self):
        t=self.login()
        self.call('POST','/lab/token-ttl',200,{'seconds':3600},t)
        self.call('POST','/lab/reset',200,token=t)
    def call(self, method, path, status, body=None, token=None, key=None, raw=None, step=.11):
        time.sleep(.12)
        actual, headers, data=request(method,path,body,token,key,raw)
        if actual==429 and status!=429:
            time.sleep(max(1,int(headers.get('retry-after','1')))+.1)
            actual,headers,data=request(method,path,body,token,key,raw)
        self.assertEqual(actual,status,(method,path,actual))
        self.assertEqual(headers.get('x-student-id'),V['student'])
        if status==204:
            self.assertEqual(data,b''); return None
        self.assertEqual(headers.get('content-type','').split(';')[0],'application/json')
        decoded=json.loads(data)
        if status>=400: self.assertIsInstance(decoded['error'],str)
        return decoded
    def test_idempotency(self):
        t=self.login(); p='/devices'; k=uuid4().hex; d={'name':'idem-test','role':'core','ip':'192.0.2.3'}
        self.assertEqual(self.call('POST',p,201,d,t,key=k),d)
        self.call('PATCH',p+'/idem-test',200,{'model':'changed'},t)
        self.assertEqual(self.call('POST',p,201,{**d,'name':'other-test'},t,key=k),d)
        self.call('GET',p+'/other-test',404)
        self.assertEqual(self.call('GET',p,200)['total'],6)
        # Exact 600-second expiry tested with virtual clock in test_api.py.
    def test_ttl(self):
        t=self.login(); self.call('POST','/lab/token-ttl',200,{'seconds':5},t)
        time.sleep(5.2)
        self.call('POST','/lab/reset',401,token=t)
        self.call('GET','/devices',200,token=t)
        fresh=self.login(); self.call('POST','/lab/token-ttl',200,{'seconds':3600},fresh)
        self.call('POST','/lab/reset',401,token=t)
    def test_rate(self):
        time.sleep(1.1)
        with concurrent.futures.ThreadPoolExecutor(max_workers=25) as pool:
            results=list(pool.map(lambda _:request('GET','/health'),range(30)))
        limited=[(h,d) for s,h,d in results if s==429]
        self.assertTrue(limited,'No 429 observed; network may have spread arrivals over multiple seconds. Retry from a faster connection.')
        self.assertTrue(all(s in (200,429) for s,_,_ in results))
        for h,d in limited:
            self.assertEqual(h.get('x-student-id'),V['student'])
            self.assertGreaterEqual(int(h['retry-after']),1)
            self.assertIsInstance(json.loads(d)['error'],str)
        time.sleep(1.1); self.call('GET','/health',200)

if __name__=='__main__':
    print('External HTTP checks:',BASE,flush=True)
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Live)
    sys.exit(0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1)
