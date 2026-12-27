from cut import *
src='guard/nov/valid.py'
a=Path(src).read_text('utf8')
a=a.replace('  ck(len(valid)>0,"empty 5m candle")','''  if not valid:
   ck(Decimal(q[5])==0,"zero-volume mismatch")
   print("FLAG empty five minutes",s,fmt(int(q[0])))
   continue''')
copy(src,'nov/flags.py',a)
print('PASS flags')
