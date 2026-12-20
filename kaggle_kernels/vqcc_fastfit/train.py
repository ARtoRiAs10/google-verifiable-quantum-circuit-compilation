import os,sys,glob,re,subprocess,time,shutil,json,math
from pathlib import Path
import numpy as np
import jax, jax.numpy as jnp, optax
jax.config.update('jax_enable_x64', False)
# locate inputs
starter=Path(glob.glob('/kaggle/input/**/df_thc_sga.py',recursive=True)[0]).parents[1]
data=Path(glob.glob('/kaggle/input/competitions/**/verifiers/dfthcsos/FeMoCo76o113e.fcidump',recursive=True)[0]).parent
msrc=Path(glob.glob('/kaggle/input/**/msrc/fastfit.py',recursive=True)[0]).parent
fit=Path(glob.glob('/kaggle/input/**/chem/fit.py',recursive=True)[0])
for p in [str(starter), str(data), str(msrc)]:
    if p not in sys.path: sys.path.insert(0,p)
R,B,C=20,45,19
print('starter',starter,'data',data,'msrc',msrc,'shape',R,B,C,'devices',jax.devices(),flush=True)
# run seed if needed
out=Path('/kaggle/working/fit_out'); out.mkdir(parents=True,exist_ok=True)
seedf=out/'seed.npz'
if not seedf.exists():
    src=fit.read_text()
    src=re.sub(r"KIT = os\.environ\.get\('STARTER'.*",f"KIT = {str(starter)!r}",src)
    src=re.sub(r"DATA = '/home/agent/.*'",f"DATA = {str(data)!r}",src)
    Path('/tmp/fit_local.py').write_text(src)
    cmd=[sys.executable,'-u','/tmp/fit_local.py',str(out),str(R),str(B),str(C),'--starts','40','--lbfgs','0','--adam','0']
    print('SEED',' '.join(cmd),flush=True); subprocess.run(cmd,check=True)
z=np.load(seedf); U0=np.asarray(z['U'],np.float32); w0=np.asarray(z['W'],np.float32)
# setup problem
from dfthc.train_df_thc_sga import Initialize
import fastfit
ref=Initialize(str(data/'FeMoCo76o113e.fcidump'),-22140.27335)
with np.load(data/'FeMoCo76o113e.fixed_shifts.npz') as sd:
    frozen={'Hsym_lower':jnp.asarray(sd['Hsym_lower'],jnp.float32),'H1_I':jnp.asarray(sd['H1_I'],jnp.float32)}
prob=fastfit.problem(ref,frozen,jnp.float32)
kappa=2e-5
def obj(p):
    e2=fastfit.error2(p['U'],p['w'],prob)
    D=0.5*jnp.sum(jnp.sum(jnp.abs(p['w']),axis=1)**2 - jnp.sum(p['w'],axis=1)**2)
    return e2 + kappa*D
eval_e2=jax.jit(lambda p: fastfit.error2(p['U'],p['w'],prob))
opt=optax.lbfgs(memory_size=30)
vg=optax.value_and_grad_from_state(obj)
@jax.jit
def run(p,state):
    def body(_,carry):
        pp,s=carry
        v,g=vg(pp,state=s)
        upd,s=opt.update(g,s,pp,value=v,grad=g,value_fn=obj)
        return optax.apply_updates(pp,upd),s
    return jax.lax.fori_loop(0,chunk,body,(p,state))
chunk=100
params={'U':jnp.asarray(U0),'w':jnp.asarray(w0)}
state=opt.init(params)
t0=time.time(); it=0; best=1e9; bestp=None
max_iters=int(os.environ.get('MAX_ITERS','120000')); max_sec=float(os.environ.get('MAX_SEC','3600'))
while it<max_iters and time.time()-t0<max_sec:
    params,state=run(params,state); it+=chunk
    e2=float(eval_e2(params)); best=min(best,e2)
    if it%2000==0 or e2<0.013:
        U=np.asarray(params['U'],np.float64); w=np.asarray(params['w'],np.float64)
        U=U/np.linalg.norm(U,axis=2,keepdims=True)
        np.savez(out/'fit_fast.npz',U=U,W=w,H2_I=w.sum(axis=1))
        print(f'iter {it} e2 {1e3*e2:.3f} mHa best {1e3*best:.3f} time {time.time()-t0:.0f}s',flush=True)
        bestp=params
    if e2<0.012: break
U=np.asarray(params['U'],np.float64); w=np.asarray(params['w'],np.float64); U=U/np.linalg.norm(U,axis=2,keepdims=True)
np.savez(out/'fit_fast.npz',U=U,W=w,H2_I=w.sum(axis=1))
print('DONE',out/'fit_fast.npz','e2',1e3*float(eval_e2(params)),'time',time.time()-t0,flush=True)
