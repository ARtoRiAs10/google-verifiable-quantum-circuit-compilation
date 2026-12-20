import sys,json
from collections import Counter,defaultdict
import numpy as np
sys.path.insert(0,'/tmp/qcc_out/kickmix_engine'); import kickmix as km
c=km.Circuit.from_file('/tmp/qcc_newout/cur_extract/dfthcsos/angle_k_0.kmb')
lines=str(c).splitlines(); N=2048; ALL=(1<<N)-1
MASK=(1<<1219)-1
w=[0]*c.num_qubits
for i in range(11): w[i]=sum(1<<a for a in range(N) if (a>>i)&1)
# rank helper over 1219-bit ints
def rank_vecs(vecs):
 piv={}
 for v in vecs:
  x=v&MASK
  while x:
   p=x.bit_length()-1
   if p in piv: x^=piv[p]
   else: piv[p]=x; break
 return len(piv)
def span_contains(basis_vecs, v):
 piv={}
 for z in basis_vecs:
  x=z&MASK
  while x:
   p=x.bit_length()-1
   if p in piv: x^=piv[p]
   else: piv[p]=x; break
 x=v&MASK
 while x:
  p=x.bit_length()-1
  if p in piv: x^=piv[p]
  else: return False
 return True
# Also full symbolic extraction over raw primitives? Here rank current wire values is d_t.
# Track all events and HMR survival.
events=[]; gi=0; ccx_nodes=[]; cur_dims=[]
hmr_survival=[]; node_funcs=[] # each AND node truth table (workspace+word)
# Keep track of workspace wire last creation function maybe for HMR survival question
last_ws_func={}
for ln in lines:
 if ln.startswith(('APPEND_TO_REGISTER','REGISTER')): continue
 toks=ln.split(); kind=toks[0]; cond=' if ' in ln
 if kind=='X':
  if not cond: w[int(toks[1][1:])]^=ALL
 elif kind=='CX':
  if not cond:
   a,b=int(toks[1][1:]),int(toks[2][1:]); w[b]^=w[a]
 elif kind=='CCX':
  if cond: continue
  a,b,t=map(lambda s:int(s[1:]),toks[1:4]); A=w[a];B=w[b];P=A&B
  eligible=[w[q] for q in list(range(11))+list(range(46,128))]
  d=rank_vecs(eligible)
  # count prior node functions individually representable in current eligible span
  # maybe expensive; only check every? do all 244*244 ~60k*rank ~ okay but big; skip or optimize
  node_id=len(ccx_nodes)
  ccx_nodes.append({'node':node_id,'gate_idx':gi,'is_ws':t>=46,'a':a,'b':b,'t':t,'d':d,'P':P,'A':A,'B':B})
  if t>=46:
   assert w[t]==0
   last_ws_func[t]=(node_id,P)
  w[t]^=P
 elif kind=='HMR':
  q=int(toks[1][1:])
  # before clearing, get value and test if independent of other eligible wires
  val=w[q]
  others=[w[j] for j in list(range(11))+list(range(46,128)) if j!=q]
  survives=span_contains(others,val)
  # was this wire's value equal to last ws creation function? or combination
  func_before=w[q]
  w[q]=0
  hmr_survival.append({'gate_idx':gi,'q':q,'survives':survives,'val_pop':bin(val&MASK).count('1'),'matches_last_ws': last_ws_func.get(q,(None,None))[1]==func_before})
 gi+=1
print('nodes',len(ccx_nodes),'ws',sum(e['is_ws'] for e in ccx_nodes),'word',sum(not e['is_ws'] for e in ccx_nodes))
for typ,arr in [('all',ccx_nodes),('ws',[e for e in ccx_nodes if e['is_ws']]),('word',[e for e in ccx_nodes if not e['is_ws']])]:
 ds=[e['d'] for e in arr]; print(typ,'d_t min/med/avg/max',min(ds),np.median(ds),np.mean(ds),max(ds),'hist',Counter(ds).most_common(12))
# Parameters
sum2d=sum(2*e['d'] for e in ccx_nodes)
fan=97*35
constraints=1219*35
print('sum 2*d_t',sum2d,'avg2d',sum2d/244,'fanout bits',fan,'base+fan',sum2d+fan,'ratio',(sum2d+fan)/constraints)
# HMR survival stats
print('HMR events',len(hmr_survival),'survives embedded',sum(h['survives'] for h in hmr_survival),'lost',sum(not h['survives'] for h in hmr_survival),'matches_last_ws',sum(h['matches_last_ws'] for h in hmr_survival))
# save nodes minimal
np.savez('/tmp/slot0_nodes.npz', nodes=np.array([[e['node'],e['gate_idx'],int(e['is_ws']),e['t'],e['d']] for e in ccx_nodes]))
# primitive reachability check: compute current eligible span dimension removed vs original nodes reachable?
# We can compute symbolic relation of every node to original addr+node primitives? Instead for each node function P check if it lies in span of current eligible wires BEFORE creation (should controls A,B do not include P; P new independent likely). And after creation count rank changes.
