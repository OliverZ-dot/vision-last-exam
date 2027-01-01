"""Selection policy frozen before extracting the second-orbit flux array.
Only time, detector quality and finite support may affect eligibility.
The large split is the scheduled downlink gap. No use of measured flux values.
No re-drawing failed quartets. First draw is the benchmark. Later draws audit it.
"""
import numpy as np
def protocol(t,q,ok):
    c=np.rint((t-t[0])*48).astype(int)
    assert np.all(np.diff(c)>0) and np.max(abs(c-(t-t[0])*48))<0.1
    mid=np.argmax(np.diff(c))+1
    assert 480<mid<len(c)-460
    valid=(q==0)&ok
    first=np.flatnonzero(valid[:mid])
    later=np.flatnonzero(valid[mid:])+mid
    # Four distinct visits from the later orbit, no two closer than 24 hours.
    # Preclude both nearly coincident double images and overlapping integrations.
    rng=np.random.default_rng(274019)
    def draw():
        while True:
            ids=np.sort(rng.choice(later,4,replace=False))
            if np.diff(c[ids]).min()>=48:return ids
    return c,mid,first,later,np.stack([draw() for _ in range(65)])
