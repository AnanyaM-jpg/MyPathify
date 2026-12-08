"""mypathify CBSE subject exploration, internal research draft.
Run: python ml/subject_mapping_v1.py. No student data is saved.
"""
import argparse, json
from pathlib import Path
import strength_discovery_v1 as strength
import aspiration_gap_v1 as gap

SOURCE = {'session':'2026-27','checked_on':'2026-12-08',
 'curriculum':'https://cbseacademic.nic.in/curriculum_2027.html',
 'scheme':'https://cbseacademic.nic.in/web_material/CurriculumMain27/SecPart2/Curriculum_SecP2_2026-27.pdf',
 'scheme_reference':'Sections 3 and 3.1, PDF pages 8–9; subject tables pp. 10–13',
 'skills':'https://cbseacademic.nic.in/skill-education-curriculum.html'}
# Stable internal IDs; codes omitted deliberately (Applied Mathematics discrepancy in source).
LANG = {'english_core':'English Core','english_elective':'English Elective','hindi_core':'Hindi Core','hindi_elective':'Hindi Elective'}
A = {'mathematics':'Mathematics','applied_math':'Applied Mathematics','physics':'Physics','chemistry':'Chemistry','biology':'Biology','biotechnology':'Biotechnology','cs':'Computer Science','ip':'Informatics Practices','accountancy':'Accountancy','economics':'Economics','business_studies':'Business Studies','entrepreneurship':'Entrepreneurship','history':'History','political_science':'Political Science','geography':'Geography','psychology':'Psychology','sociology':'Sociology','legal_studies':'Legal Studies','engineering_graphics':'Engineering Graphics','painting':'Painting','commercial_art':'Applied/Commercial Art','physical_education':'Physical Education','home_science':'Home Science'}
S = {'it':'Information Technology','ai':'Artificial Intelligence','data_science':'Data Science','business_admin':'Business Administration','design':'Design','multimedia':'Multi-media','mass_media':'Mass Media Studies','agriculture':'Agriculture','financial_markets':'Financial Markets Management','health_care':'Health Care','tourism':'Tourism'}
SUBJECTS={k:{'name':v,'group':g} for g,d in [('L',LANG),('A',A),('S',S)] for k,v in d.items()}
CONFLICTS=[('english_core','english_elective'),('hindi_core','hindi_elective'),('mathematics','applied_math'),('cs','ip','it'),('business_studies','business_admin'),('painting','commercial_art')]
# Illustrative 5-subject bundles; all are independently selected for discussion.
# Stream names are familiar labels, not board classifications or admission rules.
MAP={
 'technology_ai_cs': [('PCM + Computer Science','physics chemistry cs mathematics'),('PCM + Data Science','physics chemistry data_science mathematics')],
 'engineering_robotics':[('PCM + Engineering Graphics','physics chemistry engineering_graphics mathematics'),('PCM + Computer Science','physics chemistry cs mathematics')],
 'architecture':[('PCM + Engineering Graphics','physics chemistry engineering_graphics mathematics'),('PCM + Design','physics chemistry design mathematics')],
 'medicine_dentistry':[('PCB + Psychology','physics chemistry psychology biology'),('PCB + Mathematics (PCMB)','physics chemistry mathematics biology')],
 'allied_health':[('PCB + Psychology','physics chemistry psychology biology'),('PCB + Health Care','physics chemistry health_care biology')],
 'finance':[('Commerce + Mathematics','accountancy business_studies economics mathematics'),('Commerce + Applied Mathematics','accountancy business_studies economics applied_math')],
 'business':[('Commerce + Entrepreneurship','accountancy business_studies entrepreneurship economics'),('Commerce + Business Administration','accountancy business_admin entrepreneurship economics')],
 'physical_sciences':[('PCM + Computer Science','physics chemistry cs mathematics'),('PCMB','physics chemistry biology mathematics')],
 'life_sciences':[('PCB + Biotechnology','physics chemistry biotechnology biology'),('PCMB','physics chemistry mathematics biology')],
 'law_policy':[('Humanities + Legal Studies','history political_science legal_studies economics'),('Commerce + Legal Studies','accountancy business_studies legal_studies economics')],
 'design_media':[('Humanities + Design','psychology design economics commercial_art'),('Humanities + Multimedia','history multimedia psychology commercial_art')],
 'psychology_social':[('Humanities + Psychology','history sociology political_science psychology'),('Science + Psychology','physics chemistry biology psychology')],
 'aviation_maritime':[('PCM + Geography','physics chemistry geography mathematics'),('PCM + Computer Science','physics chemistry cs mathematics')],
 'education_communication':[('Humanities + Psychology','history psychology sociology political_science'),('Humanities + Mass Media','history mass_media psychology sociology')],
 'environment':[('PCB + Geography','physics chemistry geography biology'),('PCB + Agriculture','physics chemistry agriculture biology')],
}
NOTES={
 'medicine_dentistry':'Check medical/dental admissions, science subject requirements, examinations and country-specific rules before choosing.',
 'allied_health':'Pharmacy, nursing and allied health programmes have different subject requirements.',
 'architecture':'Check mathematics and other prerequisites, portfolio and entrance tests for the exact programme.',
 'aviation_maritime':'Flight, defence and maritime roles can have separate licensing, citizenship, medical and academic conditions.',
 'finance':'Check whether a programme accepts Applied Mathematics or requires Mathematics. Do not assume equivalence.',
 'technology_ai_cs':'Computer Science, AI and Data Science are distinct subjects; check programme-specific mathematics requirements.',
 'psychology_social':'Psychology degrees may differ in science or mathematics prerequisites.',
 'design_media':'Portfolio and entrance requirements vary; fine arts is not a universal prerequisite.',
}
LIMITATIONS=[
 'Only a subset of CBSE subjects and selected 2026-27 scheme rules are modeled. No complete registration or legal compliance determination.',
 'Scope is five or six externally assessed subjects; other configurations and exceptions require school review. Internal assessment and UAE local requirements are separate.',
 'Source table lists Applied Mathematics as 214 while section 3.1 uses 241; stable internal IDs avoid registration-code assumptions.',
 'Sixth skill elective is flagged for manual review because the scheme table and explanatory text differ in scope.',
 'All pathway bundles are analyst-selected discussion examples, not a recommendation learned from student outcomes or university prerequisites.',
 'School subject availability and school-approved combinations are separate. Missing data never implies approval.',
 'No real student ranking, suitability score, admission eligibility, or fee calculation. Verify programme and intake separately.',
 'No student use before independent review, approvals, authorization and assent.'
]

def _ids(values):
    if not isinstance(values,(list,tuple)) or any(not isinstance(k,str) or k not in SUBJECTS for k in values):
        raise ValueError('Expected a list of known subject IDs')
    if len(set(values))!=len(values): raise ValueError('Duplicate subjects')
    return list(values)

def check_bundle(subjects, *, offered=None, approved_combinations=None):
    ids=_ids(subjects); chosen=set(ids); issues=[]; review=[]
    if len(ids) not in (5,6): review.append('Subject count outside supported five/six scope')
    else:
        allowed=[{'L'},{'L','A'},{'A','S'},{'A','S'},{'A'}]
        if ids[0] not in LANG: issues.append('First subject must be an English or Hindi course within this catalogue')
        for j,(k,groups) in enumerate(zip(ids[:5],allowed),1):
            if SUBJECTS[k]['group'] not in groups: issues.append(f'Subject {j}: group not permitted by modeled scheme order')
        if len(ids)==6 and SUBJECTS[ids[5]]['group']=='S': review.append('Sixth skill subject needs school/board confirmation')
    for g in CONFLICTS:
        hit=chosen.intersection(g)
        if len(hit)>1: issues.append('Conflicting subjects: '+', '.join(sorted(hit)))
    absent=None if offered is None else sorted(chosen-set(_ids(offered)))
    if approved_combinations is not None:
        if not isinstance(approved_combinations,(list,tuple)): raise ValueError('Expected list of school combinations')
        combos=[set(_ids(x)) for x in approved_combinations]
        exact=chosen in combos
    else: exact=None
    school_status=('not_listed_in_supplied_offerings' if absent else 'not_in_supplied_approved_combinations' if exact is False else 'supplied_combination_match' if exact is True and absent==[] else 'needs_confirmation')
    return {'subjects':ids,'board_check':'conflict_detected' if issues else 'manual_review_needed' if review else 'no_conflict_in_modeled_rules',
            'board_issues':issues,'manual_review':review,'school_status':school_status,'not_in_offered_list':absent,
            'supplied_combination_match':exact,'admission_status':'not_evaluated','registration_status':'not_verified'}

def make_catalog(b):
    if set(MAP)!=set(b['pathways']) or set(MAP)!=set(strength.MAP): raise ValueError('Pathway IDs differ')
    out={}
    for pid, rows in MAP.items():
        bundles=[]
        for label, seq in rows:
            ids=['english_core']+seq.split(); c=check_bundle(ids)
            if c['board_check']!='no_conflict_in_modeled_rules': raise ValueError('Invalid draft bundle '+label)
            bundles.append({'label':label,'subjects':ids,'purpose':'illustrative subject discussion; not admission eligibility'})
        out[pid]={'name':b['pathways'][pid]['name'],'bundles':bundles,'programme_check':NOTES.get(pid,'Check exact degree prerequisites and intake requirements.')}
    return {'version':'1.0-draft','source':SOURCE,'subjects':SUBJECTS,'pathways':out,'limitations':LIMITATIONS}

def explore_subjects(catalog, pathway_ids, *, offered=None, approved_combinations=None):
    if not isinstance(pathway_ids,(list,tuple)) or any(not isinstance(x,str) or x not in catalog['pathways'] for x in pathway_ids) or len(set(pathway_ids))!=len(pathway_ids): raise ValueError('Choose distinct known pathway IDs')
    return {'status':'internal_subject_exploration_only','selection':'explicit_pathway_choices','pathways':[{'pathway_id':pid,'name':catalog['pathways'][pid]['name'],'programme_check':catalog['pathways'][pid]['programme_check'],'bundles':[{'label':x['label'],**check_bundle(x['subjects'],offered=offered,approved_combinations=approved_combinations)} for x in catalog['pathways'][pid]['bundles']]} for pid in pathway_ids], 'limitations':LIMITATIONS}

def selftest(b,bank,ib):
    c=make_catalog(b); checks=[]
    def check(n,ok):
        if not ok: raise AssertionError(n)
        checks.append(n)
    def reject(n,f):
        try: f()
        except ValueError: checks.append(n);return
        raise AssertionError(n)
    check('15 pathways',len(c['pathways'])==15)
    bundles=[x for p in c['pathways'].values() for x in p['bundles']]
    check('30 draft bundles',len(bundles)==30)
    check('all five subject bundles meet modeled rules',all(check_bundle(x['subjects'])['board_check']=='no_conflict_in_modeled_rules' for x in bundles))
    pcm=['english_core','physics','chemistry','data_science','mathematics']
    check('PCM and Data Science supported in draft',check_bundle(pcm)['board_check']=='no_conflict_in_modeled_rules')
    for a,z in [('mathematics','applied_math'),('cs','ip'),('cs','it'),('ip','it'),('business_studies','business_admin'),('english_core','english_elective'),('hindi_core','hindi_elective'),('painting','commercial_art')]:
        ids=list(dict.fromkeys(['english_core',a,z,'physics','chemistry','economics']))[:6]
        check('conflict '+a+' '+z,any('Conflicting' in x for x in check_bundle(ids)['board_issues']))
    check('skill placement enforced',check_bundle(['english_core','data_science','physics','chemistry','mathematics'])['board_check']=='conflict_detected')
    check('sixth skill requires review',check_bundle(pcm+['ai'])['board_check']=='manual_review_needed')
    check('sixth academic subject supported in model',check_bundle(pcm+['economics'])['board_check']=='no_conflict_in_modeled_rules')
    check('short bundle not certified',check_bundle(pcm[:4])['board_check']=='manual_review_needed')
    check('unknown availability stays unknown',check_bundle(pcm)['school_status']=='needs_confirmation')
    check('missing school subject flagged',check_bundle(pcm,offered=pcm[:-1])['not_in_offered_list']==['mathematics'])
    check('offered list alone not combination approval',check_bundle(pcm,offered=pcm)['school_status']=='needs_confirmation')
    check('explicit school combo match',check_bundle(pcm,offered=pcm,approved_combinations=[pcm])['school_status']=='supplied_combination_match')
    check('explicit school combo missing',check_bundle(pcm,offered=pcm,approved_combinations=[])['school_status']=='not_in_supplied_approved_combinations')
    check('school match never verifies admission',check_bundle(pcm,offered=pcm,approved_combinations=[pcm])['admission_status']=='not_evaluated')
    reject('unknown subject rejected',lambda:check_bundle(pcm+['unknown']))
    reject('duplicate subject rejected',lambda:check_bundle(pcm+['physics']))
    reject('unknown pathway rejected',lambda:explore_subjects(c,['unknown']))
    reject('duplicate pathway rejected',lambda:explore_subjects(c,['finance','finance']))
    check('undecided supported',explore_subjects(c,[])['pathways']==[])
    g=gap.explore(b,bank,ib,{},{},{},aspiration='medicine_dentistry',alternatives=['finance','technology_ai_cs'])
    ids=[g['aspiration']['pathway_id']]+[x['pathway_id'] for x in g['alternatives']]
    p=explore_subjects(c,ids)
    check('explicit aspiration and alternative order preserved',[x['pathway_id'] for x in p['pathways']]==ids)
    check('integration does not enable ranking',g['ranking_status'].startswith('blocked') and p['selection']=='explicit_pathway_choices')
    check('no private answers returned','correct_option_id' not in json.dumps(p))
    return c,{'status':'synthetic_subject_mapping_checks_passed','checks_passed':len(checks),'checks':checks,'pathways':len(c['pathways']),'draft_bundles':len(bundles),'source':SOURCE,'student_data_used':False,'student_ranking_enabled':False,'admission_eligibility_enabled':False,'limitations':LIMITATIONS}

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);root=p.parse_args().root
    c,r=selftest(*strength.load(root))
    for folder,name,obj in [('knowledge_base','subject_pathway_catalog_v1.json',c),('reports','subject_mapping_selftest_v1.json',r)]:
        out=root/folder/name;out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8');print('Saved:',out)
    print(f"{r['checks_passed']} synthetic software checks passed. No admission determination.")
if __name__=='__main__':main()
