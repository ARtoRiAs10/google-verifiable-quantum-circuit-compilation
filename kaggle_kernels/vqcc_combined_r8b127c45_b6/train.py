import os,sys,glob,time,json,subprocess,shutil,zipfile
from pathlib import Path
import numpy as np
import jax, jax.numpy as jnp, optax

def find(pattern, must=None):
    hits=sorted(glob.glob('/kaggle/input/**/'+pattern,recursive=True))
    if must: hits=[h for h in hits if must in h]
    if not hits: raise FileNotFoundError(pattern)
    return Path(hits[0])

comp_ver=Path(glob.glob('/kaggle/input/**/verifiers/dfthcsos',recursive=True)[0])
COMP=comp_ver.parents[1]
starter_file=find('df_thc_sga.py')
STARTER=starter_file.parents[1]
msrc=find('fastfit.py').parent
warm=find('polished_af_9x127x45.npz')
picks_py=find('vqcc_picks.py')
for p in [str(msrc),str(STARTER),str(COMP/'verifiers')]:
    if p not in sys.path: sys.path.insert(0,p)
os.environ['DFTHC_DATA']=str(COMP)
os.environ['DFTHC_STARTER']=str(STARTER)
print('paths',COMP,STARTER,msrc,warm,picks_py,'devices',jax.devices(),flush=True)
WORK=Path('/kaggle/working'); WORK.mkdir(exist_ok=True)
T0=time.time()

# ---------- Stage 1: warm seed rank8 fade + continuous fit (R8 B127 C45) ----------
z=np.load(warm)
U0=np.asarray(z['U'],np.float32); W0=np.asarray(z['W'],np.float32)
with np.load(COMP/'verifiers/dfthcsos/FeMoCo76o113e.fixed_shifts.npz') as sd:
    H1_I=np.array(sd['H1_I']); Hsym=np.array(sd['Hsym_lower'])
import fastfit
from dfthc.train_df_thc_sga import Initialize
ref=Initialize(str(COMP/'verifiers/dfthcsos/FeMoCo76o113e.fcidump'),-22140.27335)
ref={k:(jnp.asarray(v,jnp.float32) if hasattr(v,'dtype') and jnp.issubdtype(v.dtype,jnp.floating) else v) for k,v in ref.items()}
with np.load(COMP/'verifiers/dfthcsos/FeMoCo76o113e.fixed_shifts.npz') as sd:
    frozen={'Hsym_lower':jnp.asarray(sd['Hsym_lower'],jnp.float32),'H1_I':jnp.asarray(sd['H1_I'],jnp.float32)}
prob=fastfit.problem(ref,frozen,jnp.float32)
kappa=5e-5
def dpen(w): return 0.5*jnp.sum(jnp.sum(jnp.abs(w),axis=1)**2-jnp.sum(w,axis=1)**2)
ug=U0/np.maximum(np.linalg.norm(U0,axis=2,keepdims=True),1e-15)
gram=np.einsum('rbp,rdp->rbd',ug,ug)**2
imp=np.einsum('rbc,rbd,rdc->r',W0,gram,W0)
drop=int(np.argmin(imp)); keep=[r for r in range(U0.shape[0]) if r!=drop]
R,B,C=W0.shape
print('rank importance',imp.tolist(),'drop',drop,flush=True)
params={'U':jnp.asarray(U0),'w':jnp.asarray(W0)}
max_stage1=float(os.environ.get('MAX_STAGE1','1500'))
t1=time.time()
def run_stage(params, mask_np, iters, chunk=100):
    mask_c=jnp.asarray(mask_np,dtype=jnp.float32)
    f=lambda q: fastfit.error2(q['U'],q['w']*mask_c,prob)+kappa*dpen(q['w']*mask_c)
    opt=optax.lbfgs(memory_size=30); vg=optax.value_and_grad_from_state(f); st=opt.init(params)
    @jax.jit
    def run(pp,s):
        def body(_,carry):
            q,ss=carry; v,g=vg(q,state=ss); upd,ss=opt.update(g,ss,q,value=v,grad=g,value_fn=f)
            return optax.apply_updates(q,upd),ss
        return jax.lax.fori_loop(0,chunk,body,(pp,s))
    done=0
    while done<iters and time.time()-t1<max_stage1:
        params,st=run(params,st); done+=chunk
        if done%1000==0 or done==iters:
            e2=float(jax.jit(lambda U,w,m: fastfit.error2(U,w*m,prob))(params['U'],params['w'],mask_c))
            print(f'stage fade mask={float(mask_np[drop]):.2f} it={done} e2={1e3*e2:.3f}mHa t={time.time()-t1:.0f}s',flush=True)
    return params
mask=np.ones((R,1,1),np.float32)
for frac,steps in [(0.8,1800),(0.6,1800),(0.4,2200),(0.2,2200),(0.05,2200),(0.0,2200)]:
    if time.time()-t1>=max_stage1: break
    mask[:]=1.0; mask[drop]=frac
    params=run_stage(params,mask,steps)
# slice out dropped rank
Un=np.asarray(params['U']); wn=np.asarray(params['w']); keep_arr=np.asarray(keep,dtype=np.int32)
U=Un[keep_arr]; w=wn[keep_arr]; params={'U':jnp.asarray(U),'w':jnp.asarray(w)}
mask=np.ones((U.shape[0],1,1),np.float32); R=U.shape[0]
eval_e2=jax.jit(lambda U,w: fastfit.error2(U,w,prob))
def save_cont(tag):
    Un=np.asarray(params['U'],np.float64); wn=np.asarray(params['w'],np.float64)
    Un=Un/np.maximum(np.linalg.norm(Un,axis=2,keepdims=True),1e-15)
    np.savez(WORK/'fit_cont.npz',U=Un,W=wn,H2_I=wn.sum(axis=1),H1_I=H1_I,Hsym_lower=Hsym)
    e2=float(eval_e2(params['U'],params['w']))
    print('SAVE_CONT',tag,'e2_mHa',1e3*e2,'t',time.time()-t1,flush=True)
    return e2
while time.time()-t1<max_stage1:
    params=run_stage(params,mask,2000)
    e2=float(eval_e2(params['U'],params['w']))
    print('continuous it',round(time.time()-t1),'e2_mHa',1e3*e2,flush=True)
    if e2<0.0105: break
e2_cont=save_cont('final')
json.dump({'stage':'cont','e2_mHa':1e3*e2_cont,'drop':drop,'time':time.time()-t1},open(WORK/'stage1.json','w'),indent=2)
if e2_cont>0.019:
    print('STOP continuous e2 too high',e2_cont,flush=True); sys.exit(0)

# ---------- Stage 2: progressive brot6 quantization ----------
env=os.environ.copy(); env['DFTHC_DATA']=str(COMP); env['DFTHC_STARTER']=str(STARTER); env['PYTHONUNBUFFERED']='1'
qcmd=[sys.executable,'-u',str(msrc/'quantize.py'),str(WORK/'fit_cont.npz'),str(WORK/'quantized.npz'),'--brot','6',
      '--smart','--kappa','2e-5','--probes','8','--stage-steps','1200','--final-steps','3500',
      '--lr-theta','5e-4','--lr-w','3e-4','--lbfgs-until','0.3','--lbfgs-iters','1500']
print('RUN QUANTIZE',' '.join(qcmd),flush=True)
tq=time.time()
try:
    r=subprocess.run(qcmd,env=env,timeout=2300)
    print('quantize rc',r.returncode,'time',time.time()-tq,flush=True)
except subprocess.TimeoutExpired:
    print('quantize timeout',flush=True)
if not (WORK/'quantized.npz').exists(): print('NO quantized.npz',flush=True); sys.exit(0)

# ---------- Stage 3: refine + refit weights ----------
for cmd in [
    [sys.executable,'-u',str(msrc/'refine.py'),str(WORK/'quantized.npz'),str(WORK/'refined.npz'),'--brot','6','--rounds','2','--margin','0.0005','--maxiter','1500'],
    [sys.executable,'-u',str(msrc/'refit_weights.py'),str(WORK/'refined.npz'),str(WORK/'final.npz'),'--target','19.9','--margin','0.0005','--maxiter','1500','--rounds','2'],
]:
    print('RUN',' '.join(cmd),flush=True)
    try:
        r=subprocess.run(cmd,env=env,timeout=1200); print('rc',r.returncode,flush=True)
    except subprocess.TimeoutExpired: print('timeout',flush=True)
if not (WORK/'final.npz').exists():
    # fallback to refined
    if (WORK/'refined.npz').exists(): shutil.copyfile(WORK/'refined.npz',WORK/'final.npz')
    else: print('NO final.npz',flush=True); sys.exit(0)

# ---------- Stage 4: build tensorqrom circuits + official verify (shots=1) ----------
bcmd=[sys.executable,'-u',str(msrc/'build.py'),str(WORK/'final.npz'),str(WORK/'built'),'--brot','6','--qrom','tensor','--shots','1','--json',str(WORK/'build_result.json')]
print('RUN BUILD',' '.join(bcmd),flush=True)
try:
    r=subprocess.run(bcmd,env=env,timeout=1200); print('build rc',r.returncode,flush=True)
except subprocess.TimeoutExpired: print('build timeout',flush=True)
res=None
if (WORK/'build_result.json').exists(): res=json.load(open(WORK/'build_result.json'))
print('BUILD_RESULT',res,flush=True)
if not res or 'score' not in res: print('BUILD FAIL',flush=True); sys.exit(0)

# ---------- Stage 5: compare portfolio and package if improved ----------
sys.path.insert(0,str(picks_py.parent)); import vqcc_picks as vp
picks=vp.best_all()
# use latest public picks cost if available else list
inv_cost=picks['invsqrt']['ranking_cost']; dqi_cost=picks['dqi']['ranking_cost']
chem_cost=res['score']
refs={'invsqrt':2076774.233715282,'dqi':24439463583672.93,'chemistry':3355599588.3155365}
gm=(refs['invsqrt']/inv_cost*refs['dqi']/dqi_cost*refs['chemistry']/chem_cost)**(1/3)
base_gm=33.6482383976
print('CANDIDATE chem_cost',chem_cost,'gm',gm,'base',base_gm,flush=True)
out={'chem':res,'inv_cost':inv_cost,'dqi_cost':dqi_cost,'gm':gm,'base_gm':base_gm,'improves':bool(gm>base_gm)}
json.dump(out,open(WORK/'result.json','w'),indent=2,default=float)
if gm>base_gm:
    asm=WORK/'assembled'; shutil.rmtree(asm,ignore_errors=True); asm.mkdir()
    vp.copy_task('invsqrt',asm,picks['invsqrt']); vp.copy_task('dqi',asm,picks['dqi'])
    cd=asm/'dfthcsos'; cd.mkdir(exist_ok=True)
    for f in (WORK/'built').glob('angle_k_*.kmb'): shutil.copyfile(f,cd/f.name)
    shutil.copyfile(WORK/'built/submission.npz',cd/'submission.npz')
    members=['invsqrt.kmb','dqi.kmb']+sorted(f'dfthcsos/{p.name}' for p in cd.iterdir())
    zpath=WORK/'submission.zip'
    with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED) as zf:
        for m in members: zf.write(asm/m,m)
    print('WROTE',zpath,'members',len(members),flush=True)
print('DONE total time',time.time()-T0,flush=True)
