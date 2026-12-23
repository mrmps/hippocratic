"""Separate transcription challenge. These synthetic strings are not medical advice."""
import json
from pathlib import Path

WORDS = """amoxicillin azithromycin ampicillin cephalexin ceftriaxone cefazolin cefdinir cefepime
ciprofloxacin levofloxacin clindamycin rifampin rifaximin doxycycline gentamicin tobramycin
acyclovir oseltamivir remdesivir terbinafine itraconazole nystatin daptomycin meropenem
amlodipine atenolol bisoprolol carvedilol diltiazem enalapril losartan valsartan
ramipril nifedipine digoxin amiodarone sotalol verapamil clonidine spironolactone
warfarin rivaroxaban apixaban dabigatran aspirin clopidogrel atorvastatin simvastatin
levothyroxine liothyronine albuterol budesonide montelukast tiotropium fluticasone salmeterol
promethazine diphenhydramine fexofenadine loratadine famotidine omeprazole pantoprazole ondansetron
naproxen ibuprofen acetaminophen ketorolac oxycodone tramadol fentanyl buprenorphine
gabapentin pregabalin lamotrigine levetiracetam phenytoin carbamazepine lacosamide topiramate
olanzapine quetiapine lithium venlafaxine citalopram escitalopram bupropion buspirone
diazepam midazolam zolpidem trazodone benztropine donepezil memantine risperidone
allopurinol colchicine finasteride tamsulosin oxybutynin mirabegron sildenafil tadalafil
glipizide glyburide sitagliptin semaglutide empagliflozin liraglutide dulaglutide dapagliflozin""".split()
SIGNS=['↑42','↓42','↑105','↓105','↑3.7','↓3.7','↑91','↓91']


def fresh_cases():
    earlier=json.loads(Path('dist/room/writing.json').read_text())['cases']
    used={c[k].casefold() for c in earlier for k in ('text','mistakenFor')}
    words=[w for w in WORDS if w not in used]
    assert len(set(words))==len(words)
    cases=[]
    for j,w in enumerate(words+SIGNS):
        sign=w in SIGNS
        cases.append(dict(id=f'fresh-{j}',text=w,mistakenFor='',field='Change' if sign else 'Medication',
                          illustration=46 if sign else 55,appearsIn=['chart','mar','paper','fax']))
    for j in range(0,len(words)-1,2):
        cases.append(dict(id=f'pair-{j}',text=words[j],mistakenFor=words[j+1],
                          field='Medication',illustration=55,appearsIn=['ehr']))
    return cases


def report():
    import csv
    from collections import Counter,defaultdict
    folder=Path('dist/climb')
    def rows(file):
        return [json.loads(line) for line in (folder/file).read_text().splitlines()]
    data=rows('fresh-Clinical.jsonl')
    predictions=[{(r['key'],r['prompt']):r['read'] for r in rows(m)} for m in ('08b.jsonl','2b.jsonl')]
    original={(r['id'],r['p']):r['key'] for r in data if r['font']=='Hippocratic'}
    counts=defaultdict(Counter)
    with Path('fonts/clinical/fresh.csv').open('w',newline='') as out:
        writer=csv.writer(out,lineterminator='\n')
        writer.writerow(['id','setting','expected','font','0.8B','2B','rgb_sha256'])
        for r in sorted(data,key=lambda r:(r['id'],r['p'],r['font'])):
            key,prompt,t=r['key'],r['prompt'],r['expected']
            base=original[r['id'],r['p']]
            reads=[pred[key,prompt] for pred in predictions]
            writer.writerow([r['id'],r['p'],t,r['font'],*reads,key])
            if r['font']=='Hippocratic':continue
            for m,(pred,x) in enumerate(zip(predictions,reads)):
                a=pred[base,prompt]
                state='both' if a==t==x else 'win' if x==t else 'loss' if a==t else 'miss'
                for group in ('overall',('08b','2b')[m],'sign' if t[0] in '↑↓' else 'names'):
                    counts[r['font'],group][state]+=1
    for k,v in counts.items():print(k,v)


if __name__=='__main__':
    report()
