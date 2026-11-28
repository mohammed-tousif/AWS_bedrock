import json
import os
import secrets
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from .core import Clinic, BoundaryError
from .agent import OfflineAgent, HarnessAgent

ROOT = Path(__file__).resolve().parent.parent


def handler_class(clinic, agent, port):
    csrf = {}
    origin = f'http://127.0.0.1:{port}'

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass  # Do not log raw queries or session cookies.

        def send(self, code, data, cookie=None, html=False):
            body = data.encode() if html else json.dumps(data).encode()
            self.send_response(code)
            self.send_header('Content-Type', 'text/html; charset=utf-8' if html else 'application/json')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('X-Frame-Options', 'DENY')
            self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'; connect-src 'self'")
            self.send_header('Content-Length', str(len(body)))
            if cookie:
                self.send_header('Set-Cookie', f'care_session={cookie}; HttpOnly; SameSite=Strict; Path=/; Max-Age=3600')
            self.end_headers()
            self.wfile.write(body)

        def sid(self):
            c = SimpleCookie(self.headers.get('Cookie', ''))
            return c['care_session'].value if 'care_session' in c else ''

        def valid_host(self):
            return self.headers.get('Host') == f'127.0.0.1:{port}'

        def do_GET(self):
            if not self.valid_host():
                return self.send(403, {'error': 'Invalid host'})
            path = urlsplit(self.path).path
            if path == '/':
                return self.send(200, (ROOT/'web/index.html').read_text(encoding='utf-8'), html=True)
            if path == '/api/session':
                sid = self.sid()
                try:
                    clinic.identity(sid)
                except BoundaryError:
                    sid = clinic.session()
                token = csrf.setdefault(sid, secrets.token_urlsafe(32))
                return self.send(200, {'csrf': token, 'mode': agent.mode, 'slots': clinic.slots(),
                    'bookings': clinic.own_bookings(sid), 'trace': clinic.trace()}, cookie=sid)
            self.send(404, {'error': 'Not found'})

        def do_POST(self):
            if not self.valid_host() or self.headers.get('Origin') != origin:
                return self.send(403, {'error': 'Same-origin requests required'})
            sid = self.sid()
            if not sid or not secrets.compare_digest(self.headers.get('X-CSRF-Token', ''), csrf.get(sid, '!')):
                return self.send(403, {'error': 'Invalid session or CSRF token'})
            try:
                length = int(self.headers.get('Content-Length', '0'))
                if not 0 < length <= 4096:
                    raise BoundaryError('Request too large or empty.')
                body = json.loads(self.rfile.read(length))
                if not isinstance(body, dict):
                    raise BoundaryError('Expected a JSON object.')
                if self.path == '/api/chat':
                    if set(body) != {'message'} or not isinstance(body['message'], str) or not 0 < len(body['message']) <= 2000:
                        raise BoundaryError('Enter a message of 1–2,000 characters.')
                    result = agent.reply(sid, body['message'])
                elif self.path == '/api/confirm':
                    if set(body) != {'confirmation'} or not isinstance(body['confirmation'], str):
                        raise BoundaryError('Invalid confirmation request.')
                    result = clinic.confirm(sid, body['confirmation'])
                    result['text'] = 'Confirmed. Your synthetic booking reference is '+result['booking_id']+'.'
                else:
                    return self.send(404, {'error': 'Not found'})
                self.send(200, dict(result, trace=clinic.trace(), bookings=clinic.own_bookings(sid), slots=clinic.slots()))
            except (BoundaryError, ValueError, TypeError) as e:
                self.send(400, {'error': str(e), 'trace': clinic.trace()})
            except Exception as exc:
                print('Service failure:', type(exc).__name__, flush=True)
                self.send(503, {'error': 'Service unavailable. Check server logs. No agent action can commit a booking.'})

    return Handler


def serve(port=8082):
    clinic = Clinic(str(ROOT / 'demo.db'))
    agent = HarnessAgent(clinic) if os.environ.get('CAREB_HARNESS_ARN') else OfflineAgent(clinic)
    origin = f'http://127.0.0.1:{port}'
    print(f'CareBoundary | {agent.mode} | {origin}', flush=True)
    ThreadingHTTPServer(('127.0.0.1', port), handler_class(clinic, agent, port)).serve_forever()


if __name__ == '__main__':
    serve(int(os.environ.get('PORT', '8082')))
