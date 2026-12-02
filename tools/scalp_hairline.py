"""Bounded illustrative scalp envelope, independent of Blender."""
import math

def smooth(a,b,x):
    t=max(0.,min(1.,(x-a)/(b-a)))
    return t*t*(3.-2.*t)

def boundary(x,y,height):
    rear=max(0.,min(1.,(y+.025)/.075))
    base=height-.065-.09*rear
    # Small asymmetric temple recession and a modest central irregularity.
    # Not a claim about an individual's identity, age or historical grooming.
    temples=.010*smooth(.035,.082,abs(x))
    center=-.004*math.exp(-((x-.008)/.021)**2)
    irregular=.0018*math.sin(x*145.+.7)+.0011*math.sin(x*307.-.4)
    return base+(1.-rear)*(temples+center+irregular)

def edge_factor(margin):
    return smooth(0.,.012,margin)
