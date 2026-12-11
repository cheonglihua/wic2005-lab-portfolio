"""WIC2005 midterm API: single-worker WSGI application."""
import copy
import hmac
import ipaddress
import json
import os
import re
import secrets
import time
from collections import deque
from http import HTTPStatus
from urllib.parse import parse_qs
from wsgiref.simple_server import make_server

from variant import normalise, proof, variant
from openapi import document

BASE = '/api/v1'
ROLES = {'core', 'distribution', 'access', 'edge', 'wireless'}
NAME = re.compile(r'[a-z0-9-]{3,32}', re.ASCII)
DEFAULT_TTL = 3600


class APIError(Exception):
    def __init__(self, status, message):
        self.status, self.message = status, message


def fail(status, message):
    raise APIError(status, message)


def read_json(env, status=400):
    if env.get('CONTENT_TYPE', '').split(';', 1)[0].strip().lower() != 'application/json':
        fail(status, 'Expected a JSON object')
    try:
        size = int(env.get('CONTENT_LENGTH') or 0)
        if not 0 < size <= 1_048_576:
            fail(status, 'Invalid request body length')
        value = json.loads(env['wsgi.input'].read(size))
    except (ValueError, UnicodeError):
        fail(status, 'Invalid JSON')
    if not isinstance(value, dict):
        fail(status, 'Expected a JSON object')
    return value


def valid_device(data, patch=False):
    allowed = {'ip', 'role', 'model'} if patch else {'name', 'ip', 'role', 'model'}
    if set(data) - allowed or (not patch and not {'name', 'ip', 'role'} <= data.keys()):
        fail(422, 'Missing or unexpected device fields')
    if 'name' in data and (not isinstance(data['name'], str) or not NAME.fullmatch(data['name'])):
        fail(422, 'Invalid device name')
    if 'role' in data and (not isinstance(data['role'], str) or data['role'] not in ROLES):
        fail(422, 'Invalid device role')
    if 'ip' in data:
        try:
            if not isinstance(data['ip'], str):
                raise ValueError()
            ipaddress.IPv4Address(data['ip'])
        except ValueError:
            fail(422, 'Invalid IPv4 address')
    if 'model' in data and not isinstance(data['model'], str):
        fail(422, 'Invalid model')
    return dict(data)


def paginate(items, query):
    def number(key, default):
        raw = query.get(key, [str(default)])
        if len(raw) != 1 or not re.fullmatch(r'-?[0-9]+', raw[0]):
            fail(400, 'Invalid pagination')
        try:
            return int(raw[0])
        except ValueError:
            fail(400, 'Invalid pagination')
    limit, offset = number('limit', 10), number('offset', 0)
    if not 1 <= limit <= 100 or offset < 0:
        fail(400, 'Invalid pagination')
    return {'items': items[offset:offset + limit], 'total': len(items), 'limit': limit, 'offset': offset}


class InventoryAPI:
    def __init__(self, matric, clock=time.monotonic):
        self.matric = normalise(matric)
        self.settings = variant(self.matric)
        self.clock = clock
        self.tokens = {}
        self.ttl = DEFAULT_TTL
        self.requests = deque()
        self.cache = {}
        self.reset_data()

    def reset_data(self):
        self.devices = {d['name']: copy.deepcopy(d) for d in self.settings['devices']}
        self.vlans = {v['id']: copy.deepcopy(v) for v in self.settings['vlans']}
        self.cache.clear()

    def authorize(self, env, now):
        parts = env.get('HTTP_AUTHORIZATION', '').split()
        if len(parts) != 2 or parts[0].lower() != 'bearer':
            fail(401, 'Bearer token required')
        issued = self.tokens.get(parts[1])
        if issued is None or now - issued >= self.ttl:
            self.tokens.pop(parts[1], None)
            fail(401, 'Invalid or expired token')

    def create_device(self, env):
        data = valid_device(read_json(env))
        name = data['name']
        if name in self.devices:
            fail(409, 'Device already exists')
        self.devices[name] = data
        return 201, data

    def dispatch(self, env, now):
        method, path = env['REQUEST_METHOD'], env.get('PATH_INFO', '')
        query = parse_qs(env.get('QUERY_STRING', ''), keep_blank_values=True)
        if path == '/' and method == 'GET':
            return 200, {'status': 'ok'}
        if not path.startswith(BASE + '/'):
            fail(404, 'Not found')
        path = path[len(BASE):]
        if method == 'POST' and path == '/auth/login':
            try:
                data = read_json(env, 401)
            except APIError:
                fail(401, 'Invalid credentials')
            user, password = data.get('username'), data.get('password')
            if not isinstance(user, str) or not isinstance(password, str):
                fail(401, 'Invalid credentials')
            if not (hmac.compare_digest(user.encode('utf-8', 'surrogatepass'), self.settings['username'].encode()) and
                    hmac.compare_digest(password.encode('utf-8', 'surrogatepass'), self.settings['password'].encode())):
                fail(401, 'Invalid credentials')
            token = secrets.token_urlsafe(32)
            self.tokens[token] = now
            return 200, {'token': token, 'token_type': 'Bearer'}
        if method in {'POST', 'PATCH', 'DELETE', 'PUT'}:
            self.authorize(env, now)
        if method == 'GET':
            if path == '/health':
                return 200, {'status': 'ok'}
            if path == '/whoami':
                return 200, {k: self.settings[k] for k in ('student', 'course', 'site')}
            if path == '/proof':
                if 'nonce' not in query:
                    fail(400, 'Nonce required')
                nonce = query['nonce'][0]
                return 200, {'nonce': nonce, 'proof': proof(self.matric, nonce)}
            if path == '/openapi.json':
                return 200, document(self.settings['vlan_range'])
        if path == '/devices':
            if method == 'GET':
                return 200, paginate([self.devices[k] for k in sorted(self.devices)], query)
            if method == 'POST':
                key = env.get('HTTP_IDEMPOTENCY_KEY')
                # Store snapshots, so later PATCH cannot change a replayed body.
                for expired in [k for k, v in self.cache.items() if now - v[0] >= 600]:
                    del self.cache[expired]
                if key is not None and key in self.cache:
                    return self.cache[key][1]
                try:
                    result = self.create_device(env)
                except APIError as exc:
                    result = exc.status, {'error': exc.message}
                if key is not None:
                    self.cache[key] = (now, copy.deepcopy(result))
                return result
            fail(405, 'Method not allowed')
        if path.startswith('/devices/') and '/' not in path[len('/devices/'):]:
            name = path[len('/devices/'):]
            if method not in {'GET', 'PATCH', 'DELETE'}:
                fail(405, 'Method not allowed')
            if name not in self.devices:
                fail(404, 'Device not found')
            if method == 'GET':
                return 200, self.devices[name]
            if method == 'DELETE':
                del self.devices[name]
                return 204, None
            data = valid_device(read_json(env, 422), patch=True)
            self.devices[name].update(data)
            return 200, self.devices[name]
        if path == '/vlans':
            if method == 'GET':
                return 200, paginate([self.vlans[k] for k in sorted(self.vlans)], query)
            if method == 'POST':
                data = read_json(env)
                vid, name = data.get('id'), data.get('name')
                lo, hi = self.settings['vlan_range']
                if type(vid) is not int or not lo <= vid <= hi or not isinstance(name, str) or set(data) != {'id', 'name'}:
                    fail(422, 'Invalid VLAN id or name')
                if vid in self.vlans:
                    fail(409, 'VLAN already exists')
                self.vlans[vid] = {'id': vid, 'name': name}
                return 201, self.vlans[vid]
            fail(405, 'Method not allowed')
        if method == 'POST' and path == '/lab/reset':
            self.reset_data()
            return 200, {'status': 'ok'}
        if method == 'POST' and path == '/lab/token-ttl':
            seconds = read_json(env).get('seconds')
            if type(seconds) is not int or seconds < 0:
                fail(422, 'Invalid token lifetime')
            # Expired tokens cannot become valid again when the lifetime grows.
            for token, issued in list(self.tokens.items()):
                if now - issued >= min(self.ttl, seconds):
                    del self.tokens[token]
            self.ttl = seconds
            return 200, {'seconds': seconds}
        if path in {'/health', '/whoami', '/proof', '/openapi.json', '/auth/login', '/lab/reset', '/lab/token-ttl'}:
            fail(405, 'Method not allowed')
        fail(404, 'Not found')

    def __call__(self, env, start_response):
        now = self.clock()
        headers = [('X-Student-Id', self.settings['student']), ('Cache-Control', 'no-store')]
        try:
            # The root is reserved for hosting infrastructure health probes.
            if env.get('PATH_INFO', '').startswith(BASE + '/'):
                while self.requests and now - self.requests[0] >= 1:
                    self.requests.popleft()
                if len(self.requests) >= 10:
                    headers.append(('Retry-After', '1'))
                    fail(429, 'Rate limit exceeded')
                self.requests.append(now)
            status, body = self.dispatch(env, now)
        except APIError as exc:
            status, body = exc.status, {'error': exc.message}
        except Exception:
            # Never expose tracebacks, credentials or matric numbers to clients.
            status, body = 500, {'error': 'Internal server error'}
        payload = b'' if status == 204 else json.dumps(body, ensure_ascii=True, separators=(',', ':')).encode('utf-8')
        if status != 204:
            headers.append(('Content-Type', 'application/json'))
            headers.append(('Content-Length', str(len(payload))))
        start_response(f'{status} {HTTPStatus(status).phrase}', headers)
        return [payload]


# Fail closed if the deployment does not have a private matric number.
app = InventoryAPI(os.environ['STUDENT_MATRIC'])

if __name__ == '__main__':
    # Local testing only. Render uses one synchronous Gunicorn worker.
    with make_server('127.0.0.1', int(os.environ.get('PORT', '8000')), app) as server:
        server.serve_forever()
