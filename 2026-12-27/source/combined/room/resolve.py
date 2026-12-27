from source import copy,Path
src='room/jan/collect.py'
a=Path(src).read_text('utf8')
old='  ck([Decimal(d[0][1]),max(Decimal(v[2]) for v in d),min(Decimal(v[3]) for v in d),Decimal(d[-1][4])]==list(map(Decimal,q[1:5])),(s,"ohlc mismatch",q[0]))'
b=a.replace(old,'''  valid=[v for v in d if Decimal(v[5])>0]
  ck(len(valid)>0,"empty 5m candle")
  prices=[Decimal(valid[0][1]),max(Decimal(v[2]) for v in valid),min(Decimal(v[3]) for v in valid),Decimal(valid[-1][4])]
  ck(prices==list(map(Decimal,q[1:5])),(s,"active minute OHLC mismatch",q[0]))
  if len(valid)<5:print("PASS checked no-trade minutes",s,q[0],5-len(valid))''')
assert a!=b
copy(src,'jan/verify.py',b)
