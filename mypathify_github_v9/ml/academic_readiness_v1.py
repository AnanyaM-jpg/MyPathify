"""mypathify academic readiness: descriptive, self-reported evidence only.
Run python ml/academic_readiness_v1.py. No real student data is read or saved.
"""
import argparse
import json
from pathlib import Path

VERSION = '1.0-draft'
SUBJECTS = {
    'mathematics': 'Mathematics', 'science': 'Integrated science',
    'physics': 'Physics', 'chemistry': 'Chemistry', 'biology': 'Biology',
    'english': 'English', 'other_language': 'Other language',
    'social_science': 'Social science', 'computing': 'Computing / IT / AI',
    'accountancy': 'Accountancy', 'economics': 'Economics',
    'business': 'Business studies', 'arts': 'Arts / design'
}
BANDS = {'0_39': [0,39], '40_59': [40,59], '60_74': [60,74],
         '75_89': [75,89], '90_100': [90,100]}
STATUSES = ('reported', 'studied_no_mark', 'not_studied', 'prefer_not_to_say')
LIMITATIONS = [
    'Self-reported optional marks; not verified school records or standardized ability measures.',
    'Bands and subject list are provisional interface choices, not validated readiness thresholds.',
    'Do not compare marks across subjects, schools, boards or exam difficulty as calibrated aptitude.',
    'Integrated science is not a substitute for separate physics, chemistry or biology marks.',
    'No predicted GPA, stream eligibility, overall score, career ranking or suitability probability.',
    'Historical HSLS results do not calibrate these inputs. Local validation and independent review pending.',
    'Before student use obtain school approval, appropriate parent/guardian authorization and student assent; do not collect identifiers.'
]

def make_schema():
    return {'version': VERSION, 'status': 'research_draft', 'scope': 'CBSE UAE grade band 9–10',
            'instructions': 'Use your most recent completed school assessment for each subject, if you know the percentage. Select a broad band. Leave unknown marks blank. Do not convert integrated science to separate subject marks.',
            'subjects': SUBJECTS, 'percentage_bands': BANDS, 'response_statuses': list(STATUSES),
            'optional': True, 'limitations': LIMITATIONS}

def summarize(responses):
    if not isinstance(responses, dict) or set(responses) - set(SUBJECTS):
        raise ValueError('Expected dictionary with known subject IDs only')
    result = {}
    for subject, name in SUBJECTS.items():
        response = responses.get(subject)
        if response is None:
            status, band = 'not_answered', None
        else:
            if not isinstance(response, dict) or set(response) - {'status','band'}:
                raise ValueError('Subject response accepts status and band only')
            status, band = response.get('status'), response.get('band')
            if not isinstance(status, str) or status not in STATUSES:
                raise ValueError('Invalid status')
            if status == 'reported':
                if not isinstance(band, str) or band not in BANDS:
                    raise ValueError('Reported marks require valid band')
            elif band is not None:
                raise ValueError('A band is allowed only with reported status')
        result[subject] = {'subject': name, 'status': status, 'band': band,
                           'reported_range': list(BANDS[band]) if band is not None else None}
    return {'version': VERSION, 'status': 'descriptive_academic_evidence_only',
            'subjects': result,
            'reported_subject_count': sum(x['status']=='reported' for x in result.values()),
            'limitations': LIMITATIONS}

def selftest():
    checks=[]
    def check(name, condition):
        if not condition: raise AssertionError(name)
        checks.append(name)
    def rejects(name, value):
        try: summarize(value)
        except ValueError: checks.append(name)
        else: raise AssertionError(name)
    def one(status, band=None): return {'status':status,'band':band}
    r=summarize({})
    check('all subjects represented',len(r['subjects'])==13)
    check('empty input is missing not zero',r['reported_subject_count']==0 and all(x['reported_range'] is None for x in r['subjects'].values()))
    r=summarize({'mathematics':one('reported','0_39'),'accountancy':one('not_studied'),'computing':one('studied_no_mark'),'biology':one('prefer_not_to_say'),'science':one('reported','90_100')})
    s=r['subjects']
    check('low reported mark remains evidence',s['mathematics']['reported_range']==[0,39])
    check('not studied distinct from low marks',s['accountancy']['status']=='not_studied' and s['accountancy']['reported_range'] is None)
    check('studied without mark retained',s['computing']['status']=='studied_no_mark')
    check('declined response retained',s['biology']['status']=='prefer_not_to_say')
    check('integrated science never copied',all(s[k]['reported_range'] is None for k in ('physics','chemistry','biology')))
    check('reported count accurate',r['reported_subject_count']==2)
    check('no overall score or rank',not ({'score','rank','prediction','suitability'} & set(r)))
    for b, expected in BANDS.items():
        check('band '+b,summarize({'english':one('reported',b)})['subjects']['english']['reported_range']==expected)
    rejects('unknown subject rejected',{'name':'test'})
    rejects('invalid status rejected',{'english':one('other')})
    rejects('reported without band rejected',{'english':one('reported')})
    rejects('invalid band rejected',{'english':one('reported','101')})
    rejects('numeric mark rejected',{'english':one('reported',95)})
    rejects('mark with not studied rejected',{'english':one('not_studied','90_100')})
    rejects('extra identifying fields rejected',{'english':{'status':'reported','band':'90_100','school':'test'}})
    rejects('malformed response rejected',{'english':True})
    rejects('non-dictionary rejected',[])
    check('null accepted as missing',summarize({'english':None})['subjects']['english']['status']=='not_answered')
    return {'status':'synthetic_academic_readiness_checks_passed','version':VERSION,
            'checks_passed':len(checks),'checks':checks,'subjects':len(SUBJECTS),
            'student_data_used':False,'expert_review_completed':False,'limitations':LIMITATIONS}

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);args=p.parse_args()
    report=selftest()
    for folder,filename,obj in [('knowledge_base','academic_readiness_schema_v1.json',make_schema()),('reports','academic_readiness_selftest_v1.json',report)]:
        path=args.root/folder/filename;path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')
        print('Saved:',path)
    print(f"{report['checks_passed']} synthetic software checks passed. Not validated for student use.")

if __name__=='__main__': main()
