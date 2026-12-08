"""mypathify V6: clean local product preview; V5 sample mode remains separate.
Requires assessment_demo_v4.py and assessment_demo_v5.py beside this file.
Not a validated student assessment. Do not deploy publicly or use with students
before independent review and appropriate approvals and authorization.
"""
import argparse
import http.client
import json
import re
import threading
from pathlib import Path
from urllib.parse import urlsplit
import assessment_demo_v5 as v5

ROOT = v5.ROOT
NOTICE = ('<p class="muted" style="font-size:14px;margin:0 0 12px">'
          'Preview assessment · Not yet validated for student guidance. '
          'Do not enter identifying information. Responses are processed locally '
          'and are not saved by this application.</p>')

def clean_html():
    source = v5.v4.HTML
    source, n = re.subn(r'<div class="notice">.*?</div><div class="demo-banner" id="demoTools"></div>', NOTICE, source, count=1, flags=re.S)
    if n != 1:
        raise RuntimeError('V4 notice layout differs; keep the original files.')
    pairs = [
        ('mypathify | Research demo', 'mypathify | Pathway exploration'),
        ('Select a fictional ambition', 'Select a career ambition'),
        ('Generate internal report', 'Generate my report'),
        ('Clear fictional answers and report?', 'Clear your answers and report?'),
        ('Edit fictional responses', 'Edit responses'),
        ('mypathify  /  Research demonstration', 'mypathify  /  Pathway exploration'),
        ('Your fictional pathway exploration report', 'Your pathway exploration report'),
        ("el('p',r.notice,hero)", "el('p','Exploratory evidence only. This assessment is not yet validated for student guidance or admission decisions.',hero)"),
        ('Illustrative AED education funding scenario. Use fictional inputs only; values stay in page memory and are not submitted to the backend.', 'Illustrative AED education funding scenario. Values stay in page memory and are not submitted to the backend.'),
        ('Custom fictional scenario', 'Custom planning scenario'),
        ('Reset fictional scenario', 'Reset planning scenario'),
        ('this fictional scenario', 'this planning scenario'),
        ('08 / Next steps and limitations', '09 / Next steps and limitations'),
        ('University Explorer is connected as a saved starter catalogue; EduFinance integration is next.', 'Explore the saved university catalogue and education planning estimates.'),
        ('University catalogue is a prior snapshot; EduFinance is not yet connected.', 'University catalogue is a prior snapshot; EduFinance estimates are illustrative.'),
        ("let t=by('demoTools');btn('Load fictional demo profile',loadDemo,t,true);el('small','  Fills sample responses without using answer keys. No student data.',t);render();", 'render();'),
        ("t.setAttribute('aria-label','Creative response');", "t.setAttribute('aria-label','Creative response');t.placeholder='Do not include names or other identifying details.';"),
    ]
    for old, new in pairs:
        if old not in source:
            raise RuntimeError('Expected V4 interface text missing: '+old[:60])
        source = source.replace(old, new)
    source, n = re.subn(r'function loadDemo\(\)\{.*?\nlet printStates=', 'let printStates=', source, count=1, flags=re.S)
    if n != 1:
        raise RuntimeError('Sample loader layout differs')
    return source

class PreviewHandler(v5.Handler):
    def do_GET(self):
        if urlsplit(self.path).path == '/':
            if not self.authorized_host():
                return self.js(403, {'error':'Host rejected'})
            return self.send_body(200, self.server.preview_html.replace('__TOKEN__',self.server.token).encode(), 'text/html; charset=utf-8')
        return super().do_GET()
    def do_POST(self):
        # No analytics in the clean preview, including manually crafted requests.
        if urlsplit(self.path).path == '/api/demo-event' or self.headers.get('X-Demo-Run') is not None:
            return self.js(403, {'error':'Analytics disabled in clean preview'})
        return super().do_POST()

class PreviewServer(v5.Server):
    def __init__(self, service, port):
        self.preview_html = clean_html()
        super().__init__(service, port)
        self.RequestHandlerClass = PreviewHandler


def selftest(service, root):
    checks = []
    def check(name, condition):
        if not condition: raise AssertionError(name)
        checks.append(name)
    with PreviewServer(service, 0) as s:
        thread = threading.Thread(target=s.serve_forever,daemon=True);thread.start()
        def req(method, path, body=None, headers=None):
            c=http.client.HTTPConnection('127.0.0.1',s.server_port,timeout=5)
            try:
                c.request(method,path,body,headers or {});r=c.getresponse();return r.status,r.read()
            finally:c.close()
        try:
            st, page=req('GET','/?utm_source=test')
            check('clean home available',st==200)
            check('large notice removed',b'Internal research demonstration only' not in page)
            check('short validation notice retained',b'Not yet validated for student guidance' in page)
            check('sample loader removed',b'Load fictional demo profile' not in page and b'function loadDemo' not in page)
            check('analytics controls removed',b'Optional fictional analytics run' not in page)
            check('professional report label',b'Your pathway exploration report' in page)
            check('finance retained',b'08 / EduFinance' in page)
            check('university retained',b'07 / UAE University Explorer' in page)
            h={'Origin':'http://'+s.host,'X-Demo-Token':s.token,'Content-Type':'application/json'}
            st,b=req('POST','/api/evaluate','{}',h)
            check('report generated',st==200 and len(json.loads(b)['pathway_evidence'])==15)
            check('ranking stays disabled',json.loads(b)['ranking_enabled'] is False)
            check('analytics endpoint blocked',req('POST','/api/demo-event','{}',h)[0]==403)
            check('tracked report blocked',req('POST','/api/evaluate','{}',{**h,'X-Demo-Run':'fake'})[0]==403)
            check('no recorded runs',s.metrics.snapshot()['starts']==0)
            check('admin password required',req('GET','/admin')[0]==401)
            check('private bank unavailable',req('GET','/knowledge_base/assessment_bank_v1.json')[0]==404)
            check('sample mode retains label',b'Load fictional demo profile' in v5.HTML.encode())
        finally:s.shutdown();thread.join(timeout=5)
    out=root/'reports'/'assessment_demo_selftest_v6.json';out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({'checks_passed':len(checks),'checks':checks,'student_use_validated':False,'browser_testing_pending':True,'clean_preview_analytics_enabled':False},indent=2)+'\n',encoding='utf-8')
    print(f'{len(checks)} preview checks passed. Saved: {out}')


def main():
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8766);p.add_argument('--root',type=Path,default=ROOT);p.add_argument('--selftest',action='store_true');p.add_argument('--sample',action='store_true',help='Run original labeled fictional demo and analytics')
    a=p.parse_args();service=v5.v4.AssessmentBackend(a.root)
    if a.selftest:return selftest(service,a.root)
    cls=v5.Server if a.sample else PreviewServer
    with cls(service,a.port) as s:
        print(f'mypathify {"sample mode" if a.sample else "clean preview"}: http://{s.host}/\nAdmin: http://{s.host}/admin\nUsername: admin\nPassword: {s.password}\nCtrl+C to stop.',flush=True)
        try:s.serve_forever()
        except KeyboardInterrupt:pass
if __name__=='__main__':main()
