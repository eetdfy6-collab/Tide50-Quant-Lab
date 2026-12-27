from pathlib import Path
import sys,difflib,datetime as dt
folder=Path('regime');base=Path('guard/nov')
def emit(n,b):
 p=folder/n
 if '--write' in sys.argv and not p.exists():p.write_bytes(b.encode())
 assert p.read_bytes()==b.encode(),n
def make(n,a,b):
 assert b!=a
 emit(n,b)
 emit(n+'.patch',''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),'guard/nov/'+n,'regime/'+n)))
def ts(v):return str(int(dt.datetime.fromisoformat('2022-'+v+'-15T00:00:00+08:00').timestamp()*1000))
a=(base/'archives.py').read_text('utf8')
make('archives.py',a,a.replace('1665763200000',ts('08')).replace('1673712000000',ts('10')))
a=(base/'warm.py').read_text('utf8')
b=a.replace('2022-10-07T00:00','2022-08-08T00:00').replace('2022-12-06T00:00','2022-10-07T00:00')
b=b.replace('if len(valid)<5:print','if False:print')
make('warm.py',a,b)
print('PASS public input code')
