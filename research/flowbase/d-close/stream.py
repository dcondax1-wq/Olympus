"""Write one remote file to stdout; a dropped connection resumes at the exact byte (HTTP Range). Exit 0 only if every byte arrived or the reader closed early."""
import subprocess,sys,time
u=sys.argv[1]; n=0; bad=0
h=subprocess.run(['curl','-sSI','--retry','5',u],capture_output=True,text=True).stdout.lower()
size=int([l.split(':')[1] for l in h.splitlines() if l.startswith('content-length:')][-1])
while n<size:
    p=subprocess.Popen(['curl','-sSf','-r',f'{n}-',u],stdout=subprocess.PIPE); m0=n
    try:
        while True:
            b=p.stdout.read(1<<20)
            if not b: break
            sys.stdout.buffer.write(b); n+=len(b)
        p.wait()
    except BrokenPipeError: p.kill(); sys.stderr.write(f'reader done at {n}/{size}\n'); sys.stderr.flush(); import os; os._exit(0)
    if n<size:
        bad=0 if n>m0 else bad+1; sys.stderr.write(f'resume at {n}/{size}\n')
        if bad>8: sys.exit(1)
        time.sleep(3)
