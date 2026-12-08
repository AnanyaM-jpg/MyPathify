"""mypathify internal assessment orchestration, standard library only.
Install in backend/; run python backend/unified_assessment_v1.py.
No HTTP server, storage of responses, student use, or real career ranking.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'ml'))
import strength_discovery_v1 as strength
import aspiration_gap_v1 as gap
import subject_mapping_v1 as subjects

VERSION = '1.0-draft'
NOTICE = 'Internal research demonstration only. Not validated for student use. No career ranking or admission decision.'
FIELDS = {'competency_answers', 'interest_answers', 'academic_answers', 'aspiration', 'alternatives'}

class AssessmentBackend:
    """In-process service. Call only from a trusted internal development environment."""
    def __init__(self, root):
        self.b, self.bank, self.ib = strength.load(root)
        self.catalog = subjects.make_catalog(self.b)
        self.profiles = strength.build_profiles(self.b)

    def form_schema(self):
        # Explicit allowlist: never expose private bank or rubric keys.
        items = []
        for i in self.bank['items']:
            item = {k:i[k] for k in ('id','type','prompt')}
            if i['type'] == 'single_choice':
                item['options'] = [{'id':o['id'],'text':o['text']} for o in i['options']]
            else:
                item['constraint'] = i['constraint']
            items.append(item)
        return {'version':VERSION, 'notice':NOTICE, 'scope':'CBSE UAE grade 9–10 internal demo',
                'competency_items':items,
                'interest_items':[{'id':i['id'],'prompt':i['prompt']} for i in self.ib['items']],
                'interest_scale':dict(self.ib['scale']),
                'academic_schema':strength.academic.make_schema(),
                'pathways':[{'id':k,'name':p['name']} for k,p in self.profiles.items()],
                'skip_allowed':True,'max_alternatives':3}

    def evaluate(self, payload):
        if not isinstance(payload,dict) or set(payload)-FIELDS:
            raise ValueError('Unknown input field; only assessment inputs are accepted')
        a=payload.get('competency_answers',{}); i=payload.get('interest_answers',{}); ac=payload.get('academic_answers',{})
        aspiration=payload.get('aspiration'); alternatives=payload.get('alternatives',[])
        if not all(isinstance(x,dict) for x in (a,i,ac)):
            raise ValueError('Answer groups must be dictionaries')
        if any(isinstance(v,str) and len(v)>2000 for v in a.values()):
            raise ValueError('Response exceeds internal demo length limit')
        # No human score override accepted from assessment input.
        comparison=gap.explore(self.b,self.bank,self.ib,a,i,ac,aspiration=aspiration,alternatives=alternatives)
        evidence=strength.describe_draft(self.b,self.bank,self.ib,a,i,ac,aspiration=aspiration)
        selected=([aspiration] if aspiration is not None else [])+list(alternatives)
        plans=subjects.explore_subjects(self.catalog,selected)
        # All paths remain in catalogue order, not score order.
        pathway_evidence=[{'pathway_id':k,**gap._context(evidence['pathways'][k])} for k in self.profiles]
        return {'version':VERSION,'notice':NOTICE,'status':'internal_descriptive_report',
                'ranking_enabled':False,'admission_eligibility_enabled':False,
                'assessment':{'competencies':evidence['competencies'],'interests':evidence['interests'],'academics':evidence['academics']},
                'pathway_evidence':pathway_evidence,'aspiration_exploration':comparison,
                'subject_exploration':plans,'subject_labels':{k:v['name'] for k,v in self.catalog['subjects'].items()},
                'next_steps':['Review draft evidence with a qualified counsellor after validation.',
                              'Confirm subject availability and approved combinations with the school.',
                              'Verify specific degree prerequisites and intake requirements.'],
                'limitations':['No cross-domain comparison of raw task scores.','Creative tasks remain pending human review.','No student data persistence in this module.','School availability and admission eligibility are not verified.','University Explorer and EduFinance are not connected.']}


def selftest(service):
    checks=[]
    def check(name, condition):
        if not condition: raise AssertionError(name)
        checks.append(name)
    def rejects(name,p):
        try: service.evaluate(p)
        except (ValueError,TypeError): checks.append(name)
        else: raise AssertionError(name)
    def keys(x):
        if isinstance(x,dict):
            for k,v in x.items(): yield k; yield from keys(v)
        elif isinstance(x,list):
            for v in x: yield from keys(v)
    schema=service.form_schema(); empty=service.evaluate({})
    forbidden={'correct_option_id','explanation','rubric','human_reviews','weighted_order_groups','equal_weight_order_groups'}
    check('90 competency items',len(schema['competency_items'])==90)
    check('30 interest items',len(schema['interest_items'])==30)
    check('13 academic subjects',len(schema['academic_schema']['subjects'])==13)
    check('15 pathway choices',len(schema['pathways'])==15)
    check('no answer keys in form',not forbidden.intersection(keys(schema)))
    check('all paths present even with no responses',len(empty['pathway_evidence'])==15)
    check('empty competency missing not zero',empty['assessment']['competencies']['numerical']['raw_points_earned'] is None)
    check('empty interests missing',empty['assessment']['interests']['R']['observed_mean_1_to_5'] is None)
    check('empty academics missing',empty['assessment']['academics']['mathematics']['status']=='not_answered')
    check('undecided has no subject selection',empty['subject_exploration']['pathways']==[])
    check('no real ranking',empty['ranking_enabled'] is False)
    check('no admission decision',empty['admission_eligibility_enabled'] is False)
    correct={x['id']:x['correct_option_id'] for x in service.bank['items'] if x['type']=='single_choice'}
    creative=next(x['id'] for x in service.bank['items'] if x['type']=='human_rubric')
    sentinel='FICTIONAL_PRIVATE_RESPONSE_123'
    full={'competency_answers':{**correct,creative:sentinel},'interest_answers':{x['id']:4 for x in service.ib['items']},'academic_answers':{'mathematics':{'status':'reported','band':'90_100'},'accountancy':{'status':'not_studied'}},'aspiration':'medicine_dentistry','alternatives':['finance','technology_ai_cs']}
    report=service.evaluate(full)
    check('all objective tasks scored',sum(v['scored_items'] for v in report['assessment']['competencies'].values())==84)
    check('creative response pending',report['assessment']['competencies']['creative']['pending_human_review']==1)
    check('raw creative text not returned',sentinel not in json.dumps(report))
    check('interest means preserved',all(v['observed_mean_1_to_5']==4 for v in report['assessment']['interests'].values()))
    check('academic band preserved',report['assessment']['academics']['mathematics']['reported_range']==[90,100])
    check('not studied stays distinct',report['assessment']['academics']['accountancy']['reported_range'] is None)
    check('explicit pathway order',[p['pathway_id'] for p in report['subject_exploration']['pathways']]==['medicine_dentistry','finance','technology_ai_cs'])
    check('six draft subject bundles',sum(len(p['bundles']) for p in report['subject_exploration']['pathways'])==6)
    check('school status unknown',all(b['school_status']=='needs_confirmation' for p in report['subject_exploration']['pathways'] for b in p['bundles']))
    check('admission status not evaluated',all(b['admission_status']=='not_evaluated' for p in report['subject_exploration']['pathways'] for b in p['bundles']))
    other=service.evaluate({**full,'aspiration':'design_media'})
    check('aspiration cannot alter evidence',other['pathway_evidence']==report['pathway_evidence'])
    check('no keys in output',not forbidden.intersection(keys(report)))
    check('full responses cannot enable ranking',report['ranking_enabled'] is False and report['aspiration_exploration']['ranking_status']=='blocked_pending_calibration_and_validation')
    rejects('identity fields rejected',{'name':'fictional'})
    rejects('human score override rejected',{'human_reviews':{creative:{}}})
    rejects('rank override rejected',{'ranking_enabled':True})
    rejects('unknown option rejected',{'competency_answers':{next(iter(correct)):'Z'}})
    rejects('invalid interest rejected',{'interest_answers':{service.ib['items'][0]['id']:6}})
    rejects('invalid academic band rejected',{'academic_answers':{'mathematics':{'status':'reported','band':'1000'}}})
    rejects('unknown aspiration rejected',{'aspiration':'unknown'})
    rejects('duplicate alternatives rejected',{'alternatives':['finance','finance']})
    rejects('oversized creative input rejected',{'competency_answers':{creative:'x'*2001}})
    rejects('non-dictionary answers rejected',{'interest_answers':[]})
    return {'status':'synthetic_unified_backend_checks_passed','checks_passed':len(checks),'checks':checks,'version':VERSION,
            'modules_integrated':6,'pathways':15,'student_data_used':False,'student_ranking_enabled':False,
            'expert_review_completed':False,'http_server_created':False,'response_persistence':False,
            'limitations':report['limitations']+[NOTICE]}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--root',type=Path,default=ROOT);args=parser.parse_args()
    service=AssessmentBackend(args.root); result=selftest(service)
    out=args.root/'reports'/'unified_assessment_selftest_v1.json';out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(f"{result['checks_passed']} synthetic integration checks passed. Not validated for student use.")
    print('Saved:',out)
if __name__=='__main__':main()
