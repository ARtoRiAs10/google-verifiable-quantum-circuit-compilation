import sys,pickle,random
from collections import Counter
import numpy as np
sys.path.insert(0,'/tmp/qcc_out/kickmix_engine'); import kickmix as km
ir=pickle.load(open('/tmp/slot0_ir.pkl','rb'))
nodes=ir['nodes']; N=1219; MASK=(1<<N)-1
# factor funcs: initial variables: 0..10 addr bits, 11 const, 12+k nodes
def addr_vec(i):
 # address a row 0..1218 => bit i
 v=0
 for a in range(N):
  if (a>>i)&1: v|=1<<a
 return v
base_funcs=[addr_vec(i) for i in range(11)]+[MASK] # const
# node functions evaluate sequentially
node_funcs=[]
def eval_mask(m):
 v=0
 while m:
  b=(m&-m).bit_length()-1; m&=m-1
  if b<12: v^=base_funcs[b]
  else: v^=node_funcs[b-12]
 return v&MASK
# to evaluate nodes we need controls; order k ensures earlier only; compute base
for n in nodes:
 A=eval_mask(n['A']); B=eval_mask(n['B']); node_funcs.append(A&B)
# verify baseline outputs match table npz
wtab=np.load('/tmp/qcc_newout/picks92/factorizations/92b0162b6037.npz')['angle_words'].astype(int)[:N,:5]
out_base=[]
for q in range(11,46):
 m=ir['word_masks'][q]
 # evaluate then extract bit q-11 for each row
 out_base.append(eval_mask(m))
# compare table bits
err=0
for a in range(N):
 z=[out_base[j]>>a&1 for j in range(35)]
 for word in range(5):
  for b in range(7):
   if z[word*7+b]!=((int(wtab[a,word])>>b)&1): err+=1
print('baseline output bit errors vs table',err)
# params
sum2d=sum(2*n.get('d',0) for n in nodes) if 'd' in nodes[0] else None
# get d from /tmp? recompute rank not stored in ir; load task1 nodes? Use earlier value load from npz? Actually extract nodes no d; compute d if missing? Use saved /tmp/slot0_nodes.npz
arr=np.load('/tmp/slot0_nodes.npz')['nodes']; ds=arr[:,4].astype(int)
sum2d=int(sum(2*ds))
fanout_all=len(nodes)*35
basebits=35*12
params=sum2d+fanout_all+basebits
constraints=N*35
act_fan=sum(x.bit_count() for x in ir['node_fanout'])
act_base=sum((ir['word_masks'][q]&0xfff).bit_count() for q in range(11,46))
act_ctrl=sum(n['A'].bit_count()+n['B'].bit_count() for n in nodes)
print('sum d',sum(ds),'sum2d',sum2d,'fanout_all',fanout_all,'basebits',basebits,'params',params,'constraints',constraints,'ratio',params/constraints)
print('actual nonzero coefficients ctrl/fanout/base',act_ctrl,act_fan,act_base,'actual params',act_ctrl+act_fan+act_base,'ratio_actual',(act_ctrl+act_fan+act_base)/constraints)
# perturbation sampling
rng=random.Random(0)
def outputs_from(node_funcs):
 outs=[]
 for q in range(11,46):
  m=ir['word_masks'][q]; v=0
  # eval directly using funcs
  while m:
   b=(m&-m).bit_length()-1; m&=m-1
   v ^= base_funcs[b] if b<12 else node_funcs[b-12]
  outs.append(v&MASK)
 return outs
# baseline outputs already
# map node truth table function ints
base_node_funcs=node_funcs[:]
# recompute downstream nodes after changed node k using original masks but updated node funcs
def recompute_from(k):
 nf=base_node_funcs[:]
 # node k recompute using modified controls? We handle caller directly
 return nf
# sample control flips: pick random node k and nonzero coeff bit in A or B; perturb mask; recompute node k then all later nodes
def run_pert_ctrl(k,side,bit):
 # evaluate controls for node k with modified mask; then all downstream nodes using modified node_funcs for vars >=12
 nf=base_node_funcs[:]
 for j in range(k,len(nodes)):
  n=nodes[j]
  mA=n['A'] ^ ((1<<bit) if (j==k and side=='A') else 0)
  mB=n['B'] ^ ((1<<bit) if (j==k and side=='B') else 0)
  def ev(m):
   v=0
   while m:
    b=(m&-m).bit_length()-1; m&=m-1
    v ^= base_funcs[b] if b<12 else nf[b-12]
   return v&MASK
  nf[j]=ev(mA)&ev(mB)
 # outputs
 changed=0
 for q in range(11,46):
  m=ir['word_masks'][q]; v=0
  while m:
   b=(m&-m).bit_length()-1; m&=m-1
   v ^= base_funcs[b] if b<12 else nf[b-12]
  changed += (v^out_base[q-11]).bit_count()
 return changed
# sample 200 control coeff flips from actual nonzero bits
samples=[]
for _ in range(120):
 k=rng.randrange(len(nodes)); side=rng.choice(['A','B'])
 m=nodes[k][side]
 bits=[b for b in range(12+k) if (m>>b)&1]
 if not bits: continue
 bit=rng.choice(bits)
 samples.append(run_pert_ctrl(k,side,bit))
print('ctrl perturb samples',len(samples),'avg changed output constraint bits',np.mean(samples),'median',np.median(samples),'min',min(samples),'max',max(samples),'frac',np.mean(samples)/constraints,'zero',sum(x==0 for x in samples))
# fanout bit flips: sample all? random 120 node,word bits
fs=[]
for _ in range(120):
 k=rng.randrange(len(nodes)); j=rng.randrange(35)
 fs.append(node_funcs[k].bit_count()) # flipping adds/removes node function on this output bit rows
print('fanout perturb avg changed constraint bits',np.mean(fs),'median',np.median(fs),'frac',np.mean(fs)/constraints)
# base affine flip samples addr/const bit
bs=[]
for _ in range(60):
 j=rng.randrange(35); b=rng.randrange(12)
 bs.append(base_funcs[b].bit_count())
print('base affine perturb avg changed bits',np.mean(bs),'frac',np.mean(bs)/constraints)
# total redundancy: avg output changes per param flip vs constraint bits
print('avg perturb effect overall approx', (np.mean(samples)+np.mean(fs)+np.mean(bs))/3)
