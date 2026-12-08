"""mypathify draft scoring and expert-review pack; standard library only.
Run: python ml/competency_scoring_v1.py
Research development only. The CLI runs synthetic tests, never student data.
"""
import argparse
import collections
import hashlib
import html
import json
from pathlib import Path

RUBRIC_KEYS = ('relevance_and_feasibility', 'variety_and_development')
DOMAINS = ('numerical','logical','analytical','scientific','biological','mechanical','spatial','verbal','financial','business','computational','creative','social','detail','environmental')

def validate_bank(bank):
    if bank.get('version') != '1.0-draft' or bank.get('status') != 'private_expert_review_only':
        raise ValueError('Expected private 1.0-draft bank')
    items=bank['items']
    if len(items)!=90 or len({i['id'] for i in items})!=90 or len({i['prompt'] for i in items})!=90:
        raise ValueError('Unexpected bank size or duplicate item')
    if collections.Counter(i['competency'] for i in items)!=dict.fromkeys(DOMAINS,6):
        raise ValueError('Unexpected domain counts')
    for i in items:
        expected='human_rubric' if i['competency']=='creative' else 'single_choice'
        if i['type']!=expected: raise ValueError('Unexpected item type')
        if expected=='single_choice':
            ids=[o['id'] for o in i['options']]
            if len(ids)!=4 or set(ids)!=set('ABCD') or i['correct_option_id'] not in ids or i['max_points']!=1:
                raise ValueError('Invalid option key')
        elif i['max_points']!=4 or not all(k in i['rubric'] for k in RUBRIC_KEYS):
            raise ValueError('Invalid creative rubric')
    return {i['id']:i for i in items}

def score_draft(bank, responses, human_reviews=None):
    """Internal raw task counts, not a calibrated score or public API.
    responses: {item_id: option_id or creative text or None}.
    human_reviews: separate trusted reviewer mapping, not client-supplied.
    Never returns text, option keys, individual identifiers, or rankings.
    """
    items=validate_bank(bank)
    if not isinstance(responses,dict): raise ValueError('Responses must be a mapping')
    if human_reviews is None: human_reviews={}
    if not isinstance(human_reviews,dict): raise ValueError('Reviews must be a mapping')
    if set(responses)-set(items) or set(human_reviews)-set(items): raise ValueError('Unknown item ID')
    for k,v in human_reviews.items():
        if items[k]['type']!='human_rubric': raise ValueError('Only creative tasks accept reviewer scores')
        if not isinstance(responses.get(k),str) or not responses[k].strip(): raise ValueError('Review requires a nonblank response')
        if not isinstance(v,dict) or set(v)!=set(RUBRIC_KEYS) or any(type(x) is not int or not 0<=x<=2 for x in v.values()):
            raise ValueError('Each rubric dimension requires an integer 0–2')
    result={}
    for d in DOMAINS:
        result[d]={'items_total':6,'answered':0,'skipped_or_missing':0,'scored_items':0,'pending_human_review':0,'raw_points_earned':None,'raw_points_possible_scored':0,'raw_points_possible_all':24 if d=='creative' else 6}
        if d!='creative': result[d].update(correct=0,incorrect=0)
    for k,i in items.items():
        r=result[i['competency']]; v=responses.get(k)
        if v is None or isinstance(v,str) and not v.strip():
            r['skipped_or_missing']+=1; continue
        if not isinstance(v,str): raise ValueError('Responses must be strings or null')
        r['answered']+=1
        if i['type']=='human_rubric' and k not in human_reviews:
            r['pending_human_review']+=1; continue
        if i['type']=='single_choice':
            if v not in {o['id'] for o in i['options']}: raise ValueError('Invalid option ID')
            p=int(v==i['correct_option_id']); r['correct']+=p; r['incorrect']+=1-p
        else:
            p=sum(human_reviews[k].values())
        r['scored_items']+=1; r['raw_points_possible_scored']+=i['max_points']
        r['raw_points_earned']=(r['raw_points_earned'] or 0)+p
    for r in result.values():
        r['evidence_status']='not_scored' if r['scored_items']==0 else ('all_items_scored' if r['scored_items']==r['items_total'] else 'partial_items_scored')
        assert r['answered']+r['skipped_or_missing']==r['items_total']
        assert r['scored_items']+r['pending_human_review']==r['answered']
    return {'status':'draft_raw_task_evidence_only','bank_version':bank['version'],'domains':result,'limitations':['Not a normed or calibrated aptitude assessment.','Raw scores across different domains are not directly comparable.','No career rank, suitability threshold, probability, or overall score.','Human reviewer scores require independent agreement checks and access controls before any pilot.']}

def review_html(bank):
    e=lambda x: html.escape(str(x),quote=True)
    out=['<!doctype html><html lang="en"><meta charset="utf-8"><title>mypathify | private expert review</title><style>body{font:16px/1.55 system-ui,sans-serif;max-width:900px;margin:36px auto;padding:0 20px;color:#183044}h1,h2{color:#145e61}article{border:1px solid #bbcbd2;border-radius:8px;padding:16px;margin:12px 0;break-inside:avoid}small{color:#465965}textarea{width:96%;min-height:60px}button{padding:8px} @media print{button{display:none}body{margin:0}article{font-size:11pt}}</style><h1>mypathify — Private expert review</h1><p><strong>Draft 1.0 • Grade 9–10 • Not for student use</strong></p><p>Contains answer keys. Keep private. Obtain independent reviews from subject teachers and an assessment specialist. Review each item for construct alignment, unique correct answer, distractors, reading demand, accessibility, cultural fairness and intended difficulty. Record revisions and disagreements. Do not treat a completed checklist as evidence of psychometric validity.</p><p>Use the fields below to record review decisions; export the review JSON before closing the page. Nothing is sent over the network. Do not enter student information.</p><label>Reviewer role (no name needed) <input id="role" placeholder="e.g. mathematics teacher"></label><p><button onclick="saveReview()">Export review JSON</button></p>']
    for d in DOMAINS:
        out.append('<h2>'+e(d.replace('_',' ').title())+'</h2>')
        for i in bank['items']:
            if i['competency']!=d: continue
            out.append(f'<article data-id="{e(i["id"])}"><small>{e(i["id"])} • {e(i["intended_difficulty"])} • {e(i["type"])}</small><p><b>{e(i["prompt"])}</b></p>')
            if i['type']=='single_choice':
                out.append('<ol type="A">'+''.join('<li>'+e(o['text'])+'</li>' for o in i['options'])+'</ol>')
                out.append('<p><b>Draft key:</b> '+e(i['correct_option_id'])+' — '+e(i['explanation'])+'</p>')
            else:
                out.append('<p><b>Constraint:</b> '+e(i['constraint'])+'</p>')
                for k in RUBRIC_KEYS:
                    out.append('<p><b>'+e(k.replace('_',' '))+'</b><br>'+ '<br>'.join(e(n)+': '+e(s) for n,s in i['rubric'][k].items())+'</p>')
            out.append('<p><small>Target: '+e(i['task_blueprint'])+'</small></p>')
            for k,label in [('construct','Construct alignment'),('key','Key or rubric quality'),('language','Language and accessibility'),('fairness','Cultural fairness'),('difficulty','Intended difficulty')]:
                out.append(f'<label>{label} <select data-field="{k}"><option value="">Not reviewed</option><option>Accept</option><option>Revise</option><option>Reject</option></select></label> &nbsp; ')
            out.append('<p><label>Overall decision <select data-field="decision"><option value="">Not reviewed</option><option>Accept for next review stage</option><option>Revise</option><option>Reject</option></select></label></p><label>Notes and proposed edits<textarea data-field="notes"></textarea></label></article>')
    out.append('<button onclick="saveReview()">Export review JSON</button><script>function saveReview(){const items=[...document.querySelectorAll("article")].map(a=>({id:a.dataset.id,...Object.fromEntries([...a.querySelectorAll("[data-field]")].map(x=>[x.dataset.field,x.value]))}));const data={bank_version:"1.0-draft",reviewer_role:document.getElementById("role").value,items};const u=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=u;a.download="mypathify_expert_review_v1.json";a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);}</script></html>')
    return '\n'.join(out)

def self_test(bank):
    items=validate_bank(bank); obj={k:i for k,i in items.items() if i['type']=='single_choice'}; creative=[k for k in items if items[k]['type']=='human_rubric']; checks=[]
    def check(name,condition):
        if not condition: raise AssertionError(name)
        checks.append(name)
    def reject(name,fn):
        try: fn()
        except ValueError: checks.append(name)
        else: raise AssertionError(name)
    empty=score_draft(bank,{})['domains']; check('empty means missing not zero',all(v['raw_points_earned'] is None and v['skipped_or_missing']==6 for v in empty.values()))
    full=score_draft(bank,{k:i['correct_option_id'] for k,i in obj.items()})['domains'];check('all correct across 14 objective domains',all(full[d]['correct']==6 for d in DOMAINS if d!='creative'))
    wrong=score_draft(bank,{k:next(o['id'] for o in i['options'] if o['id']!=i['correct_option_id']) for k,i in obj.items()})['domains'];check('all incorrect distinct from missing',all(wrong[d]['raw_points_earned']==0 and wrong[d]['incorrect']==6 for d in DOMAINS if d!='creative'))
    k=next(iter(obj));i=obj[k]; d=i['competency']; partial=score_draft(bank,{k:i['correct_option_id']})['domains'][d];check('partial response denominator',partial['raw_points_possible_scored']==1 and partial['raw_points_possible_all']==6 and partial['skipped_or_missing']==5)
    c=creative[0]; pending=score_draft(bank,{c:'Synthetic response'})['domains']['creative'];check('creative pending not zero',pending['pending_human_review']==1 and pending['raw_points_earned'] is None)
    reviewed=score_draft(bank,{c:'Synthetic response'},{c:dict.fromkeys(RUBRIC_KEYS,2)})['domains']['creative'];check('creative 4-point rubric',reviewed['raw_points_earned']==4 and reviewed['raw_points_possible_scored']==4)
    zero=score_draft(bank,{c:'Synthetic response'},{c:dict.fromkeys(RUBRIC_KEYS,0)})['domains']['creative'];check('reviewed zero distinct from pending',zero['raw_points_earned']==0 and zero['pending_human_review']==0)
    reject('unknown item rejected',lambda:score_draft(bank,{'bad':'A'}));reject('invalid option rejected',lambda:score_draft(bank,{k:'Z'}));reject('review without response rejected',lambda:score_draft(bank,{}, {c:dict.fromkeys(RUBRIC_KEYS,2)}));reject('invalid rubric score rejected',lambda:score_draft(bank,{c:'Synthetic'},{c:dict.fromkeys(RUBRIC_KEYS,3)}));reject('objective reviewer override rejected',lambda:score_draft(bank,{k:'A'},{k:dict.fromkeys(RUBRIC_KEYS,2)}));reject('boolean rubric score rejected',lambda:score_draft(bank,{c:'Synthetic'},{c:dict.fromkeys(RUBRIC_KEYS,True)}))
    return checks

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);a=p.parse_args();root=a.root
    path=root/'knowledge_base'/'assessment_bank_v1.json';bank=json.loads(path.read_text(encoding='utf-8-sig'));checks=self_test(bank)
    review=root/'docs'/'private_assessment_review_v1.html';review.parent.mkdir(parents=True,exist_ok=True); content=review_html(bank)
    if review.exists() and review.read_text(encoding='utf-8')!=content: raise SystemExit('Existing review HTML differs; back it up before rerunning.')
    review.write_text(content,encoding='utf-8')
    report={'status':'synthetic_scoring_checks_passed','bank_version':bank['version'],'bank_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'checks_passed':len(checks),'checks':checks,'domains':len(DOMAINS),'student_data_used':False,'expert_review_completed':False,'review_file':'docs/private_assessment_review_v1.html','limitations':['Software checks only; no psychometric validity or student ranking established.','Expert review file contains private answer keys. Keep outside public frontend.','CLI is not a student assessment or authenticated reviewer service.']}
    out=root/'reports'/'competency_scoring_selftest_v1.json';out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(f'PASS: {len(checks)} synthetic scoring checks.');print('Private review: ',review);print('Aggregate self-test report: ',out)
if __name__=='__main__':main()
