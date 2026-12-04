import re, math
from collections import Counter

def words(text):
    return re.findall(r"\w+", text.lower())

def chunks(text, size=180, overlap=30):
    if not 0 <= overlap < size: raise ValueError('invalid overlap')
    tokens=text.split()
    return [' '.join(tokens[i:i+size]) for i in range(0,len(tokens),size-overlap)]

def retrieve(query, records, k=8):
    q=Counter(words(query))
    def score(record):
        d=Counter(words(record['text']))
        return sum(q[t]*d[t] for t in q)/(math.sqrt(sum(v*v for v in q.values())*sum(v*v for v in d.values())) or 1)
    return sorted([dict(r,score=score(r)) for r in records if score(r)>0],key=lambda r:r['score'],reverse=True)[:k]

def answer(query, records, budget=6000):
    sources=[]; excerpts=[]
    for r in records:
        remaining=budget-sum(len(x.split()) for x in excerpts)
        if remaining<=0: break
        excerpts.append(' '.join(r['text'].split()[:remaining]))
        sources.append({k:v for k,v in r.items() if k!='text'})
    return ('\n\n'.join(excerpts) or 'No matching evidence found.',sources)
