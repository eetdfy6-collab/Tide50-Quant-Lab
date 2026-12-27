from pathlib import Path
import difflib,hashlib,sys,datetime as dt
base=Path('regime');dest=Path('fade')
def emit(p,b):
 if '--write' in sys.argv and not p.exists():p.write_bytes(b)
 assert p.read_bytes()==b,p
def build(name,h,fn):
 p=base/name
 assert hashlib.sha256(p.read_bytes()).hexdigest()==h.lower()
 a=p.read_text('utf8');b=fn(a);assert b!=a
 q=dest/name
 emit(q,b.encode());emit(dest/(name+'.patch'),''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),p.as_posix(),q.as_posix())).encode())
def dtchange(a):return a.replace('2022-08-08','2022-06-09').replace('2022-10-07','2022-08-08')
def stamp(m):return str(int(dt.datetime.fromisoformat('2022-'+m+'-15T00:00:00+08:00').timestamp()*1000))
if __name__=='__main__':
 build('warm.py','2E09682EB5E66BCEE0CB434DAAB0A5FBAA5D41BF82147562DCB144A6A9A3F5F4',dtchange)
 build('archives.py','5B9054FEBF91B0FB0C6293643B9E4E7E05E6BA63FB001677116FC88D799B6DF3',lambda a:a.replace(stamp('08'),stamp('06')).replace(stamp('10'),stamp('08')))
 print('PASS data build')
