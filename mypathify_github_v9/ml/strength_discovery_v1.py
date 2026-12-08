"""mypathify internal research prototype. No real-student ranking or model training.
Run: python ml/strength_discovery_v1.py
Uses existing private banks and occupational blueprint. Writes aggregate test report.
"""
import argparse, hashlib, json, math
from pathlib import Path
from statistics import mean
import competency_scoring_v1 as competency
import interest_scoring_v1 as interest
import academic_readiness_v1 as academic

# Analyst-selected priorities for testing, NOT learned weights or eligibility criteria.
# Each pathway: primary competency contexts, secondary contexts, interests, subject contexts.
MAP = {
 'technology_ai_cs': ('computational logical analytical', 'numerical verbal detail', 'IR', 'mathematics computing english'),
 'engineering_robotics': ('mechanical scientific numerical', 'spatial logical analytical', 'RI', 'mathematics physics science computing'),
 'architecture': ('spatial creative numerical', 'mechanical analytical verbal', 'AR', 'mathematics arts physics science'),
 'medicine_dentistry': ('biological scientific social', 'analytical detail verbal', 'IS', 'biology chemistry science english'),
 'allied_health': ('biological social detail', 'scientific analytical verbal', 'SI', 'biology chemistry science english'),
 'finance': ('financial numerical analytical', 'detail logical business', 'CE', 'mathematics accountancy economics business'),
 'business': ('business financial social', 'verbal analytical creative', 'ES', 'business economics accountancy english'),
 'physical_sciences': ('numerical scientific logical', 'analytical computational detail', 'IR', 'mathematics physics chemistry science'),
 'life_sciences': ('biological scientific analytical', 'numerical detail environmental', 'IR', 'biology chemistry science mathematics'),
 'law_policy': ('verbal analytical social', 'logical detail business', 'ES', 'english social_science other_language'),
 'design_media': ('creative spatial verbal', 'computational analytical detail', 'AI', 'arts english computing'),
 'psychology_social': ('social verbal analytical', 'scientific logical numerical', 'SI', 'english social_science science mathematics'),
 'aviation_maritime': ('mechanical spatial detail', 'logical numerical analytical', 'RI', 'physics science mathematics english'),
 'education_communication': ('verbal social creative', 'analytical logical detail', 'SA', 'english other_language social_science'),
 'environment': ('environmental scientific biological', 'analytical numerical mechanical', 'IR', 'science biology chemistry mathematics social_science'),
}
LIMITATIONS=[
 'Research prototype only. No trained predictive model or validated suitability score.',
 'Pathway priorities are analyst-selected hypotheses informed by occupational context; they are not learned from student outcomes. O*NET importance is not a student threshold.',
 'Raw task scores, interest means and self-reported marks are kept separate. No comparison of uncalibrated competency scores across domains.',
 'Numerical ranking is available only inside synthetic tests using fictional common-scale values; no actual student ranking or suitability percentage is produced.',
 'Simulation uses 2:1 primary-to-secondary weights and an equal-weight sensitivity check, not estimated parameters. Close ranks are not evidence of distinct suitability.',
 'Missing finance and law occupation ratings, overlapping constructs, broad pathway grouping, draft spatial and creative tasks and local validation remain limitations.',
 'Academic subject contexts are exploratory, not CBSE or university admission rules. School and program requirements must be verified separately.',
 'Independent review, psychometric calibration, school approval, guardian authorization and student assent required before student pilot. Do not publish private banks.'
]

def load(root):
    root=Path(root)
    bp=root/'reports'/'competency_blueprint_v1.json'
    bank_path=root/'knowledge_base'/'assessment_bank_v1.json'
    b=json.loads(bp.read_text(encoding='utf-8-sig'))
    bank=json.loads(bank_path.read_text(encoding='utf-8-sig'))
    ib=json.loads((root/'knowledge_base'/'interest_bank_v1.json').read_text(encoding='utf-8-sig'))
    schema=json.loads((root/'knowledge_base'/'academic_readiness_schema_v1.json').read_text(encoding='utf-8-sig'))
    competency.validate_bank(bank); interest.validate_bank(ib)
    if bank['blueprint_sha256']!=hashlib.sha256(bp.read_bytes()).hexdigest():
        raise ValueError('Assessment bank and blueprint versions differ')
    if ib!=interest.make_bank() or schema!=academic.make_schema():
        raise ValueError('Interest bank or academic schema differs from expected version')
    if set(b['pathways'])!=set(MAP) or set(b['competencies'])!=set(competency.DOMAINS):
        raise ValueError('Unexpected pathway or competency identifiers')
    return b,bank,ib

def build_profiles(b):
    profiles={}
    for pid,(p,s,i,a) in MAP.items():
        primary=p.split(); secondary=s.split(); codes=list(i); subjects=a.split()
        if len(set(primary+secondary))!=6 or not set(primary+secondary)<=set(competency.DOMAINS):
            raise ValueError('Invalid priority mapping')
        if not set(codes)<=set(interest.DOMAINS) or not set(subjects)<=set(academic.SUBJECTS):
            raise ValueError('Unknown context')
        source=b['pathways'][pid]; evidence=source['competencies']
        if set(evidence)!=set(competency.DOMAINS): raise ValueError('Incomplete blueprint')
        for d, rows in evidence.items():
            if not rows: raise ValueError('Empty descriptor cell')
            for r in rows:
                v=r['median_importance']; n=r['occupations_rated']; c=r['coverage']
                if v is not None and (not 1<=v<=5 or n<3 or c<.75): raise ValueError('Invalid descriptor evidence')
        profiles[pid]={'name':source['name'],'primary':primary,'secondary':secondary,'interest_contexts':codes,'subject_contexts':subjects,
            'occupation_count':source['occupation_count'],'occupational_evidence':evidence}
    return profiles

def describe_draft(b,bank,ib,answers,interest_answers,academic_answers,human_reviews=None,aspiration=None):
    """Internal descriptive prototype; no ranks, no thresholds, no storage."""
    profiles=build_profiles(b)
    if aspiration is not None and (not isinstance(aspiration,str) or aspiration not in profiles): raise ValueError('Unknown aspiration')
    c=competency.score_draft(bank,answers,human_reviews)['domains']
    i=interest.score(ib,interest_answers)['domains']; a=academic.summarize(academic_answers)['subjects']
    pathways={}
    for pid,p in profiles.items():
        keys=p['primary']+p['secondary']
        pathways[pid]={'name':p['name'],'primary':p['primary'],'secondary':p['secondary'],
            'competency_evidence':{k:c[k] for k in keys},'interest_evidence':{k:i[k] for k in p['interest_contexts']},
            'academic_evidence':{k:a[k] for k in p['subject_contexts']},
            'unscored_or_partial_domains':[k for k in keys if c[k]['evidence_status']!='all_items_scored'],
            'occupational_context':{k:p['occupational_evidence'][k] for k in keys}}
    return {'status':'unvalidated_descriptive_evidence_only','ranking_status':'blocked_pending_calibration_and_validation',
            'competencies':c,'interests':i,'academics':a,'pathways':pathways,
            'aspiration_context':None if aspiration is None else {'pathway':aspiration,'name':profiles[aspiration]['name'],'interpretation':'Explore the listed evidence; no validated gap or suitability conclusion.'}}

def _synthetic_rank(profiles, fictional):
    """Private test helper ONLY. Values are invented common-scale signals, not raw scores."""
    if set(fictional)!=set(competency.DOMAINS) or any(type(x) not in (int,float) or not math.isfinite(x) or not 0<=x<=1 for x in fictional.values()):
        raise ValueError('Synthetic complete common-scale profile required')
    scores={}; alternate={}
    for pid,p in profiles.items():
        primary=[fictional[k] for k in p['primary']]; secondary=[fictional[k] for k in p['secondary']]
        scores[pid]=(2*sum(primary)+sum(secondary))/9
        alternate[pid]=mean(primary+secondary)
    def ordered(s):
        # Use groups so ties never imply a winner.
        groups={}
        for k,v in s.items(): groups.setdefault(round(v,8),[]).append(k)
        return [sorted(groups[k]) for k in sorted(groups,reverse=True)]
    r=ordered(scores); alt=ordered(alternate)
    return {'weighted_order_groups':r,'equal_weight_order_groups':alt,'top_group_stable':r[0]==alt[0]}

def selftest(b,bank,ib):
    profiles=build_profiles(b); checks=[]
    def check(label,condition):
        if not condition: raise AssertionError(label)
        checks.append(label)
    def rejects(label, fn):
        try: fn()
        except ValueError: checks.append(label);return
        raise AssertionError(label)
    check('all 15 pathways present',len(profiles)==15)
    check('all 225 source evidence cells retained',sum(len(p['occupational_evidence']) for p in profiles.values())==225)
    check('six priority contexts each',all(len(p['primary']+p['secondary'])==6 for p in profiles.values()))
    empty=describe_draft(b,bank,ib,{},{},{})
    check('empty responses remain missing',all(x['raw_points_earned'] is None for x in empty['competencies'].values()))
    check('all pathways returned even when missing',len(empty['pathways'])==15)
    check('empty ranking blocked',empty['ranking_status'].startswith('blocked'))
    answers={x['id']:x['correct_option_id'] for x in bank['items'] if x['type']=='single_choice'}
    ia={x['id']:4 for x in ib['items']}
    aa={'mathematics':{'status':'reported','band':'90_100'},'accountancy':{'status':'not_studied'},'science':{'status':'reported','band':'75_89'}}
    one=describe_draft(b,bank,ib,answers,ia,aa,aspiration='medicine_dentistry')
    two=describe_draft(b,bank,ib,answers,ia,aa,aspiration='finance')
    check('aspiration independence',one['pathways']==two['pathways'] and one['competencies']==two['competencies'])
    check('aspiration retained separately',one['aspiration_context']['pathway']=='medicine_dentistry')
    check('all objective answers correct',all(v['raw_points_earned']==6 for k,v in one['competencies'].items() if k!='creative'))
    check('creative not scored stays missing',one['competencies']['creative']['raw_points_earned'] is None)
    check('interest means preserved',all(v['observed_mean_1_to_5']==4 for v in one['interests'].values()))
    check('not studied is not zero',one['academics']['accountancy']['reported_range'] is None)
    check('integrated science not copied to biology',one['academics']['biology']['reported_range'] is None)
    check('no real ranking even with 84 correct',one['ranking_status'].startswith('blocked'))
    check('no answer keys returned','correct_option_id' not in json.dumps(one))
    rejects('unknown aspiration rejected',lambda:describe_draft(b,bank,ib,{},{},{},aspiration='unknown'))
    rejects('bad competency input rejected',lambda:describe_draft(b,bank,ib,{'fake':'A'},{},{}))
    rejects('bad interest input rejected',lambda:describe_draft(b,bank,ib,{}, {'R01':6},{}))
    rejects('bad academic input rejected',lambda:describe_draft(b,bank,ib,{},{},{'mathematics':{'status':'reported','band':'wrong'}}))
    flat=dict.fromkeys(competency.DOMAINS,.5)
    check('synthetic equal profile produces tie',len(_synthetic_rank(profiles,flat)['weighted_order_groups'][0])==15)
    rejects('incomplete synthetic profile rejected',lambda:_synthetic_rank(profiles,{'financial':1}))
    rejects('invalid synthetic value rejected',lambda:_synthetic_rank(profiles,dict(flat,financial=float('nan'))))
    scenarios={}
    for label, pid in [('finance_technology','finance'),('technology','technology_ai_cs'),('medicine','medicine_dentistry'),('creative_design','design_media')]:
        fictional=dict.fromkeys(competency.DOMAINS,.25)
        if label=='finance_technology': fictional.update(financial=.98,numerical=.93,analytical=.94,detail=.86,logical=.91,business=.82,computational=.88,verbal=.65)
        else:
            fictional.update({k:.95 for k in profiles[pid]['primary']});fictional.update({k:.75 for k in profiles[pid]['secondary']})
        result=_synthetic_rank(profiles,fictional)
        check('synthetic '+label+' expected top group',pid in result['weighted_order_groups'][0])
        scenarios[label]=result
    return {'status':'synthetic_strength_discovery_checks_passed','checks_passed':len(checks),'checks':checks,'pathways':len(profiles),'competency_cells':225,'synthetic_scenarios':scenarios,'student_data_used':False,'student_ranking_enabled':False,'expert_review_completed':False,'limitations':LIMITATIONS}

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);root=p.parse_args().root
    b,bank,ib=load(root); report=selftest(b,bank,ib)
    out=root/'reports'/'strength_discovery_selftest_v1.json';out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')
    print('Saved:',out);print(f"{report['checks_passed']} synthetic checks passed. Real student ranking disabled pending validation.")
if __name__=='__main__': main()
