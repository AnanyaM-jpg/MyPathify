"""Restricted mypathify V9 investor showcase, not a student assessment service."""
import base64
import binascii
import hashlib
import hmac
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'backend'))
from unified_assessment_v1 import AssessmentBackend
from assessment_demo_v8 import professional_html


def create_app(password, origin, root=ROOT):
    if not isinstance(password, str) or len(password) < 20 or not password.isascii() or ':' in password or any(c.isspace() for c in password):
        raise RuntimeError('Set DEMO_PASSWORD to a strong random ASCII password of at least 20 characters, without spaces or colons.')
    origin = origin.rstrip('/')
    u = urlsplit(origin)
    if u.scheme != 'https' or not u.hostname or u.username or u.password or u.path or u.query or u.fragment:
        raise RuntimeError('Set APP_ORIGIN to the exact HTTPS service URL or use RENDER_EXTERNAL_URL.')
    service = AssessmentBackend(root)
    token = hmac.new(password.encode(), ('mypathify-v9:'+origin).encode(), hashlib.sha256).hexdigest()
    page = professional_html().replace('In this local showcase, responses are processed without saving them and analytics are disabled. Do not enter identifying details.', 'In this hosted showcase, responses are sent to the server for processing. The application does not save responses and analytics are disabled. Hosting infrastructure may retain operational logs. Use sample responses only; do not enter identifying details.').replace('__TOKEN__', token).encode()
    expected = b'viewer:' + password.encode()
    headers = [('Cache-Control','no-store'),('X-Content-Type-Options','nosniff'),('X-Frame-Options','DENY'),('Referrer-Policy','no-referrer'),('Content-Security-Policy',"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'"),('X-Robots-Tag','noindex, nofollow'),('Strict-Transport-Security','max-age=31536000')]
    def app(environ, start_response):
        def send(status, obj, kind='application/json; charset=utf-8', extra=()):
            body = obj if isinstance(obj, bytes) else json.dumps(obj,ensure_ascii=False,allow_nan=False).encode()
            start_response(status, headers+[('Content-Type',kind),('Content-Length',str(len(body)))]+list(extra))
            return [body]
        path, method = environ.get('PATH_INFO',''), environ.get('REQUEST_METHOD','')
        if method == 'GET' and path == '/healthz':
            return send('200 OK',{'status':'ok'})
        if environ.get('HTTP_HOST','').lower() != u.netloc.lower():
            return send('403 Forbidden',{'error':'Host rejected'})
        try:
            scheme, credential = environ.get('HTTP_AUTHORIZATION','').split(' ',1)
            authorized = scheme.lower()=='basic' and hmac.compare_digest(base64.b64decode(credential,validate=True), expected)
        except (ValueError,TypeError,binascii.Error):
            authorized = False
        if not authorized:
            return send('401 Unauthorized',{'error':'Private demonstration'},extra=[('WWW-Authenticate','Basic realm="mypathify private showcase", charset="UTF-8"')])
        if method == 'GET' and path == '/':
            return send('200 OK',page,'text/html; charset=utf-8')
        if method == 'GET' and path == '/api/schema':
            return send('200 OK',service.form_schema())
        if method != 'POST' or path != '/api/evaluate':
            return send('404 Not Found',{'error':'Not found'})
        if environ.get('HTTP_ORIGIN') != origin or not hmac.compare_digest(environ.get('HTTP_X_DEMO_TOKEN','').encode(),token.encode()) or 'HTTP_X_DEMO_RUN' in environ:
            return send('403 Forbidden',{'error':'Request rejected'})
        if environ.get('CONTENT_TYPE','').split(';',1)[0].strip().lower() != 'application/json':
            return send('415 Unsupported Media Type',{'error':'JSON required'})
        try: size = int(environ.get('CONTENT_LENGTH',''))
        except (ValueError,TypeError): size = -1
        if not 0 < size <= 65536:
            return send('413 Payload Too Large',{'error':'Request size rejected'})
        try:
            raw = environ['wsgi.input'].read(size)
            if len(raw)!=size: raise ValueError('Incomplete request')
            result = service.evaluate(json.loads(raw))
        except (ValueError,TypeError,KeyError,UnicodeError,OverflowError,RecursionError):
            return send('400 Bad Request',{'error':'Invalid assessment input'})
        return send('200 OK',result)
    return app

# Gunicorn uses this factory. Missing credentials prevent startup.
def application_factory():
    return create_app(os.environ.get('DEMO_PASSWORD',''), os.environ.get('APP_ORIGIN') or os.environ.get('RENDER_EXTERNAL_URL',''))
