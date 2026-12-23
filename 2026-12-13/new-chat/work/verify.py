import subprocess,json,time,re,urllib.request as u,urllib.error as e
from pathlib import Path
work=Path(__file__).resolve().parent
exe=work/'build'/'dist'/'TideFutures.exe'
p=subprocess.Popen([str(exe),'--no-browser'],cwd=exe.parent,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
url=''
try:
 for _ in range(8):
  row=p.stdout.readline()
  match=re.search(rb'http://127\.0\.0\.1:[0-9]+/[a-zA-Z0-9_-]+/',row)
  if match: url=match.group().decode();break
 assert url, 'no URL'
 def get(name):return u.urlopen(url+name,timeout=10).read()
 def command(name):
  req=u.Request(url+name,method='POST',headers={'Origin':url.rsplit('/',2)[0],'X-Tide':'local'})
  return u.urlopen(req,timeout=15).read()
 for name in ('index.html','ui.js','style.css'):
  content=get(name)
  assert content==(work/'develop'/'web'/name).read_bytes(),name
 assert '永续合约工作台' in get('').decode()
 assert '等待' in get('ui.js').decode()
 assert json.loads(get('report'))['closed']==123
 print('EXE assets and report OK',flush=True)
 try:
  u.urlopen(u.Request(url+'resume',method='POST'),timeout=2)
  raise AssertionError()
 except e.HTTPError as err: assert err.code==403
 for _ in range(38):
  d=json.loads(get('state'))
  if d['status']!='wait':break
  time.sleep(1)
 print(d['mode'],d['status'],len(d['marks']),d['message'],flush=True)
 assert d['mode']=='paper' and d['status']=='ok'
 command('pause');assert json.loads(get('state'))['paused']
 command('resume');assert not json.loads(get('state'))['paused']
 print('EXE local controls OK')
finally:
 if url:command('quit')
 print('Exit',p.wait(35))

