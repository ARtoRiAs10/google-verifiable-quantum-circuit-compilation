import os,sys,glob,subprocess,time
from pathlib import Path
starter=Path(glob.glob('/kaggle/input/**/df_thc_sga.py',recursive=True)[0]).parents[1]
data=Path(glob.glob('/kaggle/input/competitions/**/verifiers/dfthcsos/FeMoCo76o113e.fcidump',recursive=True)[0]).parent
pipe=Path(glob.glob('/kaggle/input/**/marculera_pipeline/dfthc_refit/middle.py',recursive=True)[0]).parent
seed=Path(glob.glob('/kaggle/input/**/best_27x60x30.npz',recursive=True)[0])
comp=data.parents[1]
env=dict(os.environ, DFTHC_DATA=str(comp), DFTHC_STARTER=str(starter), PYTHONPATH=str(pipe)+':'+str(comp/'kickmix'), XLA_PYTHON_CLIENT_PREALLOCATE='false', PYTHONUNBUFFERED='1')
out=Path('/kaggle/working/shrink_out'); out.mkdir(parents=True,exist_ok=True)
print('PIPE',pipe,'SEED',seed,flush=True)
import numpy as np
z=np.load(seed); U=z['U']; W=z['W']
with np.load(data/'FeMoCo76o113e.fixed_shifts.npz') as sd: H1_I=np.array(sd['H1_I']); Hsym=np.array(sd['Hsym_lower'])
seed_full=out/'seed_full.npz'; np.savez(seed_full,U=U,W=W,H2_I=W.sum(1),H1_I=H1_I,Hsym_lower=Hsym)
seed=seed_full
cmd=[sys.executable,'-u',str(pipe/'middle.py'),'18','60','26','--init',str(seed),'--stages','26','25','24','23','22','21','20','19','18','--copies','26','--fade','800','--stage-fit','1200','--fit','12000','--print-every','500','--out',str(out/'fit18.npz')]
print('RUN',' '.join(cmd),flush=True)
t0=time.time(); r=subprocess.run(cmd,env=env); print('RC',r.returncode,'time',time.time()-t0,'FILES',[p.name for p in out.glob('*')],flush=True)
