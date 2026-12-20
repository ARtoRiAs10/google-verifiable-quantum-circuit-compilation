import os,sys,glob,re,subprocess,time,shutil
from pathlib import Path
print('INPUTS',glob.glob('/kaggle/input/*'))
starter=Path(glob.glob('/kaggle/input/**/df_thc_sga.py',recursive=True)[0]).parents[1]
data=Path(glob.glob('/kaggle/input/competitions/**/verifiers/dfthcsos/FeMoCo76o113e.fcidump',recursive=True)[0]).parent
fit=Path(glob.glob('/kaggle/input/**/chem/fit.py',recursive=True)[0])
print('starter',starter,'data',data,'fit',fit)
src=fit.read_text()
src=re.sub(r"KIT = os\.environ\.get\('STARTER'.*",f"KIT = {str(starter)!r}",src)
src=re.sub(r"DATA = '/home/agent/.*'",f"DATA = {str(data)!r}",src)
Path('/tmp/fit_local.py').write_text(src)
out=Path('/kaggle/working/fit_out'); shutil.rmtree(out,ignore_errors=True); out.mkdir(parents=True)
t0=time.time()
cmd=[sys.executable,'-u','/tmp/fit_local.py',str(out),'20','45','19','--starts','40','--lbfgs','3000','--adam','0']
print('RUN',' '.join(cmd),flush=True)
r=subprocess.run(cmd)
print('RC',r.returncode,'time',time.time()-t0,flush=True)
print('FILES',[p.name for p in out.glob('*')],flush=True)
