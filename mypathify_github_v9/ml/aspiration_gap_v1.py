"""mypathify internal aspiration exploration; no student ranking or storage.
Run: python ml/aspiration_gap_v1.py
"""
import argparse
import json
from pathlib import Path
import strength_discovery_v1 as strength

LIMITATIONS = [
    'Internal research prototype: no validated strength gap, career suitability, or eligibility determination.',
    'All student evidence is descriptive; scores across domains are not calibrated or compared.',
    'Practice topics are analyst-selected context, not mandatory prerequisites. Interest does not determine ability.',
    'Alternative pathways are explicitly selected for comparison, never inferred to be better from draft student scores.',
    'Synthetic rank comparison uses fictional common-scale signals and two provisional weight schemes only.',
    'Independent expert review, local calibration, school approval, guardian authorization and student assent remain pending.'
]


def _context(p):
    """Allowlist output; do not expose answers, keys, or raw free text."""
    domains = []
    for k in p['primary'] + p['secondary']:
        r = p['competency_evidence'][k]
        domains.append({'domain': k, 'context': 'primary' if k in p['primary'] else 'secondary',
                        'observed_points': r['raw_points_earned'],
                        'possible_points_scored': r['raw_points_possible_scored'],
                        'items_scored': r['scored_items'], 'items_total': r['items_total'],
                        'missing_items': r['skipped_or_missing'],
                        'pending_human_review': r['pending_human_review'],
                        'status': r['evidence_status'],
                        'interpretation': ('Complete draft task evidence; discuss learning experiences, not aptitude.'
                           if r['evidence_status'] == 'all_items_scored' else
                           'Evidence incomplete; offer an opportunity to finish or review, not a negative conclusion.')})
    interests = [{'domain': k, 'answered': r['answered'], 'status': r['status'],
                  'observed_mean_1_to_5': r['observed_mean_1_to_5']} for k,r in p['interest_evidence'].items()]
    subjects = [{'subject_id': k, 'status': r['status'], 'reported_range': r['reported_range']}
                for k,r in p['academic_evidence'].items()]
    return {'name': p['name'], 'competency_contexts': domains, 'interest_contexts': interests,
            'academic_contexts': subjects, 'discussion_prompts': [
                'Which activities in this field have you actually tried?',
                'Which topics would you like to practise or learn more about?',
                'Discuss subject options with a counsellor and verify specific admission requirements.']}


def explore(b, bank, ib, answers, interest_answers, academic_answers, *, aspiration=None,
            alternatives=(), human_reviews=None):
    """Compare a declared pathway and up to three explicitly selected alternatives."""
    if not isinstance(alternatives, (list, tuple)) or len(alternatives) > 3:
        raise ValueError('Choose up to three alternative pathway IDs')
    if any(not isinstance(k, str) or k not in strength.MAP for k in alternatives):
        raise ValueError('Unknown alternative pathway')
    if len(set(alternatives)) != len(alternatives) or aspiration in alternatives:
        raise ValueError('Alternatives must be distinct and not repeat aspiration')
    d = strength.describe_draft(b,bank,ib,answers,interest_answers,academic_answers,
                                human_reviews=human_reviews,aspiration=aspiration)
    paths = d['pathways']
    return {'status': 'internal_descriptive_aspiration_exploration_only',
            'ranking_status': d['ranking_status'], 'gap_status': 'not_estimated_pending_validation',
            'aspiration': None if aspiration is None else {'pathway_id':aspiration, **_context(paths[aspiration])},
            'alternatives': [{'pathway_id':k, **_context(paths[k])} for k in alternatives],
            'alternative_selection': 'explicit_choice_not_algorithmic_recommendation',
            'limitations': LIMITATIONS}


def _compare_fictional(profiles, fictional, aspiration):
    """Synthetic tests only; use no student responses or self-reported scores."""
    if not isinstance(aspiration, str) or aspiration not in profiles:
        raise ValueError('Unknown aspiration')
    r = strength._synthetic_rank(profiles,fictional)
    w,e = r['weighted_order_groups'],r['equal_weight_order_groups']
    def group_rank(groups):
        return 1 + sum(len(g) for g in groups[:next(i for i,g in enumerate(groups) if aspiration in g)])
    return {'aspiration':aspiration,'weighted_top_group':w[0],'equal_top_group':e[0],
            'weighted_aspiration_rank':group_rank(w),'equal_aspiration_rank':group_rank(e),
            'top_group_stable':r['top_group_stable'],
            'interpretation': ('in_top_group_under_both_schemes' if aspiration in w[0] and aspiration in e[0]
             else 'top_group_membership_sensitive' if (aspiration in w[0]) != (aspiration in e[0])
             else 'outside_top_group_under_both_schemes'),
            'status':'fictional_simulation_only'}


def selftest(b, bank, ib):
    checks=[]
    def check(name, ok):
        if not ok: raise AssertionError(name)
        checks.append(name)
    def reject(name, fn):
        try: fn()
        except ValueError: checks.append(name); return
        raise AssertionError(name)
    def run(**kw): return explore(b,bank,ib,kw.pop('answers',{}),kw.pop('interest_answers',{}),kw.pop('academic_answers',{}),**kw)
    empty=run()
    check('undecided aspiration supported',empty['aspiration'] is None)
    check('no automatic alternatives',empty['alternatives']==[])
    check('no validated gap',empty['gap_status']=='not_estimated_pending_validation')
    check('no rank on empty input',empty['ranking_status'].startswith('blocked'))
    m=run(aspiration='medicine_dentistry',alternatives=['finance','technology_ai_cs'])
    check('declared aspiration retained',m['aspiration']['pathway_id']=='medicine_dentistry')
    check('alternatives remain in explicit order',[p['pathway_id'] for p in m['alternatives']]==['finance','technology_ai_cs'])
    check('missing task evidence not zero',all(x['observed_points'] is None for x in m['aspiration']['competency_contexts']))
    check('all six contexts retained',len(m['aspiration']['competency_contexts'])==6)
    check('interest missing not zero',all(x['observed_mean_1_to_5'] is None for x in m['aspiration']['interest_contexts']))
    first=next(x for x in bank['items'] if x['competency']=='biological')
    wrong=next(o['id'] for o in first['options'] if o['id']!=first['correct_option_id'])
    n=run(aspiration='medicine_dentistry',answers={first['id']:wrong},academic_answers={'science':{'status':'reported','band':'75_89'},'biology':{'status':'not_studied'}})
    bio=next(x for x in n['aspiration']['competency_contexts'] if x['domain']=='biological')
    check('incorrect is distinct from missing',bio['observed_points']==0 and bio['items_scored']==1 and bio['missing_items']==5)
    check('incomplete evidence not a career rejection',bio['status']=='partial_items_scored' and n['ranking_status'].startswith('blocked'))
    check('not studied not a low mark',next(x for x in n['aspiration']['academic_contexts'] if x['subject_id']=='biology')['reported_range'] is None)
    check('science band retained separately',next(x for x in n['aspiration']['academic_contexts'] if x['subject_id']=='science')['reported_range']==[75,89])
    creative=next(x for x in bank['items'] if x['type']=='human_rubric')
    q=run(aspiration='design_media',answers={creative['id']:'fictional sample'})
    cr=next(x for x in q['aspiration']['competency_contexts'] if x['domain']=='creative')
    check('creative review pending',cr['pending_human_review']==1 and cr['observed_points'] is None)
    check('no raw text or keys returned','fictional sample' not in json.dumps(q) and 'correct_option_id' not in json.dumps(q))
    same=run(aspiration='finance',alternatives=['medicine_dentistry'])
    check('aspiration selection does not alter pathway evidence',same['alternatives'][0]==m['aspiration'] and same['aspiration']==m['alternatives'][0])
    reject('unknown aspiration rejected',lambda:run(aspiration='unknown'))
    reject('unknown alternative rejected',lambda:run(alternatives=['unknown']))
    reject('duplicate alternative rejected',lambda:run(alternatives=['finance','finance']))
    reject('aspiration repeated rejected',lambda:run(aspiration='finance',alternatives=['finance']))
    reject('too many alternatives rejected',lambda:run(alternatives=['finance','architecture','business','environment']))
    profiles=strength.build_profiles(b)
    fictional=dict.fromkeys(strength.competency.DOMAINS,.25)
    fictional.update(financial=.98,numerical=.93,analytical=.94,detail=.86,logical=.91,business=.82,computational=.88,verbal=.65)
    fm=_compare_fictional(profiles,fictional,'medicine_dentistry')
    ff=_compare_fictional(profiles,fictional,'finance')
    check('synthetic aspiration contrast retained',fm['weighted_aspiration_rank']==14 and fm['weighted_top_group']==['finance'])
    check('synthetic aspiration independent top group',fm['weighted_top_group']==ff['weighted_top_group'] and fm['equal_top_group']==ff['equal_top_group'])
    med=dict.fromkeys(strength.competency.DOMAINS,.25)
    med.update({k:.95 for k in profiles['medicine_dentistry']['primary']});med.update({k:.75 for k in profiles['medicine_dentistry']['secondary']})
    mm=_compare_fictional(profiles,med,'medicine_dentistry')
    check('weight sensitivity and ties retained',not mm['top_group_stable'] and set(mm['equal_top_group'])=={'allied_health','medicine_dentistry'})
    flat=_compare_fictional(profiles,dict.fromkeys(strength.competency.DOMAINS,.5),'medicine_dentistry')
    check('all equal synthetic signals produce 15-way tie',len(flat['weighted_top_group'])==15 and flat['weighted_aspiration_rank']==1)
    return {'status':'synthetic_aspiration_exploration_checks_passed','checks_passed':len(checks),'checks':checks,
            'synthetic_scenarios':{'finance_profile_medicine_aspiration':fm,'finance_profile_finance_aspiration':ff,'medicine_profile':mm},
            'student_data_used':False,'student_ranking_enabled':False,'expert_review_completed':False,'limitations':LIMITATIONS}


def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);root=p.parse_args().root
    report=selftest(*strength.load(root));out=root/'reports'/'aspiration_gap_selftest_v1.json'
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')
    print('Saved:',out);print(f"{report['checks_passed']} synthetic software checks passed. No real student ranking or gap estimate.")

if __name__=='__main__':main()
