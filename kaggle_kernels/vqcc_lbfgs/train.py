import os,sys,glob,re,subprocess,time,shutil,json
from pathlib import Path
starter=Path(glob.glob('/kaggle/input/**/df_thc_sga.py',recursive=True)[0]).parents[1]
data=Path(glob.glob('/kaggle/input/competitions/**/verifiers/dfthcsos/FeMoCo76o113e.fcidump',recursive=True)[0]).parent
msrc=Path(glob.glob('/kaggle/input/**/msrc/lbfgs_fit.py',recursive=True)[0]).parent
fit=Path(glob.glob('/kaggle/input/**/chem/fit.py',recursive=True)[0])
comp=data.parents[1]
env=dict(os.environ, DFTHC_DATA=str(comp), DFTHC_STARTER=str(starter), PYTHONPATH=str(comp/'kickmix'))
# note paths.py expects DFTHC_DATA directory holding verifiers/ and kickmix/ -> data.parent
out=Path('/kaggle/working/fit_out'); out.mkdir(parents=True,exist_ok=True)
if not (out/'seed.npz').exists():
    src=fit.read_text()
    src=re.sub(r"KIT = os\.environ\.get\('STARTER'.*",f"KIT = {str(starter)!r}",src)
    src=re.sub(r"DATA = '/home/agent/.*'",f"DATA = {str(data)!r}",src)
    Path('/tmp/fit_local.py').write_text(src)
    cmd=[sys.executable,'-u','/tmp/fit_local.py',str(out),'18','63','20','--starts','40','--lbfgs','0','--adam','0']
    print('SEED',' '.join(cmd),flush=True); subprocess.run(cmd,check=True,env=env)
print('RUN LBFGS',flush=True)
cmd=[sys.executable,'-u',str(msrc/'lbfgs_fit.py'),str(out/'seed.npz'),str(out/'fit.npz'),'--iters','20000','--kappa','2e-5']
r=subprocess.run(cmd,env=env)
print('RC',r.returncode,'FILES',[p.name for p in out.glob('*')],flush=True)
