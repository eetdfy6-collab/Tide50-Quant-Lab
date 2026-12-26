import random
def interval(a):
    if len(a)<6:return (None,None)
    gen=random.Random(252612)
    v=sorted(sum(gen.choices(a,k=len(a)))/len(a) for _ in range(5000))
    return v[124],v[4874]
