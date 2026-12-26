from pathlib import Path
from hashlib import sha256
import difflib
old=Path('ref/inputs.mjs');new=Path('lab/src/inputs.mjs')
assert sha256(old.read_bytes()).hexdigest()=='9375c2906f79f33c487afa0a20e6bfd7b9fd62b19695231bdaca6b274946074f'
src=old.read_text('utf8')
r=src.replace("const outside=process.argv.includes('--outside')","const sept=process.argv.includes('--sept'),outside=sept||process.argv.includes('--outside')").replace("begin=outside?","begin=sept?Date.parse('2024-09-01T00:00:00+08:00'):outside?").replace("until=outside?","until=sept?Date.parse('2024-10-01T00:00:00+08:00'):outside?").replace("path.resolve(outside?","path.resolve(sept?'fresh':outside?")
new.write_bytes(r.encode())
assert new.read_bytes()==r.encode()
Path('lab/src/inputs.mjs.patch').write_bytes(''.join(difflib.unified_diff(src.splitlines(True),r.splitlines(True),old.as_posix(),new.as_posix())).encode())
print(sha256(new.read_bytes()).hexdigest())
