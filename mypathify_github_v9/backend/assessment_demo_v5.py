"""mypathify V5: loopback-only fictional CSR analytics demo. Requires V4 beside this file.
No real student use. No analytics persistence. Admin password changes on restart.
"""
import argparse, base64, csv, html, io, json, secrets, threading, time, http.client
from urllib.parse import urlsplit, parse_qs
from pathlib import Path
from http.server import ThreadingHTTPServer
import assessment_demo_v4 as v4
ROOT=v4.ROOT
QUESTIONS=('I understand my interests','I understand my strengths','I understand my subject choices','I understand career pathways','I feel confident exploring my next steps')
CAMPAIGNS=('PILOT-001','PUBLIC')

def ratings(value):
    if value is None:return None
    if not isinstance(value,list) or len(value)!=5 or any(type(x) is not int or not 1<=x<=5 for x in value):raise ValueError('Five integer ratings required')
    return tuple(value)

class Metrics:
    def __init__(self):self.rows={};self.lock=threading.RLock()
    def purge(self):
        cutoff=time.monotonic()-86400
        for k in list(self.rows):
            if self.rows[k]['created']<cutoff:del self.rows[k]
    def start(self,campaign,pre):
        if campaign not in CAMPAIGNS:raise ValueError('Invalid campaign')
        pre=ratings(pre)
        with self.lock:
            self.purge()
            if len(self.rows)>=1000:raise ValueError('Demo capacity reached')
            key=secrets.token_urlsafe(24)
            self.rows[key]=dict(campaign=campaign,pre=pre,post=None,report=False,complete=False,printed=False,created=time.monotonic())
            return key
    def get(self,key):
        self.purge()
        if not isinstance(key,str) or key not in self.rows:raise ValueError('Invalid demo run')
        return self.rows[key]
    def report(self,key,result):
        with self.lock:
            row=self.get(key);c=result['assessment']['competencies'].values();i=result['assessment']['interests'].values()
            count=sum(v['scored_items']+v['pending_human_review'] for v in c)+sum(v['answered'] for v in i)
            row['report']=True;row['complete']|=count==120
    def event(self,key,event,value=None):
        with self.lock:
            row=self.get(key)
            if not row['report']:raise ValueError('Generate a report first')
            if event=='print' and value is None:row['printed']=True
            elif event=='post' and row['post'] is None and value is not None:row['post']=ratings(value)
            else:raise ValueError('Invalid or duplicate event')
    def snapshot(self,campaign='ALL',seeded=False):
        if campaign not in ('ALL',*CAMPAIGNS):raise ValueError('Invalid campaign')
        with self.lock:
            self.purge()
            rows=list(self.rows.values()) if not seeded else seed_rows()
            return summarize([r for r in rows if campaign=='ALL' or r['campaign']==campaign])

def seed_rows():
    return [dict(campaign=CAMPAIGNS[j%2],report=j<45,complete=j<36,printed=j<20,pre=(2,3,2,3,2) if j<42 else None,post=(4,4,3,4,4) if j<30 else None) for j in range(60)]

def summarize(rows):
    n=len(rows);reports=sum(r['report'] for r in rows);complete=sum(r['complete'] for r in rows);prints=sum(r['printed'] for r in rows);pairs=[r for r in rows if r['report'] and r['pre'] is not None and r['post'] is not None];p=len(pairs)
    def avg(k,j):return round(sum(r[k][j] for r in pairs)/p,3) if p else None
    return dict(starts=n,reports=reports,completed_all_items=complete,print_intents=prints,report_rate=round(100*reports/n,2) if n else None,completion_rate=round(100*complete/n,2) if n else None,paired_feedback=p,feedback=[dict(question=q,pre=avg('pre',j),post=avg('post',j),change=round(sum(r['post'][j]-r['pre'][j] for r in pairs)/p,3) if p else None) for j,q in enumerate(QUESTIONS)])

EXTRA=r'''
let runId=null;
const feedbackQuestions=['I understand my interests','I understand my strengths','I understand my subject choices','I understand career pathways','I feel confident exploring my next steps'];
async function eventCall(body){let r=await fetch('/api/demo-event',{method:'POST',headers:{'Content-Type':'application/json','X-Demo-Token':token},body:JSON.stringify(body)});if(!r.ok)throw Error('Demo analytics event rejected ('+r.status+')');return r.json();}
function survey(parent){return feedbackQuestions.map(q=>select(parent,q,[['','Choose or skip'],...Array.from({length:5},(_,i)=>[String(i+1),String(i+1)])],'',()=>{}));}
function readSurvey(fields){let v=fields.map(x=>x.value);if(v.every(x=>x===''))return null;if(v.some(x=>x===''))throw Error('Answer all five ratings or leave all blank.');return v.map(Number);}
function analyticsControls(parent){let d=el('details',undefined,parent);el('summary','Optional fictional analytics run',d);el('p','Only track fictional activity. No answers, marks, career choices or financial values are retained in analytics. One run per page; refresh to start another. Runs expire after 24 hours or server restart.',d);let campaign=select(d,'Demo campaign',[['PILOT-001','PILOT-001'],['PUBLIC','PUBLIC']],'PILOT-001',()=>{});el('p','Optional before ratings: 1 = strongly disagree, 5 = strongly agree.',d);let fields=survey(d),msg=el('p','Not tracking.',d);let b=btn('Start tracked fictional run',async()=>{if(runId)return; b.disabled=true;try{let r=await eventCall({event:'start',campaign:campaign.value,pre:readSurvey(fields)});runId=r.run_id;msg.textContent='Tracking enabled for this fictional run. Generate your report next.';campaign.disabled=true;fields.forEach(x=>x.disabled=true);}catch(e){msg.textContent=e.message;b.disabled=false;}},d);let a=el('a','Open local admin dashboard',d);a.href='/admin';a.target='_blank';a.rel='noopener noreferrer';}
function postFeedback(out){if(!runId)return;let d=section(out,'10 / Optional fictional feedback','Same five statements as the before survey; 1 = strongly disagree, 5 = strongly agree.');let fields=survey(d),msg=el('p','',d);let b=btn('Submit fictional after ratings',async()=>{b.disabled=true;try{let value=readSurvey(fields);if(value===null)throw Error('Provide five ratings or skip this section.');await eventCall({event:'post',run_id:runId,value});msg.textContent='Fictional feedback recorded.';fields.forEach(x=>x.disabled=true);}catch(e){msg.textContent=e.message;b.disabled=false;}},d);}
function trackPrint(){if(runId)eventCall({event:'print',run_id:runId}).catch(()=>{});window.print();}
'''
HTML=v4.HTML.replace("let data={competency_answers",EXTRA+"\nlet data={competency_answers",1).replace("'X-Demo-Token':token},body:JSON.stringify(data)","'X-Demo-Token':token,...(runId?{'X-Demo-Run':runId}:{})},body:JSON.stringify(data)",1).replace("()=>window.print(),tools,true","trackPrint,tools,true",1).replace("render();}catch(e){by('error').textContent=e.message;}}start();","analyticsControls(t);render();}catch(e){by('error').textContent=e.message;}}start();",1).replace("out.scrollIntoView({behavior:'smooth'});","postFeedback(out);out.scrollIntoView({behavior:'smooth'});",1).replace("08 / Next steps and limitations","09 / Next steps and limitations").replace("University Explorer is connected as a saved starter catalogue; EduFinance integration is next.","University Explorer and EduFinance are connected as illustrative tools.").replace("University catalogue is a prior snapshot; EduFinance is not yet connected.","University catalogue is a prior snapshot; EduFinance is a fictional scenario calculator.")

def dashboard(m,campaign,seeded):
    esc=lambda x:html.escape(str(x))
    mode='seeded' if seeded else 'live';title='Seeded fictional example' if seeded else 'Live fictional demo runs'
    cards=''.join(f'<article><small>{esc(k)}</small><strong>{esc(v if v is not None else "—")}</strong></article>' for k,v in [('Assessment starts',m['starts']),('Reports generated',m['reports']),('All 120 items answered',m['completed_all_items']),('Report generation rate',str(m['report_rate'])+'%' if m['report_rate'] is not None else None),('Full response rate',str(m['completion_rate'])+'%' if m['completion_rate'] is not None else None),('Print / save intent',m['print_intents']),('Paired feedback runs',m['paired_feedback'])])
    rows=''.join('<tr>'+''.join('<td>'+esc(x if x is not None else '—')+'</td>' for x in [r['question'],r['pre'],r['post'],r['change']])+'</tr>' for r in m['feedback'])
    links=' '.join(f'<a href="/admin?mode={mode}&amp;campaign={c}">{c}</a>' for c in ('ALL',*CAMPAIGNS))
    return f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>mypathify | CSR analytics demo</title><style>body{{font:16px/1.5 system-ui,sans-serif;margin:0;color:#183044;background:#f4f7f9}}header{{background:#103e46;color:white;padding:24px}}main{{max-width:1050px;margin:auto;padding:20px}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px}}article,section{{background:white;border:1px solid #dbe4e8;border-radius:10px;padding:16px}}strong{{display:block;font-size:28px;color:#103e46}}a{{color:#12666a;margin-right:12px}}table{{width:100%;border-collapse:collapse}}td,th{{padding:10px;text-align:left;border-bottom:1px solid #ddd}}.notice{{background:#fff4de;padding:15px}}@media print{{nav{{display:none}}body{{background:white}}}}</style><header><h1>mypathify / CSR impact analytics</h1>Internal research demonstration</header><main><p class="notice">Fictional data only. No real students or measured educational impact. Runs are not unique people. Print intent is not a confirmed download.</p><nav><a href="/admin?mode=live">Live demo runs</a><a href="/admin?mode=seeded">Seeded example</a><a href="/admin/export.csv?mode={mode}&amp;campaign={campaign}" download="mypathify_demo_aggregate.csv">Export aggregate CSV</a><a href="/">Assessment</a></nav><h2>{title} · {campaign}</h2><p>{links}</p><div class="grid">{cards}</div><h2>Paired self-reported feedback (1–5)</h2><section><p>Matched runs: {m['paired_feedback']}. Means use only runs with both five-item surveys. Changes are descriptive, not causal or validated outcomes.</p><table><thead><tr><th>Statement</th><th>Before</th><th>After</th><th>Change</th></tr></thead><tbody>{rows}</tbody></table></section><p>Full response means all 90 competency tasks and 30 interest questions answered; creative tasks may remain unreviewed. A partial report counts as report generated, not full completion. Each run counts once per metric. No identity, school name, answers or financial inputs stored. Live data is held in memory only; expiry is checked on access after 24 hours. Seeded examples are separate.</p></main></html>'''

class Handler(v4.Handler):
    def admin_ok(self):
        expected='Basic '+base64.b64encode(('admin:'+self.server.password).encode()).decode()
        return secrets.compare_digest(self.headers.get('Authorization',''),expected)
    def challenge(self):
        self.send_response(401);self.send_header('WWW-Authenticate','Basic realm="mypathify local fictional admin"');self.send_header('Cache-Control','no-store');self.send_header('Content-Length','0');self.end_headers()
    def do_GET(self):
        if not self.authorized_host():return self.js(403,{'error':'Host rejected'})
        path=urlsplit(self.path).path
        if path=='/':return self.send_body(200,HTML.replace('__TOKEN__',self.server.token).encode(),'text/html; charset=utf-8')
        if path not in ('/admin','/admin/export.csv'):return super().do_GET()
        if not self.admin_ok():return self.challenge()
        q=parse_qs(urlsplit(self.path).query);mode=q.get('mode',['live'])[0];campaign=q.get('campaign',['ALL'])[0]
        if mode not in ('live','seeded') or campaign not in ('ALL',*CAMPAIGNS):return self.js(400,{'error':'Invalid filter'})
        m=self.server.metrics.snapshot(campaign,mode=='seeded')
        if path=='/admin':return self.send_body(200,dashboard(m,campaign,mode=='seeded').encode(),'text/html; charset=utf-8')
        f=io.StringIO();w=csv.writer(f);w.writerow(['fictional_mode','campaign','metric','value']);
        for k,v in m.items():
            if k!='feedback':w.writerow([mode,campaign,k,v])
        for r in m['feedback']:
            for k in ('pre','post','change'):w.writerow([mode,campaign,r['question']+' / '+k,r[k]])
        return self.send_body(200,f.getvalue().encode(),'text/csv; charset=utf-8')
    def do_POST(self):
        if not self.authorized_host() or self.headers.get('Origin')!='http://'+self.server.host or not secrets.compare_digest(self.headers.get('X-Demo-Token',''),self.server.token):return self.js(403,{'error':'Local demo request rejected'})
        if self.path not in ('/api/evaluate','/api/demo-event'):return self.js(404,{'error':'Not found'})
        if self.headers.get_content_type()!='application/json':return self.js(415,{'error':'JSON required'})
        try:size=int(self.headers.get('Content-Length','-1'))
        except ValueError:size=-1
        if not 0<size<=(65536 if self.path=='/api/evaluate' else 2048):return self.js(413,{'error':'Request size rejected'})
        try:
            p=json.loads(self.rfile.read(size));m=self.server.metrics
            if self.path=='/api/evaluate':
                result=self.server.service.evaluate(p);key=self.headers.get('X-Demo-Run')
                if key:m.report(key,result)
                return self.js(200,result)
            if not isinstance(p,dict):raise ValueError('Invalid event')
            event=p.get('event')
            if event=='start' and set(p)=={'event','campaign','pre'}:return self.js(200,{'run_id':m.start(p['campaign'],p['pre'])})
            if event=='print' and set(p)=={'event','run_id'}:m.event(p['run_id'],event)
            elif event=='post' and set(p)=={'event','run_id','value'}:m.event(p['run_id'],event,p['value'])
            else:raise ValueError('Invalid event')
            return self.js(200,{'ok':True})
        except (ValueError,TypeError,KeyError,UnicodeError,OverflowError,RecursionError):return self.js(400,{'error':'Invalid demo input or run'})

class Server(ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self,service,port):
        super().__init__(('127.0.0.1',port),Handler);self.service=service;self.host=f'127.0.0.1:{self.server_port}';self.token=secrets.token_hex(24);self.password=secrets.token_urlsafe(18);self.metrics=Metrics()

def selftest(service,root):
    server=Server(service,0);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();checks=[]
    def check(n,c):
        if not c:raise AssertionError(n)
        checks.append(n)
    h={'Origin':'http://'+server.host,'X-Demo-Token':server.token,'Content-Type':'application/json'};auth={'Authorization':'Basic '+base64.b64encode(('admin:'+server.password).encode()).decode()}
    def req(method,path,p=None,headers=None):
        c=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=5)
        try:c.request(method,path,None if p is None else json.dumps(p),headers or {});r=c.getresponse();return r.status,r.read()
        finally:c.close()
    def ev(p):return req('POST','/api/demo-event',p,h)
    try:
        check('home query handled',req('GET','/?utm_source=test')[0]==200);check('analytics UI present',b'Start tracked fictional run' in req('GET','/')[1]);check('admin auth required',req('GET','/admin')[0]==401);check('export auth required',req('GET','/admin/export.csv')[0]==401);check('admin renders',req('GET','/admin',headers=auth)[0]==200);check('invalid filter rejected',req('GET','/admin?campaign=x',headers=auth)[0]==400)
        check('zero denominator missing',server.metrics.snapshot()['completion_rate'] is None);check('seed independent',server.metrics.snapshot(seeded=True)['starts']==60 and server.metrics.snapshot()['starts']==0);check('seed pairs',server.metrics.snapshot(seeded=True)['paired_feedback']==30);check('no event without token',req('POST','/api/demo-event',{},{} )[0]==403);check('unknown campaign rejected',ev({'event':'start','campaign':'X','pre':None})[0]==400);check('identity rejected',ev({'event':'start','campaign':'PUBLIC','pre':None,'name':'test'})[0]==400);check('boolean rejected',ev({'event':'start','campaign':'PUBLIC','pre':[True,2,3,4,5]})[0]==400)
        s,b=ev({'event':'start','campaign':'PILOT-001','pre':[2,3,2,3,2]});key=json.loads(b)['run_id'];check('run started',s==200 and server.metrics.snapshot()['starts']==1);check('post before report rejected',ev({'event':'post','run_id':key,'value':[4]*5})[0]==400);check('invalid run rejected',req('POST','/api/evaluate',{},dict(h,**{'X-Demo-Run':'fake'}))[0]==400)
        rh=dict(h,**{'X-Demo-Run':key});check('partial report accepted',req('POST','/api/evaluate',{},rh)[0]==200);check('partial not completion',server.metrics.snapshot()['reports']==1 and server.metrics.snapshot()['completed_all_items']==0);check('repeat report deduplicated',req('POST','/api/evaluate',{},rh)[0]==200 and server.metrics.snapshot()['reports']==1)
        schema=service.form_schema();full={'competency_answers':{q['id']:q['options'][0]['id'] if q['type']=='single_choice' else 'Fictional test' for q in schema['competency_items']},'interest_answers':{q['id']:3 for q in schema['interest_items']}}
        st,b=req('POST','/api/evaluate',full,rh);check('full report accepted',st==200);check('full completion counted',server.metrics.snapshot()['completed_all_items']==1);check('rank disabled',json.loads(b)['ranking_enabled'] is False);check('post accepted',ev({'event':'post','run_id':key,'value':[4]*5})[0]==200);check('post duplicate rejected',ev({'event':'post','run_id':key,'value':[5]*5})[0]==400);check('matched feedback delta',server.metrics.snapshot()['feedback'][0]['change']==2);check('print counted once',ev({'event':'print','run_id':key})[0]==200 and ev({'event':'print','run_id':key})[0]==200 and server.metrics.snapshot()['print_intents']==1);check('campaign filter',server.metrics.snapshot('PUBLIC')['starts']==0);check('untracked report does not count',req('POST','/api/evaluate',{},h)[0]==200 and server.metrics.snapshot()['reports']==1);check('no private answers in analytics',set(server.metrics.rows[key])=={'campaign','pre','post','report','complete','printed','created'});check('CSV aggregate no run IDs',req('GET','/admin/export.csv',headers=auth)[0]==200 and key.encode() not in req('GET','/admin/export.csv',headers=auth)[1]);check('private bank unavailable',req('GET','/knowledge_base/assessment_bank_v1.json')[0]==404);check('finance API unavailable',req('POST','/api/finance',{},h)[0]==404);server.metrics.rows[key]['created']-=86401;check('expiry',server.metrics.snapshot()['starts']==0)
    finally:server.shutdown();server.server_close();thread.join(timeout=5)
    out=root/'reports'/'assessment_demo_selftest_v5.json';out.parent.mkdir(exist_ok=True);out.write_text(json.dumps(dict(status='synthetic_analytics_checks_passed',checks_passed=len(checks),checks=checks,student_data_used=False,persistence=False,production_security_validated=False,browser_manual_testing_pending=True),indent=2)+'\n',encoding='utf-8');print(f'{len(checks)} synthetic analytics HTTP and logic checks passed. Saved: {out}')

def main():
    p=argparse.ArgumentParser();p.add_argument('--selftest',action='store_true');p.add_argument('--port',type=int,default=8766);p.add_argument('--root',type=Path,default=ROOT);a=p.parse_args();service=v4.AssessmentBackend(a.root)
    if a.selftest:return selftest(service,a.root)
    with Server(service,a.port) as s:
        print(f'Fictional demo: http://{s.host}/\nAdmin: http://{s.host}/admin\nUsername: admin\nPassword: {s.password}\nCtrl+C to stop. All demo analytics reset on restart.',flush=True)
        try:s.serve_forever()
        except KeyboardInterrupt:pass
if __name__=='__main__':main()
