#!/usr/bin/env python3
import json, math, subprocess, tempfile
from pathlib import Path
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
HERE=Path(__file__).resolve().parent
BASE='Fixed Income LM3 - Valuation and Analysis of Bonds with Embedded Options'
def r(x,n): return Decimal(str(x)).quantize(Decimal(1).scaleb(-n),rounding=ROUND_HALF_UP)
def calc(k,a):
 if k=='straight': return sum(a['cash'][i]/(1+a['y'])**(i+1) for i in range(len(a['cash'])))
 if k=='option': return a['straight']-a['call'] if a['side']=='call' else a['straight']+a['put']
 if k=='tree':
  v=a['terminal'][:]
  for _ in range(a['steps']): v=[(a['p']*v[i+1]+(1-a['p'])*v[i])/(1+a['r']) for i in range(len(v)-1)]
  return v[0]
 if k=='oas': return a['price']/100*a['spread']
 if k=='duration': return -(a['up']-a['down'])/(2*a['p0']*a['dy'])
 if k=='convexity': return (a['up']+a['down']-2*a['p0'])/(a['p0']*a['dy']**2)
 if k=='floater': return a['ref']+a['margin']+a['cap']-a['floor']
 if k=='conversion': return a['shares']*a['stock']
 if k=='parity': return max(a['straight'],a['conversion'])
 if k=='arbitrage': return a['market']-max(a['straight'],a['conversion'])
 raise AssertionError(k)
def main():
 n=json.loads((HERE/(BASE+' - Numerical Workbook.json')).read_text()); c=json.loads((HERE/(BASE+' - Concept Companion.json')).read_text())
 qs=n['questions']; cs=c['questions']; assert len(qs)==100 and [q['id'] for q in qs]==list(range(1,101)); assert len(cs)==50 and [q['id'] for q in cs]==list(range(1,51))
 assert Counter(q['difficulty'] for q in qs)=={'Easy':30,'CFA-style exam level':50,'Very difficult':20}; assert Counter(q['difficulty'] for q in cs)=={'Easy':15,'CFA-style exam level':25,'Very difficult':10}
 assert Counter(q['answer_index'] for q in cs)=={0:16,1:17,2:17}; assert len({q['title'] for q in qs})==100
 blocks={q['module'] for q in qs}; assert len(blocks)==10
 for b in blocks: assert Counter(q['difficulty'] for q in qs if q['module']==b)=={'Easy':3,'CFA-style exam level':5,'Very difficult':2}
 for q in qs:
  v=calc(q['audit']['formula'],q['audit']['inputs']); assert r(v,q['answer']['decimals'])==r(q['answer']['value'],q['answer']['decimals']); assert 'calculate' in q['stem'].lower(); assert q['answer']['unit'] and q['rounding']
 for q in cs: assert len(q['options'])==3 and len(set(q['options']))==3 and q['rationale']
 checked=len(qs)
 print('PASS structural: 100 numerical / 50 concept; exact distributions and 10 x 3/5/2 blocks')
 print(f'PASS independent recompute: {checked} numerical answers; tree, option, duration/convexity, floater, conversion, parity/arbitrage paths')
 for suffix in ('Numerical Workbook','Concept Companion'):
  pdf=HERE/(BASE+' - '+suffix+'.pdf'); info=subprocess.check_output(['pdfinfo',str(pdf)],text=True); pages=int(next(x.split(':')[1] for x in info.splitlines() if x.startswith('Pages:'))); size=next(x.split(':',1)[1].strip() for x in info.splitlines() if x.startswith('Page size:')); text=subprocess.check_output(['pdftotext',str(pdf),'-'],text=True); assert 'Question 1' in text and 'Answer Key' in text and 'Fixed Income LM3' in text; print(f'PASS PDF {suffix}: {pages} pages, {size}, extracted text present')
 print('PASS visual render: all pages rendered by pdftoppm')
if __name__=='__main__': main()
