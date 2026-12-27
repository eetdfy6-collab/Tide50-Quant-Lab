"""Limited parallel byte ranges for a single archived prefix at a time."""
from stream import *
import re,io
real=u.urlopen
class Source:
 def __init__(self,day,pool):
  self.day=day;self.pool=pool
 def fetch(self,lo):
  req=u.Request(source(self.day),headers={'Range':f'bytes={lo}-{lo+size-1}','User-Agent':'Mozilla/5.0'})
  with real(req,timeout=23)as r:
   assert r.status==206
   line=r.headers['Content-Range'];num=int(line.split('/')[-1]);hi=min(num,lo+size)-1
   assert line==f'bytes {lo}-{hi}/{num}',line
   body=r.read(size);assert len(body)==hi-lo+1
   return body
 def __call__(self,req,timeout):
  assert req.full_url==source(self.day)
  self.next=0;self.q=[];self.buf=io.BytesIO();self.status=200
  return self
 def read(self,n):
  a=self.buf.read(n)
  if len(a)==n:return a
  while len(self.q)<5:
   self.q.append(self.pool.submit(self.fetch,self.next));self.next+=size
  self.buf=io.BytesIO(self.q.pop(0).result())
  return a+self.buf.read(n-len(a))
 def __enter__(self):return self
 def __exit__(self,*args):
  for p in self.q:p.cancel()
if __name__=='__main__':
 import stream as module
 size=2**21;module.deadline=time.monotonic()+int(sys.argv[1])
 for day in sys.argv[2:]:
  if time.monotonic()>=module.deadline:break
  assert day in days
  with futures.ThreadPoolExecutor(5)as pool:
   u.urlopen=Source(day,pool)
   try:print('range snapshot',stream(day),flush=True)
   except Exception as e:print(day,'unavailable',repr(e)[:120],flush=True)
   finally:u.urlopen=real
