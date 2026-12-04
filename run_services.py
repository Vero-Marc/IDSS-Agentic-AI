"""Start three isolated FastAPI processes on localhost; Ctrl+C stops all."""
import os
import subprocess
import sys
import time
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def main():
    children=[]
    try:
        for name,port in [('customer',8001),('product',8002),('order',8003)]:
            env=os.environ.copy()
            env['PYTHONPATH']=str(ROOT/'shared')+os.pathsep+env.get('PYTHONPATH','')
            children.append(subprocess.Popen([sys.executable,'-m','uvicorn','app.main:app','--host','127.0.0.1','--port',str(port),'--app-dir',str(ROOT/'services'/f'{name}_service')],cwd=ROOT,env=env))
        while all(p.poll() is None for p in children): time.sleep(.5)
        print('A service exited; stopping the others. Check terminal output.')
        return 1
    except KeyboardInterrupt: return 0
    finally:
        for p in children:
            if p.poll() is None: p.terminate()
        for p in children:
            try: p.wait(timeout=5)
            except subprocess.TimeoutExpired: p.kill(); p.wait()

if __name__=='__main__': raise SystemExit(main())
