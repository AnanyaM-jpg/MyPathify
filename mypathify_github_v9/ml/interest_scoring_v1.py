"""mypathify: original RIASEC interest items and draft scoring, not a validated test.
Run from the project root: python ml/interest_scoring_v1.py
Only the draft bank and synthetic self-test report are written. No student data.
"""
import argparse
import hashlib
import json
from pathlib import Path
from collections import Counter
from statistics import mean

VERSION = '1.0-draft'
DOMAINS = {
    'R': ('Realistic', [
        'Assemble a simple model using parts and instructions.',
        'Grow plants and try different ways to care for them.',
        'Use hand tools to make a useful object.',
        'Find out why a bicycle mechanism is not moving smoothly.',
        'Set up equipment for an outdoor activity.']),
    'I': ('Investigative', [
        'Investigate why two experiments give different results.',
        'Use observations to explain an unusual natural event.',
        'Explore a difficult puzzle that has no obvious solution.',
        'Compare evidence to decide which explanation is most convincing.',
        'Plan an investigation to answer a question about the world.']),
    'A': ('Artistic', [
        'Invent a character and write a short story about them.',
        'Create a visual design for an event poster.',
        'Explore different sounds to create a piece of music.',
        'Develop an original idea for a short film.',
        'Experiment with colours and shapes to express an idea.']),
    'S': ('Social', [
        'Help someone understand a topic they find difficult.',
        'Listen to a person and help them explore possible solutions.',
        'Welcome a new student and help them become familiar with a group.',
        'Guide a small group through a learning activity.',
        'Support a teammate who is struggling with an unfamiliar task.']),
    'E': ('Enterprising', [
        'Present an idea to persuade a group to try it.',
        'Lead a team in planning a small project.',
        'Develop an idea for a product people might want to use.',
        'Negotiate a plan when two groups have different priorities.',
        'Organize a campaign to gain support for a new initiative.']),
    'C': ('Conventional', [
        'Organize a collection of records so they are easy to find.',
        'Maintain a checklist to track the progress of an activity.',
        'Arrange a set of data into a clear spreadsheet.',
        'Check a list of supplies against an inventory record.',
        'Create a filing system using consistent categories.']),
}
SCALE = {1: 'Strongly dislike', 2: 'Dislike', 3: 'Neither like nor dislike',
         4: 'Like', 5: 'Strongly like'}
LIMITATIONS = [
    'Original draft inspired by the six RIASEC constructs; not the official O*NET Interest Profiler or a validated equivalent.',
    'Equal item weights and the four-of-five reporting rule are provisional design choices, not learned parameters.',
    'No norms, percentiles, career ranking, aptitude estimates or predictions are produced.',
    'Independent expert review, cognitive interviews, item analysis, reliability, factor structure and local validation are pending.',
    'No student deployment before school approval and appropriate parent/guardian authorization.',
]

def make_bank():
    # Interleave constructs instead of presenting five consecutive items of one type.
    items = [{'id': f'{code}{i+1:02}', 'domain': code, 'prompt': prompts[i]}
             for i in range(5) for code, (_, prompts) in DOMAINS.items()]
    return {'version': VERSION, 'status': 'research_draft',
            'instructions': 'Imagine you have a chance to try each activity. How much would you enjoy it? Rate interest, not how good you are at it. There are no right or wrong answers. Skip if you cannot judge your interest.',
            'scale': {str(k): v for k,v in SCALE.items()},
            'skip': None, 'domains': {k:v[0] for k,v in DOMAINS.items()},
            'items': items, 'limitations': LIMITATIONS}

def validate_bank(bank):
    items = bank['items']
    if len(items) != 30 or Counter(i['domain'] for i in items) != Counter({k:5 for k in DOMAINS}):
        raise ValueError('Invalid domain balance')
    if len({i['id'] for i in items}) != 30 or len({i['prompt'].strip().casefold() for i in items}) != 30:
        raise ValueError('Duplicate IDs or prompts')
    if any(not i['prompt'].strip() for i in items):
        raise ValueError('Empty prompt')

def score(bank, responses):
    validate_bank(bank)
    if not isinstance(responses, dict):
        raise ValueError('Responses must be a dictionary')
    valid = {i['id'] for i in bank['items']}
    if set(responses) - valid:
        raise ValueError('Unknown item ID')
    for value in responses.values():
        if value is not None and (type(value) is not int or value not in SCALE):
            raise ValueError('Ratings must be integer 1–5 or null')
    result = {}
    for code, (name, _) in DOMAINS.items():
        values = [responses.get(i['id']) for i in bank['items'] if i['domain'] == code]
        answered = [v for v in values if v is not None]
        n = len(answered)
        result[code] = {'name':name, 'answered':n, 'missing':5-n,
                        'status':'complete' if n == 5 else ('partial' if n >= 4 else 'insufficient_responses'),
                        'observed_mean_1_to_5':mean(answered) if n >= 4 else None,
                        'raw_total_5_to_25':sum(answered) if n == 5 else None}
    return {'status':'descriptive_interest_only', 'bank_version':bank['version'],
            'answered':sum(x['answered'] for x in result.values()), 'domains':result,
            'limitations':LIMITATIONS}

def selftest(bank):
    checks=[]
    def check(label, condition):
        if not condition: raise AssertionError(label)
        checks.append(label)
    def rejected(label, responses):
        try: score(bank,responses)
        except ValueError: checks.append(label)
        else: raise AssertionError(label)
    validate_bank(bank)
    check('30 unique items, balanced six domains',True)
    ids = [i['id'] for i in bank['items']]
    empty = score(bank,{})
    check('empty responses not scored as zero', all(x['observed_mean_1_to_5'] is None for x in empty['domains'].values()))
    high = score(bank,dict.fromkeys(ids,5))
    check('all high ratings produce mean 5 and total 25',all(x['observed_mean_1_to_5']==5 and x['raw_total_5_to_25']==25 for x in high['domains'].values()))
    low=score(bank,dict.fromkeys(ids,1))
    check('all low ratings produce mean 1 and total 5',all(x['observed_mean_1_to_5']==1 and x['raw_total_5_to_25']==5 for x in low['domains'].values()))
    neutral=score(bank,dict.fromkeys(ids,3))
    check('neutral is distinct from missing',neutral['answered']==30 and neutral['domains']['R']['observed_mean_1_to_5']==3)
    mixed=score(bank,{'R01':1,'R02':2,'R03':4,'R04':5,'R05':None})
    check('four answered items report descriptive mean only',mixed['domains']['R']['observed_mean_1_to_5']==3 and mixed['domains']['R']['raw_total_5_to_25'] is None and mixed['domains']['R']['status']=='partial')
    check('unanswered domains remain unscored',mixed['domains']['I']['observed_mean_1_to_5'] is None)
    check('three responses insufficient',score(bank,{'I01':5,'I02':5,'I03':5})['domains']['I']['observed_mean_1_to_5'] is None)
    check('explicit skip equals omitted response',score(bank,{'A01':None})==empty)
    check('item order does not affect scoring',score(bank,{'S01':2,'S02':5})==score(bank,{'S02':5,'S01':2}))
    rejected('unknown item rejected',{'XYZ':3})
    rejected('zero rejected',{'R01':0})
    rejected('six rejected',{'R01':6})
    rejected('boolean rejected',{'R01':True})
    rejected('numeric string rejected',{'R01':'3'})
    rejected('fractional rating rejected',{'R01':3.5})
    rejected('non-dictionary rejected',[])
    check('no overall or career rank produced',not any(k in high for k in ('rank','career','overall','percentile')))
    return checks

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    args=parser.parse_args()
    bank=make_bank(); checks=selftest(bank)
    data=json.dumps(bank,indent=2,ensure_ascii=False).encode('utf-8')
    report={'status':'synthetic_interest_checks_passed','bank_version':VERSION,'bank_sha256':hashlib.sha256(data).hexdigest(),
            'total_items':len(bank['items']),'items_by_domain':dict(Counter(i['domain'] for i in bank['items'])),
            'checks_passed':len(checks),'checks':checks,'student_data_used':False,'expert_review_completed':False,
            'limitations':LIMITATIONS}
    for rel, content in [('knowledge_base/interest_bank_v1.json',data),('reports/interest_scoring_selftest_v1.json',json.dumps(report,indent=2,ensure_ascii=False).encode('utf-8'))]:
        p=args.root/rel; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(content); print('Saved:',p)
    print(f'{len(checks)} synthetic software checks passed. Not validated for student use.')

if __name__=='__main__': main()
