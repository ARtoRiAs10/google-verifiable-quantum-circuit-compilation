import os,sys,glob,subprocess,json
print('INPUTS',glob.glob('/kaggle/input/*'))
try:
 import jax; print('JAX',jax.__version__,jax.devices())
except Exception as e:
 print('NOJAX',repr(e))
 try:
  subprocess.run([sys.executable,'-m','pip','install','-q','jax[cuda12]','optax'],check=True)
  import jax; print('JAX installed',jax.__version__,jax.devices())
 except Exception as e2: print('PIPFAIL',repr(e2))
try:
 import optax; print('OPTAX',optax.__version__)
except Exception as e: print('NOOPTAX',e)
print('dfthc hits',glob.glob('/kaggle/input/**/df_thc_sga.py',recursive=True)[:5])
