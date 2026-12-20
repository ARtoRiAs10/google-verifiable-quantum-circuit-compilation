import os,sys,glob,subprocess,time
from pathlib import Path
starter=Path(glob.glob('/kaggle/input/**/df_thc_sga.py',recursive=True)[0]).parents[1]
data=Path(glob.glob('/kaggle/input/competitions/**/verifiers/dfthcsos/FeMoCo76o113e.fcidump',recursive=True)[0]).parent
pipe=Path(glob.glob('/kaggle/input/**/marculera_pipeline/dfthc_refit/experiments/shrink.py',recursive=True)[0]).parents[1]
seed=Path(glob.glob('/kaggle/input/**/best_27x60x30.npz',recursive=True)[0])
comp=data.parents[1]
env=dict(os.environ, DFTHC_DATA=str(comp), DFTHC_STARTER=str(starter), PYTHONPATH=str(pipe)+':'+str(comp/'kickmix'), XLA_PYTHON_CLIENT_PREALLOCATE='false', PYTHONUNBUFFERED='1')
out=Path('/kaggle/working/shrink_out'); out.mkdir(parents=True,exist_ok=True)
cmd=[sys.executable,'-u',str(pipe/'experiments/shrink.py'),str(seed),str(out),'54x28,48x24,42x20','--merged','--merge','1','--pre','0','--fade','500','--fit','2000','--final','15000','--save','42x20','--kappa','5e-5','--device','--f32','--select','norm']
print('PIPE',pipe,'SEED',seed,flush=True); print('RUN',' '.join(cmd),flush=True)
t0=time.time(); r=subprocess.run(cmd,env=env); print('RC',r.returncode,'time',time.time()-t0,'FILES',[p.name for p in out.glob('*')],flush=True)
