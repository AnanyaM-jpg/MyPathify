import base64, io, json, re
from cloud_app import create_app
password='test-only-long-random-password'
origin='https://demo.example.test'
app=create_app(password,origin)
auth='Basic '+base64.b64encode(('viewer:'+password).encode()).decode()
count=0

def req(path='/',method='GET',body=None,authorized=True,extra=None):
    raw=json.dumps(body).encode() if body is not None else b''
    env={'PATH_INFO':path,'REQUEST_METHOD':method,'HTTP_HOST':'demo.example.test','wsgi.input':io.BytesIO(raw),'CONTENT_LENGTH':str(len(raw)),'CONTENT_TYPE':'application/json'}
    if authorized: env['HTTP_AUTHORIZATION']=auth
    env.update(extra or {})
    out=[]
    data=b''.join(app(env,lambda s,h:out.append((s,h))))
    return int(out[0][0].split()[0]),data,dict(out[0][1])

def ck(label,condition):
    global count
    if not condition: raise AssertionError(label)
    count+=1

ck('health',req('/healthz',authorized=False)[0]==200)
ck('login required',req(authorized=False)[0]==401)
ck('wrong password',req(extra={'HTTP_AUTHORIZATION':'Basic eA=='})[0]==401)
ck('schema protected',req('/api/schema',authorized=False)[0]==401)
status,page,headers=req();ck('V8 loads',status==200 and b'Your future.' in page and b'08 / EduFinance' in page)
ck('hosted privacy wording',b'Hosting infrastructure may retain operational logs' in page)
ck('no caching',headers['Cache-Control']=='no-store')
token=re.search(rb"const token='([a-f0-9]{64})'",page).group(1).decode()
status,raw,_=req('/api/schema');schema=json.loads(raw)
ck('schema',status==200 and len(schema['competency_items'])==90 and len(schema['interest_items'])==30)
ck('no answer keys',b'correct_option_id' not in raw)
h={'HTTP_ORIGIN':origin,'HTTP_X_DEMO_TOKEN':token}
status,raw,_=req('/api/evaluate','POST',{},extra=h);r=json.loads(raw)
ck('report',status==200 and len(r['pathway_evidence'])==15 and not r['ranking_enabled'])
ck('no admission decision',not r['admission_eligibility_enabled'])
ck('POST auth',req('/api/evaluate','POST',{},False,h)[0]==401)
ck('wrong origin',req('/api/evaluate','POST',{},extra=dict(h,HTTP_ORIGIN='https://wrong.test'))[0]==403)
ck('missing token',req('/api/evaluate','POST',{},extra={'HTTP_ORIGIN':origin})[0]==403)
ck('wrong host',req(extra={'HTTP_HOST':'wrong.test'})[0]==403)
ck('private data blocked',req('/knowledge_base/assessment_bank_v1.json')[0]==404)
ck('admin disabled',req('/admin')[0]==404)
ck('analytics disabled',req('/api/demo-event','POST',{},extra=h)[0]==404)
ck('tracking rejected',req('/api/evaluate','POST',{},extra=dict(h,HTTP_X_DEMO_RUN='x'))[0]==403)
ck('rank override rejected',req('/api/evaluate','POST',{'ranking_enabled':True},extra=h)[0]==400)
ck('size limit',req('/api/evaluate','POST',{},extra=dict(h,CONTENT_LENGTH='65537'))[0]==413)
ck('invalid content type',req('/api/evaluate','POST',{},extra=dict(h,CONTENT_TYPE='text/plain'))[0]==415)
ck('finance inputs rejected',req('/api/evaluate','POST',{'savings':100},extra=h)[0]==400)
try: create_app('',origin)
except RuntimeError: ck('fail closed',True)
else: ck('fail closed',False)
print(f'{count} cloud application checks passed.')
