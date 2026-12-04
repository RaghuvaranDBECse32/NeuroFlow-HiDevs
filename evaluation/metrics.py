def hit_rate(ranked, relevant):
    if len(ranked)!=len(relevant) or not ranked: raise ValueError("Aligned nonempty cases required")
    return sum(bool(set(a)&set(b)) for a,b in zip(ranked,relevant))/len(ranked)

def mrr(ranked,relevant):
    if len(ranked)!=len(relevant) or not ranked: raise ValueError("Aligned nonempty cases required")
    return sum(next((1/i for i,x in enumerate(a,1) if x in b),0) for a,b in zip(ranked,relevant))/len(ranked)
