import os,sys,glob,re,subprocess,time
from pathlib import Path
starter=Path(glob.glob('/kaggle/input/**/df_thc_sga.py',recursive=True)[0]).parents[1]
data=Path(glob.glob('/kaggle/input/competitions/**/verifiers/dfthcsos/FeMoCo76o113e.fcidump',recursive=True)[0]).parent
msrc=Path(glob.glob('/kaggle/input/**/msrc/paths.py',recursive=True)[0]).parent
fit=Path(glob.glob('/kaggle/input/**/chem/fit.py',recursive=True)[0])
comp=data.parents[1]
env=dict(os.environ, DFTHC_DATA=str(comp), DFTHC_STARTER=str(starter), PYTHONPATH=str(comp/'kickmix'), VQCC_MSRC=str(msrc), XLA_PYTHON_CLIENT_PREALLOCATE='false')
out=Path('/kaggle/working/fit_out'); out.mkdir(parents=True,exist_ok=True)
if not (out/'seed.npz').exists():
    src=fit.read_text(); src=re.sub(r"KIT = os\.environ\.get\('STARTER'.*",f"KIT = {str(starter)!r}",src); src=re.sub(r"DATA = '/home/agent/.*'",f"DATA = {str(data)!r}",src); Path('/tmp/fit_local.py').write_text(src)
    cmd=[sys.executable,'-u','/tmp/fit_local.py',str(out),'8','127','52','--starts','40','--lbfgs','0','--adam','0']; print('SEED',cmd,flush=True); subprocess.run(cmd,check=True,env=env)
print('RUN CFIT64',flush=True)
cmd=[sys.executable,'-u',str(Path(glob.glob('/kaggle/input/**/chem/cfit.py',recursive=True)[0])),str(out/'seed.npz'),str(out/'fit64.npz'),'150000','--kappa','0','--chunk','500']
r=subprocess.run(cmd,env=env,timeout=1750)
print('RC',r.returncode,'FILES',[p.name for p in out.glob('*')],flush=True)
