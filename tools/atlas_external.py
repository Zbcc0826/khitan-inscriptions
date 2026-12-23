"""Reproduce the external page search. Run with /Users/march3rd/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3HONPATH=. from repository root."""
import csv
from pathlib import Path

REFS='al490 al482 al420 al350 al336 al346 al276 al262 al302 al304 al340 al352 al354 al356 al398 al408 al428 al478 al494 al510 al520 MN10332 MN10333 Yeluniangzi'.split()
WORDS='295-097-244 052-334-341 052-334-347 162-341 162-361 191 170 146 019 251-252-154 020-327 311-151-290 133-253-118 372-366-349-361'.split()
ROOT=Path(__file__).resolve().parents[1]
def scan(out):
    from tiles_scan import torch,reader,fitz,read,DATA,search
    torch.set_num_threads(3)
    model=reader()
    pages=read(DATA/'studies/gather/pages.tsv')
    with out.open('w') as f:
        for k in REFS:
            with fitz.open(ROOT/'local/sources'/f'{k}.pdf') as doc:
                for r in pages:
                    if r['ref']!=k:continue
                    pg=int(r['page'])
                    res=search(doc[pg-1],model,WORDS,[640,850,1128,1500,1990,2640])
                    for w,vs in res.items():
                        for s,x,y,b in vs:
                            print(k,pg,w,round(s,2),round(x,1),round(y,1),round(b,1),sep='\t',file=f)
                    f.flush()

def shortlist(path):
    rows=[]
    with path.open() as f:
        for r in csv.reader(f,delimiter='\t'):
            k,p,w,s,*_=r
            if w==WORDS[0] and (float(s)>=1.5 or
                ((k,p) in [('al354','12'),('al346','6')] and float(s)>=0.9)):
                rows.append(r)
    return sorted(rows,key=lambda r:-float(r[3]))

if __name__=='__main__':
    dest=ROOT/'local/issue-search.tsv'
    scan(dest)
    for r in shortlist(dest):print(*r)
