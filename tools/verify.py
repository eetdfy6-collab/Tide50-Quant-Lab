"""Check archived files without executing any strategy code."""
from pathlib import Path
from hashlib import sha256
import csv
root = Path(__file__).resolve().parents[1]
def verify(listing):
    count=total=0
    with (root / listing).open(encoding="utf-8-sig",newline="") as fp:
        for digest,size,name in csv.reader(fp):
            p=(root/name).resolve()
            if not p.is_relative_to(root) or p.is_symlink() or not p.is_file():
                raise SystemExit(f"Missing or unsafe file: {name}")
            if p.stat().st_size != int(size) or sha256(p.read_bytes()).hexdigest()!=digest:
                raise SystemExit(f"Mismatch: {name}")
            count+=1
            total+=int(size)
    if count==0:
        raise SystemExit("Missing entries")
    print("PASS",listing,count,"files",total,"bytes")
if __name__=="__main__":
    verify("SHA256.csv")
    if (root/"local-only/SHA256.csv").is_file():
        verify("local-only/SHA256.csv")
