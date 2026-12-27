"""Resume public daily files. Read only through the final observation in a day and save verified segments separately."""
from fetch import *
import struct,zlib
root=pathlib.Path('fade/partial');root.mkdir(exist_ok=True)
days=dates()
def stream(d):
 f=root/(d+'.json')
 if f.exists() or (folder/f.name).exists():return
 slots={k:[] for k in days[d]};stop=max(slots)+300000
 url=source(d);t=time.monotonic();sha=hashlib.sha256()
 with u.urlopen(u.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=15) as resp:
  assert resp.status==200
  def grab(n):
   raw=resp.read(n);sha.update(raw);return raw
  header=grab(30)
  assert header[:4]==b'PK\x03\x04' and header[8:10]==b'\x08\x00'
  n,m=struct.unpack_from('<HH',header,26);grab(n+m)
  stream=zlib.decompressobj(-15);pos=30+n+m;rest=b'';last=0;head=None;first=None
  while last<stop:
   if time.monotonic()>deadline:raise TimeoutError('snapshot cutoff')
   data=grab(65536);assert data and pos<180*1024*1024
   pos+=len(data)
   rows=(rest+stream.decompress(data)).split(b'\n');rest=rows.pop()
   if head is None:
    head=rows.pop(0).decode('utf-8-sig').strip()
    assert head.split(',')[:6]==['instrument_name','trade_id','side','price','size','created_time']
   if not rows:continue
   if first is None:first=int(rows[0].split(b',')[5])
   before=last;last=int(rows[-1].split(b',')[5]);assert last>=before
   if not any(k<=last and k+300000>before for k in slots):continue
   for r in rows:
    stamp=int(r.split(b',',6)[5]);key=stamp-stamp%300000
    if key in slots:slots[key].append(r+b'\n')
 assert first<min(slots) and last>=stop
 parts={}
 for k,rows in slots.items():
  b=b''.join(rows);assert b
  save(root/(str(k)+'.gz'),gzip.compress(b,compresslevel=2,mtime=0));parts[str(k)]=[len(rows),digest(b)]
 save(f,json.dumps(dict(date=d,url=url,hash=sha.hexdigest(),bytes=pos,first=first,last=last,header=head,rows=None,segments=parts),sort_keys=True).encode())
 return d,pos,round(time.monotonic()-t,1)
if __name__=='__main__':
 deadline=time.monotonic()+float(sys.argv[1])
 remaining=[d for d in days if not (folder/(d+'.json')).exists() and not (root/(d+'.json')).exists()]
 # Interleave years by last requested minute of the day, irrespective of P&L.
 byyear=defaultdict(list)
 for d in remaining:byyear[d[:4]].append(d)
 for l in byyear.values():l.sort(key=lambda d:max(days[d])-ts(d+' 00:00'))
 queue=[v[j] for j in range(len(remaining)) for v in byyear.values() if j<len(v)]
 print('left',len(queue),queue,flush=True)
 def run(d):
  if time.monotonic()>=deadline:return
  try:print('ready',stream(d),flush=True)
  except Exception as e:print('incomplete',d,repr(e)[:160],flush=True)
 with futures.ThreadPoolExecutor(5)as ex:list(ex.map(run,queue))
 print('new days',len(list(root.glob('*.json'))))
