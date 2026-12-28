"""Check the extracted research package offline. Run with Python 3.11 and Node.js 24."""
from pathlib import Path
import hashlib,shutil,subprocess,sys,tempfile

root=Path(__file__).resolve().parent
def sha(f):
    with f.open('rb') as src:
        return hashlib.file_digest(src,'sha256').hexdigest()
def check():
    if not __debug__:
        raise RuntimeError('Run without -O to keep all checks enabled.')
    sums=root/'SHA256SUMS'
    if not sums.is_file():
        raise SystemExit('Download the full Tide50-Research-20261228.zip release and extract it first.')
    count=0
    for line in sums.read_text('utf8').splitlines():
        h,name=line.split('  ',1)
        f=(root/name).resolve()
        assert f.is_relative_to(root) and f.is_file() and sha(f)==h,name
        count+=1
    print('PASS SHA-256',count,'files',flush=True)
    if '--hash-only' in sys.argv:
        return
    if not shutil.which('node'):
        raise SystemExit('Node.js is required for the replay and paper tests.')
    def run(folder,script,*args):
        prefix=['node'] if script.endswith('.mjs') else [sys.executable,'-B','-X','utf8']
        p=subprocess.run([*prefix,script,*args],cwd=folder,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        if p.returncode:
            print(p.stdout.decode('utf8','replace')[-2000:])
            raise RuntimeError(f'{folder.name}/{script} failed')
        print('PASS',folder.name+'/'+script,flush=True)
    def same(folder,dest):
        tables=list((root/folder).glob('*.csv'))
        assert tables
        for f in tables:
            assert sha(f)==sha(dest/f.name),f.name
        print('PASS',folder,len(tables),'CSV files',flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        q=Path(tmp)
        for folder in ('01-stops','seven','comparison'):
            shutil.copytree(root/folder,q/folder)
        run(q/'comparison','compare.py','ref')
        run(q/'01-stops','range27/replay.mjs')
        for f in (q/'01-stops').glob('*.csv'):
            f.unlink()
        run(q/'01-stops','audit.py')
        same('01-stops',q/'01-stops')
        run(root/'fifty','check.py',str(q))
        run(root/'double50','check.py',str(root/'fifty'),str(q/'outputs'))
        same('outputs',q/'outputs')
        for f in (q/'seven').glob('*.csv'):
            f.unlink()
        run(q/'seven','sides.py')
        same('seven',q/'seven')
    for name in ('02-core','03-core','review'):
        run(root/name,'verify.py')
    run(root/'shadow','checks.py')
    run(root/'cloud','offline.mjs')
    print('PASS all offline checks. No live orders or network needed.')
if __name__=='__main__':
    check()
