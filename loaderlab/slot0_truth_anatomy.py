import re,sys,json
from collections import Counter,defaultdict
import numpy as np
sys.path.insert(0,'/tmp/qcc_out/kickmix_engine'); import kickmix as km
c=km.Circuit.from_file('/tmp/qcc_newout/cur_extract/dfthcsos/angle_k_0.kmb')
lines=str(c).splitlines(); N=2048; ALL=(1<<N)-1
w=[0]*c.num_qubits
for i in range(11): w[i]=sum(1<<a for a in range(N) if (a>>i)&1)
# symbolic word masks over product terms; and simulation ints
wm=[0]*c.num_qubits # only word/selection symbolic? word bits 11..45 masks; selection0..10 masks0 maybe
num_words=0
ccx=[]; hmr=[]; xs=[]; gi=0; hist=Counter()
# We'll assign product id to every word-target CCX; actually only those target word bits 11..45
word_ccx=[]; ws_ccx=[]
control_in_word=0; control_in_ws=0; control_in_sel=0
# record ws creation and hmr clearing matching target wire order
for ln in lines:
 if ln.startswith(('APPEND_TO_REGISTER','REGISTER')): continue
 toks=ln.split(); kind=toks[0]; cond=' if ' in ln
 if kind=='X':
  q=int(toks[1][1:]); w[q]^=ALL; xs.append((gi,q,cond)); hist[kind]+=1
 elif kind=='CX':
  if not cond:
   a,b=int(toks[1][1:]),int(toks[2][1:]); w[b]^=w[a]
   # symbolic word masks if a or b word/selection? track all q<46 linear combinations of product vars
   wm[b]^=wm[a]
  hist[kind]+=1
 elif kind=='CCX':
  if cond: continue
  a,b,t=map(lambda s:int(s[1:]),toks[1:4]); A=w[a];B=w[b];P=A&B
  for cc in (a,b):
   if cc<11: control_in_sel+=1
   elif cc<46: control_in_word+=1
   else: control_in_ws+=1
  if t>=46:
   assert w[t]==0
   ws_ccx.append({'i':len(ccx),'gate_idx':gi,'a':a,'b':b,'t':t,'popA':bin(A).count('1'),'popB':bin(B).count('1'),'popP':bin(P).count('1')})
  else:
   pid=len(word_ccx)
   word_ccx.append({'i':len(ccx),'gate_idx':gi,'a':a,'b':b,'t':t,'popA':bin(A).count('1'),'popB':bin(B).count('1'),'popP':bin(P).count('1')})
   wm[t]^=1<<pid
  ccx.append({'gate_idx':gi,'target_word':t<46,'t':t})
  w[t]^=P; hist[kind]+=1
 elif kind=='HMR':
  q=int(toks[1][1:]); assert q>=46; hmr.append({'gate_idx':gi,'q':q,'val_pop':bin(w[q]).count('1')}); w[q]=0; hist[kind]+=1
 else:
  hist[kind]+=1
 gi+=1
print('controls counts sel/ws/word',control_in_sel,control_in_ws,control_in_word)
print('ws ccx per wire==hmr per wire?',Counter(e['t'] for e in ws_ccx)==Counter(h['q'] for h in hmr))
print('ws/HMR per-wire diffs',{(q):(Counter(e['t'] for e in ws_ccx)[q],Counter(h['q'] for h in hmr)[q]) for q in sorted(set(Counter(e['t'] for e in ws_ccx))|set(Counter(h['q'] for h in hmr))) if Counter(e['t'] for e in ws_ccx)[q]!=Counter(h['q'] for h in hmr)[q]})
# output product supports from symbolic word masks
masks={q:wm[q] for q in range(11,46)}
# make sure no product variable beyond97; each output bits mask
support=Counter()
for q,m in masks.items():
 for pid in range(len(word_ccx)):
  if (m>>pid)&1: support[pid]+=1
print('num word products',len(word_ccx),'product output support counts histogram',Counter(support.values()))
print('total incidences',sum(support.values()),'avg bits/product',sum(support.values())/len(word_ccx),'max',max(support.values()))
print('zero support products',sum(1 for pid in range(len(word_ccx)) if support[pid]==0))
# verify all35 outputs mask nonzero
print('output bits with zero mask',[q for q,m in masks.items() if m==0])
# product term P truth table distinct and is each independent? express in primitive? already earlier all? Check rank of word product functions
# X usage
print('X events',len(xs),xs)
# ws lifetime stats in gates and ops
bywire=defaultdict(list)
for e in ws_ccx: bywire[e['t']].append(('c',e['gate_idx']))
for h in hmr: bywire[h['q']].append(('h',h['gate_idx']))
lifes=[]; open_={}
for q in bywire:
 for typ,gi0 in sorted(bywire[q],key=lambda x:x[1]):
  if typ=='c': open_[q]=gi0
  else:
   lifes.append(gi0-open_.pop(q))
print('lifetimes gate-index min/median/max/sum/avg',min(lifes),sorted(lifes)[len(lifes)//2],max(lifes),sum(lifes),sum(lifes)/len(lifes))
# max live workspace by event processing
cur=Counter(); maxlive=0; live_trace=Counter()
for q in bywire:
 pass
events=sorted([(e['gate_idx'],1,e['t']) for e in ws_ccx]+[(h['gate_idx'],-1,h['q']) for h in hmr])
live=0
for gi0,d,q in events:
 live+=d; maxlive=max(maxlive,live); live_trace[live]+=1
print('live workspace creations max',maxlive,'final',live,'distribution',dict(sorted(live_trace.items())))
# word target counts
print('word targets counter',Counter(e['t'] for e in word_ccx))
# number of distinct AND product functions ws vs ws; rank already; compute distinct count
print('distinct ws targets reused slots',len(set(e['t'] for e in ws_ccx)))
# controls support over prior primitives stats from previous output avg; save report
rep={'N_valid':1219,'N_total':2048,'qubits':c.num_qubits,'CCX_total':len(ccx),'ws_CCX':len(ws_ccx),'word_CCX':len(word_ccx),'HMR':len(hmr),'X':len(xs),'X_events':xs,'controls_sel':control_in_sel,'controls_ws':control_in_ws,'controls_word':control_in_word,'max_live_ws':maxlive,'lifetime_gate_median':sorted(lifes)[len(lifes)//2],'lifetime_gate_max':max(lifes),'product_support_hist':dict(Counter(support.values())),'product_support_avg':sum(support.values())/len(word_ccx),'word_targets':dict(Counter(e['t'] for e in word_ccx))}
print(json.dumps(rep,indent=2))
