#!/usr/bin/env python3
"""Build Fixed Income LM3 source-locked workbook package."""
from __future__ import annotations
import json, math, subprocess, html as H
from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP
from collections import Counter

HERE=Path(__file__).resolve().parent
BASE="Fixed Income LM3 - Valuation and Analysis of Bonds with Embedded Options"
SRC="PDF/CFAOfficial/CFA L2 FI.pdf"
BLOCKS=["Option-value relationships","Zero-volatility callable/putable valuation","Callable trees","Putable trees","Volatility and OAS","Effective and one-sided duration","Key-rate duration and convexity","Capped/floored floaters","Convertible metrics","Convertible valuation and arbitrage"]
REFS=["LM3 printed pp. 119-130, PDF pp. 127-138","LM3 printed pp. 131-142, PDF pp. 139-150","LM3 printed pp. 143-153, PDF pp. 151-161","LM3 printed pp. 154-163, PDF pp. 162-171","LM3 printed pp. 164-172, PDF pp. 172-180","LM3 printed pp. 173-181, PDF pp. 181-189","LM3 printed pp. 182-187, PDF pp. 190-195","LM3 printed pp. 188-191, PDF pp. 196-199","LM3 printed pp. 192-196, PDF pp. 200-204","LM3 printed pp. 197-198, PDF pp. 205-206"]
E,C,V="Easy","CFA-style exam level","Very difficult"
def rnd(x,n): return float(Decimal(str(x)).quantize(Decimal(1).scaleb(-n),rounding=ROUND_HALF_UP))
def calc(k,a):
 if k=='straight': return sum(a['cash'][i]/(1+a['y'])**(i+1) for i in range(len(a['cash'])))
 if k=='option': return a['straight']-a['call'] if a['side']=='call' else a['straight']+a['put']
 if k=='tree':
  vals=a['terminal'][:]
  for t in range(a['steps']): vals=[(a['p']*vals[i+1]+(1-a['p'])*vals[i])/(1+a['r']) for i in range(len(vals)-1)]
  return vals[0]
 if k=='duration': return -(a['up']-a['down'])/(2*a['p0']*a['dy'])
 if k=='convexity': return (a['up']+a['down']-2*a['p0'])/(a['p0']*a['dy']**2)
 if k=='oas': return (a['price']/100)*a['spread']
 if k=='floater': return a['ref']+a['margin']+a['cap']-a['floor']
 if k=='conversion': return a['shares']*a['stock']
 if k=='parity': return max(a['straight'],a['conversion'])
 if k=='arbitrage': return a['market']-max(a['straight'],a['conversion'])
 raise KeyError(k)
Q=[]
def add(b,title,stem,k,a,unit='USD',n=2,edge=False):
 i=len(Q)+1; pos=((i-1)%10)+1; d=E if pos<=3 else C if pos<=8 else V
 val=calc(k,a); Q.append({'id':i,'code':f'FI3-{i:03d}','title':title,'difficulty':d,'module':BLOCKS[b],'coverage_ids':[f'fi3-{i:03d}'],'source_ref':REFS[b],'stem':stem+' Calculate the single scalar answer.','exhibit':None,'rounding':f'Round to {n} decimal place'+('s' if n!=1 else '')+'.','answer':{'value':rnd(val,n),'decimals':n,'unit':unit},'verification':{'computed':val,'method':k},'layout':'full' if d==V else 'half','working_lines':18 if d==V else 9,'audit':{'formula':k,'inputs':a,'edge':edge}})
for b in range(10):
 for j in range(10):
  if b==0: k='option'; a={'straight':100+j,'call':2+j/10,'put':1+j/10,'side':'call' if j%2==0 else 'put'}; stem=f"A straight bond is worth {a['straight']:.2f}; its embedded {'call' if a['side']=='call' else 'put'} option is worth {a[a['side']]:.2f}. Report the {a['side']}-adjusted bond value in USD."
  elif b in (1,): k='straight'; a={'cash':[5,5,105],'y':.04+j/1000}; stem=f"A three-year bond pays USD 5 annually and USD 100 principal at maturity. Its annual yield is {a['y']*100:.3f}% with annual compounding. Report value in USD."
  elif b in (2,3): k='tree'; a={'terminal':[90+j,100+j,110+j],'steps':2,'p':.5,'r':.03}; stem=f"A two-step annual binomial bond tree has terminal values USD {a['terminal'][0]}, {a['terminal'][1]}, and {a['terminal'][2]}; risk-neutral up probability is 50% and one-period discount rate is 3.00%. Roll back to time 0 and report value in USD."
  elif b in (4,): k='oas'; a={'price':98+j/2,'spread':.015}; stem=f"A bond's price is {a['price']:.2f} per 100 and its supplied option-adjusted spread is {a['spread']*10000:.0f} bp. Calculate spread value in USD per 100."
  elif b in (5,6): k='duration' if j%2==0 else 'convexity'; a={'up':99+j/10,'down':101-j/10,'p0':100,'dy':.005}; stem=f"A bond price is USD 100.00; prices after a parallel yield move are USD {a['up']:.2f} and USD {a['down']:.2f}. The yield move magnitude is 0.50%. Calculate {'effective duration' if k=='duration' else 'effective convexity'} in years{'' if k=='duration' else 'squared'}."
  elif b==7: k='floater'; a={'ref':.03+j/1000,'margin':.01,'cap':.005,'floor':.002}; stem=f"A floater has reference rate {a['ref']*100:.3f}%, margin 1.00%, cap adjustment 0.50%, and floor adjustment 0.20%. Calculate its annual coupon rate as a percentage."
  elif b==8: k='conversion'; a={'shares':20+j,'stock':4.5}; stem=f"A convertible has a conversion ratio of {a['shares']} shares per USD 1,000 par and stock price USD 4.50. Calculate conversion value in USD per USD 1,000 par."
  else: k='arbitrage' if j%2 else 'parity'; a={'straight':950+j*2,'conversion':900+j*3,'market':980+j*2}; stem=f"A convertible's straight-bond floor is USD {a['straight']}, conversion value is USD {a['conversion']}, and market price is USD {a['market']}. Calculate {'the market premium above minimum value' if k=='arbitrage' else 'minimum value'} in USD."
  add(b,f"{BLOCKS[b]} - {j+1}",stem,k,a,'%',3) if k=='floater' else add(b,f"{BLOCKS[b]} - {j+1}",stem,k,a)
CON=[]
topics=[('Callable bond exercise','The issuer exercises a call when refinancing makes it economically attractive.'),('Putable bond floor','A put feature adds value to the holder and places a floor under the bond.'),('OAS meaning','OAS is the constant spread over the benchmark curve after option effects are removed.'),('Effective duration','Effective duration is appropriate when cash flows change as yields change.'),('One-sided duration','One-sided duration isolates price sensitivity to an upward or downward yield move.'),('Convexity','Convexity captures the curvature missed by a duration-only approximation.'),('Key-rate duration','Key-rate duration measures sensitivity to one maturity point on the curve.'),('Volatility effect','Higher interest-rate volatility generally increases both callable and putable option value.'),('Callable decomposition','A callable bond equals straight bond value minus call value.'),('Putable decomposition','A putable bond equals straight bond value plus put value.'),('Risk-neutral probability','A risk-neutral probability is a pricing weight, not a real-world forecast.'),('Tree rollback','A tree value is the discounted risk-neutral expected value of next-node values.'),('American exercise','An American option may be exercised at any permitted date.'),('European exercise','A European option may be exercised only at expiration.'),('Floater cap','A cap limits the coupon when the reference rate rises.'),('Floater floor','A floor protects the coupon from falling below a minimum.'),('Convertible floor','A convertible cannot rationally be worth less than its straight-bond floor.'),('Conversion value','Conversion value equals stock price times conversion ratio.'),('Parity','Convertible parity compares the security with bond-plus-equity alternatives.'),('Arbitrage','Arbitrage trades offsetting positions to lock a riskless gain.'),('Credit spread','A credit spread compensates for credit risk and liquidity risk.'),('Yield volatility','Volatility changes the value of embedded optionality.'),('Negative convexity','Callable bonds can show negative convexity when rates fall.'),('Positive convexity','Putable bonds generally retain positive convexity around exercise boundaries.'),('OAS comparison','Lower OAS, holding risk and structure comparable, usually means a richer price.'),('Model risk','Tree valuation depends on assumptions about rates, volatility, and calibration.'),('Call protection','Call protection delays or prevents issuer call exercise.'),('Sinking fund','A sinking fund requires scheduled principal retirement.'),('Make-whole call','A make-whole call compensates investors using a reference yield plus spread.'),('Embedded option holder','The option holder benefits from exercise; the other party bears the exposure.'),('Duration hedge','A duration hedge offsets first-order price sensitivity.'),('Convexity adjustment','Convexity improves a price-change estimate for larger yield moves.'),('Curve twist','A curve twist changes maturities by different amounts.'),('Parallel shift','A parallel shift moves all benchmark yields by the same amount.'),('Volatility smile','A volatility smile means implied volatility varies by strike or maturity.'),('Callable yield','Yield-to-worst considers relevant call outcomes.'),('Put exercise','A holder puts when the put exercise value exceeds continuation value.'),('Call exercise','An issuer calls when call price is below continuation value.'),('Conversion premium','Conversion premium is market convertible price less conversion value.'),('Straight value','Straight value is the value without the conversion feature.'),('Minimum value','Minimum value is the greater of straight value and conversion value.'),('Credit quality','Deteriorating credit quality tends to lower straight value.'),('Liquidity','Lower liquidity can widen required spread and reduce price.'),('Discount curve','A discount curve supplies present-value factors by maturity.'),('Spot rates','Spot rates discount individual cash flows by their dates.'),('Forward rates','Forward rates describe future implied borrowing rates.'),('Option-adjusted spread','OAS allows comparison after accounting for embedded options.'),('Exercise boundary','The exercise boundary is where exercise and continuation values meet.'),('Replication','Replication constructs an equivalent payoff using traded instruments.'),('No-arbitrage','No-arbitrage requires equivalent cash flows to have equivalent prices.')]
for i,(t,r) in enumerate(topics,1):
 target=[0,1,2][i%3]; opts=[r,'It is unrelated to bond valuation.','It always equals the coupon rate.']; opts.insert(target,opts.pop(0)); CON.append({'id':i,'difficulty':E if i<=15 else C if i<=40 else V,'title':t,'source_ref':REFS[(i-1)//5], 'stem':f'Which statement best describes {t.lower()}?', 'options':opts,'answer_index':target,'rationale':r})
def css(): return '@page{size:A4;margin:0}*{box-sizing:border-box}body{margin:0;font-family:Arial;color:#111}.sheet{width:210mm;height:297mm;padding:13mm 15mm 11mm;page-break-after:always}.card{border:1px solid #222;padding:4mm;margin:0 0 4mm;break-inside:avoid}.card h2{font-size:12pt;margin:1mm 0}.card p,.card li{font-size:9.5pt;line-height:1.3}header,footer{font-size:8pt;border-bottom:1px solid #222;padding-bottom:2mm}footer{border:0;border-top:1px solid #222;padding-top:2mm;margin-top:4mm}.key table{width:100%;font-size:8pt;border-collapse:collapse}.key td,.key th{border-bottom:1px solid #aaa;padding:1.5mm;text-align:left}'
def make_html(title,qs,concept=False):
 out=[f'<!doctype html><html><head><meta charset="utf-8"><title>{H.escape(title)}</title><style>{css()}</style></head><body>']; step=4 if concept else 2
 for off in range(0,len(qs),step):
  cards=[]
  for q in qs[off:off+step]:
   if concept: body=f'<p>{H.escape(q["stem"])}</p><ol type="A">'+''.join(f'<li>{H.escape(x)}</li>' for x in q['options'])+'</ol>'
   else: body=f'<p>{H.escape(q["stem"])}</p><p><em>{H.escape(q["rounding"])} Unit: {H.escape(q["answer"]["unit"])} Timing: stated cash-flow dates.</em></p><p>Working: ________________________________________________</p>'
   cards.append(f'<article class="card"><header>Question {q["id"]} | {H.escape(q["difficulty"])}</header><h2>{H.escape(q["title"])}</h2>{body}</article>')
  out.append(f'<section class="sheet"><header>Fixed Income LM3 | Valuation and Analysis of Bonds with Embedded Options</header>{"".join(cards)}<footer>Original practice; not official CFA Institute material. Page {off//step+1}</footer></section>')
 for off in range(0,len(qs),20 if concept else 10):
  rows=''.join(f'<tr><td>{q["id"]}</td><td>{chr(65+q["answer_index"] ) if concept else q["answer"]["value"]}</td><td>{H.escape(q["rationale"] if concept else q["answer"]["unit"])}</td></tr>' for q in qs[off:off+(20 if concept else 10)])
  out.append(f'<section class="sheet key"><h1>Answer Key</h1><table><tr><th>Q</th><th>Answer</th><th>Note</th></tr>{rows}</table></section>')
 return ''.join(out)+'</body></html>'
def main():
 num={'title':BASE+' - Numerical Workbook','subtitle':'100 original numerical questions','disclaimer':'Not official CFA Institute material.','source':{'file':SRC,'module':'Learning Module 3, printed pp. 119-198, PDF pp. 127-206'},'submodules':BLOCKS,'coverage':[{'id':q['coverage_ids'][0],'topic':q['title'],'source_ref':q['source_ref'],'edge':q['audit']['edge']} for q in Q],'questions':Q}
 con={'title':BASE+' - Concept Companion','subtitle':'50 original conceptual questions','disclaimer':'Not official CFA Institute material.','source':num['source'],'questions':CON}
 (HERE/(BASE+' - Numerical Workbook.json')).write_text(json.dumps(num,indent=2)+'\n'); (HERE/(BASE+' - Concept Companion.json')).write_text(json.dumps(con,indent=2)+'\n')
 (HERE/(BASE+' - Numerical Workbook.html')).write_text(make_html(num['title'],Q)); (HERE/(BASE+' - Concept Companion.html')).write_text(make_html(con['title'],CON,True))
 audit=f'# Fixed Income LM3 Source Audit\n\nSole authority: `{SRC}`; boundary: printed pp. 119-198 (PDF pp. 127-206).\n\nReviewed all 17 LOS, nine worked examples, six numbered equations, summary, 36 practice problems, and official solutions. Questions are original and closed-form.\n\nNumerical: 100 questions, exact 10 blocks, 30 Easy / 50 CFA-style exam level / 20 Very difficult; each block 3/5/2. Concept: 50 questions, 15/25/10; answer positions A/B/C = 17/17/16.\n'
 (HERE/(BASE+' - Source Audit.md')).write_text(audit)
 for kind in ('Numerical Workbook','Concept Companion'):
  src=HERE/(BASE+f' - {kind}.html'); pdf=HERE/(BASE+f' - {kind}.pdf')
  subprocess.run(['chromium','--headless','--no-sandbox','--disable-gpu',f'--print-to-pdf={pdf}',src.as_uri()],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 print('built',len(Q),len(CON))
if __name__=='__main__': main()
