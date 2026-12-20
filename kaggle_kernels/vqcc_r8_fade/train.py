import os,sys,glob,time
from pathlib import Path
import numpy as np
import jax, jax.numpy as jnp, optax
jax.config.update('jax_enable_x64', False)
starter=Path(glob.glob('/kaggle/input/**/df_thc_sga.py',recursive=True)[0]).parents[1]
data=Path(glob.glob('/kaggle/input/competitions/**/verifiers/dfthcsos/FeMoCo76o113e.fcidump',recursive=True)[0]).parent
msrc=Path(glob.glob('/kaggle/input/**/fastfit.py',recursive=True)[0]).parent
seedp=Path(glob.glob('/kaggle/input/**/polished_af_9x127x45.npz',recursive=True)[0])
for p in [str(starter),str(data),str(msrc)]:
    if p not in sys.path: sys.path.insert(0,p)
import fastfit
from dfthc.train_df_thc_sga import Initialize
print('starter',starter,'data',data,'msrc',msrc,'seed',seedp,'devices',jax.devices(),flush=True)
out=Path('/kaggle/working/fit_out'); out.mkdir(parents=True,exist_ok=True)
z=np.load(seedp); U0=np.asarray(z['U'],np.float32); W0=np.asarray(z['W'],np.float32)
with np.load(data/'FeMoCo76o113e.fixed_shifts.npz') as sd:
    H1_I=np.array(sd['H1_I']); Hsym=np.array(sd['Hsym_lower'])
# grow one copy 45 -> 46 with tiny random weights
rng=np.random.default_rng(42); R,B,C0=W0.shape
if C0<46:
    extra=1e-4*rng.standard_normal((R,B,46-C0)).astype(np.float32)
    W0=np.concatenate([W0,extra],axis=2)
C=W0.shape[2]
print('loaded',U0.shape,W0.shape,flush=True)
ref=Initialize(str(data/'FeMoCo76o113e.fcidump'),-22140.27335)
ref={k:(jnp.asarray(v,jnp.float32) if hasattr(v,'dtype') and jnp.issubdtype(v.dtype,jnp.floating) else v) for k,v in ref.items()}
with np.load(data/'FeMoCo76o113e.fixed_shifts.npz') as sd:
    frozen={'Hsym_lower':jnp.asarray(sd['Hsym_lower'],jnp.float32),'H1_I':jnp.asarray(sd['H1_I'],jnp.float32)}
prob=fastfit.problem(ref,frozen,jnp.float32)
kappa=5e-5
def dpen(w):
    return 0.5*jnp.sum(jnp.sum(jnp.abs(w),axis=1)**2-jnp.sum(w,axis=1)**2)
def build_opt_and_run(p,mask,iters,chunk=100):
    opt=optax.lbfgs(memory_size=30); vg=optax.value_and_grad_from_state(lambda q: fastfit.error2(q['U'],q['w']*mask,prob)+kappa*dpen(q['w']*mask))
    @jax.jit
    def run(pp,st,mask_):
        def body(_,carry):
            q,s=carry; v,g=vg(q,state=s); upd,s=opt.update(g,s,q,value=v,grad=g,value_fn=lambda qq: fastfit.error2(qq['U'],qq['w']*mask_,prob)+kappa*dpen(qq['w']*mask_)); return optax.apply_updates(q,upd),s
        # mask is closed-over jnp constant, re-jit when changed via arg
        return jax.lax.fori_loop(0,chunk,body,(pp,st))
    # simpler: rebuild jitted per mask via default argument closure? use mask as constant captured in a factory
    return None
# compute rank importance
ug=U0/np.maximum(np.linalg.norm(U0,axis=2,keepdims=True),1e-15)
gram=np.einsum('rbp,rdp->rbd',ug,ug)**2
imp=np.einsum('rbc,rbd,rdc->r',W0,gram,W0)
drop=int(np.argmin(imp)); keep=np.array([r for r in range(R) if r!=drop])
print('rank importance',imp.tolist(),'dropping',drop,flush=True)
# state/params
params={'U':jnp.asarray(U0),'w':jnp.asarray(W0)}
eval_e2=jax.jit(lambda U,w,m: fastfit.error2(U,w*m,prob))
t0=time.time(); last_save=0; best=1e9
def save(tag,U,w):
    U=np.asarray(U,np.float64); w=np.asarray(w,np.float64); U=U/np.maximum(np.linalg.norm(U,axis=2,keepdims=True),1e-15)
    np.savez(out/'fit_r8b127c46.npz',U=U,W=w,H2_I=w.sum(axis=1),H1_I=H1_I,Hsym_lower=Hsym)
    print('SAVED',tag,'time',round(time.time()-t0,1),flush=True)
max_sec=float(os.environ.get('MAX_SEC','4800'))
# fade rank group by scaling mask; use Adam-free optax lbfgs restarted each stage
def run_stage(params, mask_np, iters, chunk=100, stop_sec=None):
    mask_c=jnp.asarray(mask_np,dtype=jnp.float32)
    f=lambda q: fastfit.error2(q['U'],q['w']*mask_c,prob)+kappa*dpen(q['w']*mask_c)
    opt=optax.lbfgs(memory_size=30); vg=optax.value_and_grad_from_state(f); st=opt.init(params)
    @jax.jit
    def run(pp,s):
        def body(_,carry):
            q,ss=carry; v,g=vg(q,state=ss); upd,ss=opt.update(g,ss,q,value=v,grad=g,value_fn=f); return optax.apply_updates(q,upd),ss
        return jax.lax.fori_loop(0,chunk,body,(pp,s))
    done=0
    while done<iters and time.time()-t0<max_sec:
        params,st=run(params,st); done+=chunk
        if done%1000==0 or done==iters:
            e2=float(eval_e2(params['U'],params['w'],mask_c))
            print(f'stage mask={float(mask_np[drop]) if False else ""} it={done} e2={1e3*e2:.3f} mHa time={time.time()-t0:.0f}s',flush=True)
            save('stage_'+str(done),params['U'],params['w'])
    return params
mask=np.ones((R,1,1),dtype=np.float32)
# progressive fade of dropped group using fixed-stage L-BFGS
for frac,steps in [(0.8,2500),(0.6,2500),(0.4,3000),(0.2,3000),(0.05,3000),(0.0,3000)]:
    if time.time()-t0>max_sec: break
    mask[:]=1.0; mask[drop]=frac
    params=run_stage(params,mask,steps,chunk=100)
else:
    # slice out dropped rank
    U=params['U'][keep]; w=params['w'][keep]; params={'U':U,'w':w}
    mask=np.ones((U.shape[0],1,1),dtype=np.float32); R=U.shape[0]
    print('sliced to',U.shape,w.shape,flush=True)
    save('sliced',params['U'],params['w'])
    # final fitting loop with periodic checkpoints and optional early stop at 12.5 mHa
    while time.time()-t0<max_sec:
        params=run_stage(params,mask,2000,chunk=100)
        e2=float(eval_e2(params['U'],params['w'],jnp.asarray(mask,dtype=jnp.float32)))
        if e2<0.0125:
            print('TARGET continuous e2<=12.5mHa reached',flush=True); break
    save('final',params['U'],params['w'])
print('DONE time',time.time()-t0,flush=True)
