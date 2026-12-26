from pathlib import Path
import json
data=json.loads(Path('out/combined.json').read_bytes())
template=Path('view.html').read_text('utf8')
assert template.count('/*DATA*/')==1
page=template.replace('/*DATA*/',json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('</','<\\/'))
file=Path('results/真假回踩研究.html')
file.write_bytes(page.encode())
assert file.read_text('utf8')==page
print('PASS report',file.stat().st_size)
