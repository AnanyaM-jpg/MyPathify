"""mypathify V8 — local, supervised startup showcase.
Requires unchanged assessment_demo_v4.py, v5.py, v6.py and existing engines.
Default mode does not record analytics or persist responses. Not a validated
student assessment; do not deploy or use for actual student decisions yet.
"""
import argparse, json, threading, http.client, base64
from pathlib import Path
import assessment_demo_v6 as v6

ROOT = v6.ROOT
CSS = r'''
:root{--ink:#102c3d;--muted:#536777;--accent:#006d68;--line:#dce5e8;--paper:#fff;--bg:#f5f8f8;--soft:#eaf5f1}*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 system-ui,-apple-system,"Segoe UI",sans-serif}button,input,textarea,select{font:inherit}button,a,input,textarea,select,summary{outline-offset:4px}button:focus-visible,a:focus-visible,input:focus-visible,select:focus-visible,textarea:focus-visible,summary:focus-visible{outline:3px solid #0a8f83}button{min-height:44px;padding:10px 18px;border:1px solid var(--line);border-radius:10px;font-weight:650;transition:background .15s,color .15s}button:hover:not(:disabled){background:#eaf5f1;color:#004d4a}button.primary,button[aria-current=step]{background:var(--accent);border-color:var(--accent);color:white}button.primary:hover:not(:disabled){background:#005954;color:white}a{color:var(--accent)}[hidden]{display:none!important}
.site-header{background:white;color:var(--ink);border-bottom:1px solid var(--line);padding:0 28px}.header-inner{max-width:1260px;margin:auto;display:flex;align-items:center;justify-content:space-between;min-height:76px;gap:16px}.brand{display:flex;align-items:center;gap:11px;color:var(--ink);text-decoration:none;font-size:26px;font-weight:800;letter-spacing:-1.5px}.brand-mark{width:38px;height:38px;background:var(--accent);border-radius:11px;position:relative;flex-shrink:0}.brand-mark:before,.brand-mark:after{content:"";position:absolute;border:2px solid white;border-left:0;border-bottom:0;transform:rotate(45deg);width:12px;height:12px;top:12px;left:6px}.brand-mark:after{left:15px;opacity:.65}.header-caption{font-size:13px;color:var(--muted);letter-spacing:.04em}.header-action{font-size:14px;min-height:40px;background:transparent}
main{max-width:1260px;margin:0 auto;padding:32px 28px 50px}.landing{padding:0;border:0;background:none;margin:0}.hero{display:grid;grid-template-columns:1.18fr .82fr;gap:42px;align-items:center;padding:60px 48px;background:white;border:1px solid var(--line);border-radius:26px;box-shadow:0 12px 40px #183b4210}.hero .eyebrow{color:var(--accent);font-size:12px;letter-spacing:.15em;margin:0 0 16px}.hero h1{font-size:clamp(38px,5.5vw,72px);line-height:1.02;letter-spacing:-.055em;margin:0 0 24px;font-weight:800}.hero h1 span{color:var(--accent)}.hero .lede{max-width:560px;color:var(--muted);font-size:18px;margin:0 0 26px}.hero .primary{padding:14px 22px;min-height:54px;font-size:16px}.hero .sub{font-size:13px;margin:14px 0 0;color:var(--muted)}.journey{background:#102f3d;color:white;border-radius:20px;padding:28px;position:relative;overflow:hidden}.journey:before{content:"";position:absolute;width:250px;height:250px;border:1px solid #ffffff20;border-radius:50%;right:-100px;top:-110px;pointer-events:none}.journey h2{font-size:24px;letter-spacing:-.02em;margin:8px 0 24px}.journey .eyebrow{color:#a9dbce}.journey-item{display:flex;gap:14px;align-items:center;border-top:1px solid #ffffff26;padding:16px 0}.journey-item:last-child{padding-bottom:0}.journey-index{border-radius:12px;background:#ffffff13;color:#a9dbce;padding:9px 12px;font-weight:700;font-variant-numeric:tabular-nums}.journey-item strong{display:block;font-size:16px}.journey-item small{display:block;color:#c2d5dc;font-size:13px}.feature-strip{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin-top:20px}.feature{border:1px solid var(--line);background:white;border-radius:16px;padding:22px}.feature small{color:var(--accent);font-weight:700;letter-spacing:.08em;text-transform:uppercase}.feature h3{font-size:20px;letter-spacing:-.02em;margin:9px 0}.feature p{color:var(--muted);font-size:14px;margin:0}
.workspace{display:grid;grid-template-columns:258px minmax(0,1fr);gap:24px;align-items:start}.sidebar{position:sticky;top:20px;background:white;border:1px solid var(--line);border-radius:18px;padding:20px}.sidebar .eyebrow{color:var(--muted);margin:0 0 12px}.sidebar nav{display:flex;flex-direction:column;margin:0;gap:6px}.sidebar nav button{text-align:left;display:flex;align-items:center;gap:12px;padding:11px 12px;min-height:54px;background:transparent;border-color:transparent;font-size:14px;font-weight:650}.sidebar nav button[aria-current=step]{background:var(--soft);color:#005a54;border-color:#cce5de}.step-num{display:grid;place-items:center;width:29px;height:29px;border-radius:9px;background:#f0f4f5;color:var(--muted);font-size:12px;font-weight:750;flex-shrink:0}.sidebar nav button[aria-current=step] .step-num{background:var(--accent);color:white}.sidebar #progress{margin-top:22px;border-top:1px solid var(--line);padding-top:18px}.sidebar #progress small{display:block;font-size:12px}.sidebar progress{height:8px;margin:10px 0}.workspace-main{min-width:0}#formview>section{margin:0;background:white;border:1px solid var(--line);border-radius:18px;padding:32px;box-shadow:0 8px 26px #17394308}#formview h2{font-size:clamp(25px,3vw,36px);letter-spacing:-.035em;margin:0 0 10px}#formview>section>p{color:var(--muted)}#formview fieldset{border:1px solid var(--line);border-radius:14px;padding:18px;margin:24px 0;min-width:0}#formview legend{font-size:17px;line-height:1.5;padding:0 7px}#formview fieldset label,#formview label:has(input[type=checkbox]){display:flex;align-items:flex-start;gap:12px;border:1px solid var(--line);border-radius:10px;padding:12px;margin:8px 0;cursor:pointer;transition:background .12s}#formview fieldset label:hover,#formview label:has(input[type=checkbox]):hover{background:#f0f8f5}#formview label:has(input:checked){background:var(--soft);border-color:#72b7a9}input[type=radio],input[type=checkbox]{accent-color:var(--accent);width:18px;height:18px;flex-shrink:0;margin:3px 0 0}select,textarea,.university-controls input{border:1px solid #b7c8ce;border-radius:10px;padding:12px;min-height:46px;color:var(--ink);background:white}#formview label:has(select){font-weight:650;margin:15px 0}#formview label select{display:block;margin-top:7px;font-weight:400}.actions{gap:10px;align-items:center}#actions{justify-content:flex-end;margin:16px 0 0}#actions button:last-child{margin-left:auto;font-size:13px;color:var(--muted);background:transparent;border-color:transparent}#error:not(:empty){padding:12px;border:1px solid #e8c7c4;background:#fff4f2;border-radius:10px;margin-bottom:12px}progress{appearance:none;border:none;border-radius:10px;overflow:hidden;background:#e5edef;height:8px}progress::-webkit-progress-bar{background:#e5edef}progress::-webkit-progress-value{background:var(--accent);border-radius:10px}progress::-moz-progress-bar{background:var(--accent)}
body[data-view=landing] .workspace,body[data-view=report] .workspace,body:not([data-view=report]) #report,body:not([data-view=landing]) .landing{display:none}#report{min-width:0}.report-hero{background:#102f3d;border-radius:22px;padding:30px;color:white}.report-hero h2{font-size:clamp(28px,4vw,44px);letter-spacing:-.04em}.report-hero .evidence-card{background:#fff;color:var(--ink);border:0}.report-hero .metric{color:var(--accent)}.report-section{border-radius:18px;border:1px solid var(--line);padding:26px;margin:18px 0;box-shadow:0 3px 18px #17394305}.report-section h2{font-size:24px;letter-spacing:-.025em}.report-grid{gap:14px;grid-template-columns:repeat(auto-fit,minmax(min(100%,215px),1fr))}.evidence-card{border-radius:14px;padding:19px}.metric{color:var(--accent);font-size:26px;font-variant-numeric:tabular-nums}.report-note{border-left:3px solid #88bcb1;background:#f0f7f5;border-radius:0 8px 8px 0;color:var(--muted);font-size:14px}.report-section details{border-radius:12px;padding:15px;overflow-wrap:anywhere}.report-section summary{color:var(--ink)}.report-section table{display:block;overflow-x:auto}.report-jump{display:flex;flex-wrap:wrap;gap:8px;padding:14px;background:white;border:1px solid var(--line);border-radius:14px;margin:16px 0}.report-jump button{font-size:13px;padding:7px 11px;min-height:38px}.bundle{border-radius:0 10px 10px 0}.site-footer{max-width:1260px;margin:auto;padding:20px 28px 32px;color:var(--muted);font-size:13px;display:flex;justify-content:space-between;gap:12px;border-top:1px solid var(--line)}.site-footer button{background:none;border:0;padding:4px;min-height:32px;font-size:13px}.about{max-width:550px;width:calc(100% - 32px);border:1px solid var(--line);border-radius:18px;padding:26px;color:var(--ink);box-shadow:0 16px 60px #0003}.about::backdrop{background:#142f3b80}.about h2{margin:0 0 12px}.about p{color:var(--muted)}
@media(max-width:800px){main{padding:20px 16px}.site-header{padding:0 16px}.header-caption{display:none}.hero{grid-template-columns:1fr;padding:30px 24px;gap:24px}.feature-strip{grid-template-columns:1fr}.workspace{grid-template-columns:1fr;gap:12px}.sidebar{position:static;padding:14px}.sidebar nav{display:flex;flex-direction:row;overflow-x:auto;gap:4px}.sidebar nav button{min-width:max-content;padding:8px;min-height:44px}.sidebar #progress{margin-top:10px;padding-top:10px}#formview>section{padding:20px 16px}.report-section,.report-hero{padding:20px 16px}.university-controls{grid-template-columns:1fr}.site-footer{padding:16px;flex-wrap:wrap}.brand{font-size:24px}.header-action{padding:8px 10px}}@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}*{transition:none!important}}@media print{.site-header,.site-footer,.landing,.workspace,.report-jump,.about,.report-tools{display:none!important}body{background:white}main{padding:0;max-width:none}#report{display:block!important}.report-hero{background:white!important;color:var(--ink)!important}.report-hero .muted{color:var(--muted)!important}.report-section{box-shadow:none;border:0;padding:8px 0}.report-section table{display:table;overflow:visible}.report-grid{grid-template-columns:repeat(3,1fr)}.report-section .evidence-card{break-inside:avoid}}
'''
SHELL = '''<body data-view="landing"><header class="site-header"><div class="header-inner"><a class="brand" href="/" aria-label="mypathify home"><span class="brand-mark" aria-hidden="true"></span>mypathify</a><span class="header-caption">Discover · Explore · Plan</span><button id="aboutTop" class="header-action" type="button">About</button></div></header><main>
<section class="landing" id="landing" aria-labelledby="hero-title"><div class="hero"><div><p class="eyebrow">CAREER &amp; EDUCATION EXPLORATION</p><h1 id="hero-title">Your future.<br><span>Your pathway.</span></h1><p class="lede">Explore what you enjoy, how you approach problems and which study options could fit your interests. Plan your next step with confidence and curiosity.</p><button class="primary" id="begin" type="button" disabled>Start assessment &nbsp; →</button><p class="sub">Grades 9–10 · Career exploration · University planning</p></div><div class="journey"><p class="eyebrow">Your journey</p><h2>From curiosity to a plan.</h2><div class="journey-item"><span class="journey-index">01</span><div><strong>Discover yourself</strong><small>Activities, reasoning tasks and academic context</small></div></div><div class="journey-item"><span class="journey-index">02</span><div><strong>Explore possibilities</strong><small>15 career fields and subject combinations</small></div></div><div class="journey-item"><span class="journey-index">03</span><div><strong>Plan your next step</strong><small>University options and education costs</small></div></div></div></div><div class="feature-strip"><article class="feature"><small>Discover</small><h3>Interests &amp; skills</h3><p>Explore 15 competency areas and six activity preference dimensions.</p></article><article class="feature"><small>Explore</small><h3>Career &amp; subject choices</h3><p>Compare your chosen fields and explore possible subject combinations.</p></article><article class="feature"><small>Plan</small><h3>University &amp; EduFinance</h3><p>Browse selected UAE degrees and estimate future education costs.</p></article></div></section>
<div class="workspace"><aside class="sidebar" aria-label="Assessment navigation"><p class="eyebrow">Your assessment</p><nav id="nav" aria-label="Assessment sections"></nav><div id="progress"></div></aside><div class="workspace-main"><div id="error" role="alert"></div><div id="formview"></div><div class="actions" id="actions"></div></div></div><div id="report"></div><p id="loadError" role="alert"></p></main><footer class="site-footer"><span>mypathify · Discover. Explore. Plan.</span><button id="aboutFooter" type="button">About this assessment</button></footer><dialog class="about" id="about"><h2>About mypathify</h2><p>This is an early, supervised product showcase. The assessment is not yet validated for student guidance, career ranking or admissions decisions. Use sample responses for demonstrations.</p><p>University details are a saved starter catalogue. Confirm subject requirements and fees directly with the institution.</p><p>In this local showcase, responses are processed without saving them and analytics are disabled. Do not enter identifying details.</p><button id="closeAbout" type="button" class="primary">Close</button></dialog>'''

JS = r'''
function setView(view){document.body.dataset.view=view;window.scrollTo({top:0,behavior:'instant'});}
by('begin').onclick=()=>{go(0);};
for(const id of ['aboutTop','aboutFooter'])by(id).onclick=()=>by('about').showModal();
by('closeAbout').onclick=()=>by('about').close();
'''

def replace(source, old, new):
    if old not in source: raise RuntimeError('Interface version mismatch: '+old[:65])
    return source.replace(old,new,1)

def professional_html():
    h=v6.clean_html()
    h=replace(h,v6.NOTICE,'')
    start=h.index('<body>');end=h.index('<script>',start)
    h=h[:start]+SHELL+h[end:]
    h=replace(h,'</style>',CSS+'\n</style>')
    h=replace(h,"const stages=['Aspiration','Competencies','Interests','Academic readiness','Review & report'];","const stages=['Career interests','Reasoning tasks','Activity preferences','Academic readiness','Review & report'];")
    h=replace(h,'function go(i){step=i;page=0;render();window.scrollTo(0,0);}',"function go(i){setView('assessment');step=i;page=0;render();let heading=by('formview').querySelector('h2');heading.tabIndex=-1;heading.focus({preventScroll:true});}")
    h=replace(h,"let b=btn(s,()=>go(i),n);if(i===step)","let b=btn('',()=>go(i),n);el('span',String(i+1).padStart(2,'0'),b).className='step-num';el('span',s,b);if(i===step)")
    h=replace(h,"el('h2',stages[step],box);","el('p','STEP '+(step+1)+' OF '+stages.length,box).className='eyebrow';el('h2',stages[step],box);")
    h=replace(h,'Select a career ambition and up to three pathways you want to compare. Choices do not change underlying task evidence.','Choose a career you are curious about, or remain undecided. You may also select up to three other fields to explore.')
    h=replace(h,'Optional alternatives','Other fields to explore (optional)')
    h=replace(h,'Previous section','Back')
    h=replace(h,'Next section','Continue →')
    h=replace(h,'Clear all answers','Reset assessment')
    h=replace(h,'Generate my report','Generate my report →')
    h=replace(h,"'Not scored'","'Not assessed yet'")
    h=replace(h,"el('p','Exploratory evidence only. This assessment is not yet validated for student guidance or admission decisions.',hero)","el('p','Exploration report · not a validated career ranking or admission decision.',hero)")
    h=replace(h,"out.scrollIntoView({behavior:'smooth'});", """let jump=el('div',undefined,out);jump.className='report-jump';out.insertBefore(jump,hero.nextSibling);for(const [j,sec] of [...out.querySelectorAll('.report-section')].entries()){let title=sec.querySelector('h2').textContent.replace(/^\\d+ \\/ /,'');btn(title,()=>sec.scrollIntoView({behavior:'smooth',block:'start'}),jump);}setView('report');hero.querySelector('h2').tabIndex=-1;hero.querySelector('h2').focus({preventScroll:true});""")
    h=replace(h,"schema=await r.json();render();","schema=await r.json();render();by('begin').disabled=false;")
    h=replace(h,"}catch(e){by('error').textContent=e.message;}}start();","}catch(e){by('loadError').textContent=e.message;}}\n"+JS+"\nstart();")
    return h

class ProfessionalServer(v6.PreviewServer):
    def __init__(self,service,port):
        super().__init__(service,port)
        self.preview_html=professional_html()

def selftest(service,root):
    checks=[]
    def ck(n,v):
        if not v:raise AssertionError(n)
        checks.append(n)
    with ProfessionalServer(service,0) as s:
        t=threading.Thread(target=s.serve_forever,daemon=True);t.start()
        def req(method,path,p=None,h=None):
            c=http.client.HTTPConnection('127.0.0.1',s.server_port,timeout=5)
            try:
                c.request(method,path,None if p is None else json.dumps(p),h or {});r=c.getresponse();return r.status,r.read()
            finally:c.close()
        try:
            st,b=req('GET','/?utm_source=test');ck('home query',st==200)
            ck('landing and CTA',b'Your future.' in b and b'id="begin"' in b)
            ck('curriculum-neutral landing',b'CBSE' not in b.split(b'<script>',1)[0] and b'Career exploration' in b)
            ck('old top notice removed',v6.NOTICE.encode() not in b and b'Preview assessment' not in b)
            ck('no sample controls',b'Load fictional demo profile' not in b and b'function loadDemo' not in b)
            ck('separate about dialog',b'<dialog' in b and b'not yet validated for student guidance' in b)
            ck('responsive layout',b'@media(max-width:800px)' in b)
            st,b=req('GET','/api/schema');schema=json.loads(b);ck('schema',st==200 and len(schema['competency_items'])==90 and len(schema['interest_items'])==30)
            ck('schema no answers',b'correct_option_id' not in b)
            h={'Origin':'http://'+s.host,'X-Demo-Token':s.token,'Content-Type':'application/json'}
            st,b=req('POST','/api/evaluate',{},h);r=json.loads(b);ck('partial report',st==200 and len(r['pathway_evidence'])==15)
            ck('rank disabled',r['ranking_enabled'] is False)
            ck('analytics blocked',req('POST','/api/demo-event',{},h)[0]==403)
            ck('tracking override blocked',req('POST','/api/evaluate',{},dict(h,**{'X-Demo-Run':'x'}))[0]==403)
            ck('no live analytics',s.metrics.snapshot()['starts']==0)
            ck('private bank blocked',req('GET','/knowledge_base/assessment_bank_v1.json')[0]==404)
            ck('admin requires auth',req('GET','/admin')[0]==401)
            auth={'Authorization':'Basic '+base64.b64encode(('admin:'+s.password).encode()).decode()}
            ck('seeded admin retained',req('GET','/admin?mode=seeded',h=auth)[0]==200)
            ck('wrong origin blocked',req('POST','/api/evaluate',{},dict(h,Origin='http://other.test'))[0]==403)
            ck('rank override blocked',req('POST','/api/evaluate',{'ranking_enabled':True},h)[0]==400)
        finally:s.shutdown();t.join(timeout=5)
    out=root/'reports'/'assessment_demo_selftest_v8.json';out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({'checks_passed':len(checks),'checks':checks,'student_use_validated':False,'analytics_enabled':False},indent=2)+'\n',encoding='utf-8')
    print(f'{len(checks)} checks passed. Saved: {out}')

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=ROOT);p.add_argument('--port',type=int,default=8766);p.add_argument('--selftest',action='store_true');p.add_argument('--sample',action='store_true',help='Separate V5 labeled analytics demonstration')
    a=p.parse_args();service=v6.v5.v4.AssessmentBackend(a.root)
    if a.selftest:return selftest(service,a.root)
    cls=v6.v5.Server if a.sample else ProfessionalServer
    with cls(service,a.port) as s:
        print(f'mypathify V8: http://{s.host}/\nAdmin: http://{s.host}/admin?mode=seeded\nUsername: admin\nPassword: {s.password}\nCtrl+C to stop.',flush=True)
        try:s.serve_forever()
        except KeyboardInterrupt:pass
if __name__=='__main__':main()
