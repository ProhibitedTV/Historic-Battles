"""Conservative outward-only radial envelope for an independent open cloth panel."""
import math

def regularize(rows, max_step=.035):
    """Bound adjacent radial changes without retracting any clearance sample.

    The open panel ends are not joined. This is geometry conditioning, not
    physical cloth simulation. A native surface intersection gate is still required.
    """
    if not rows or not rows[0] or not math.isfinite(max_step) or max_step<=0:
        raise ValueError("Invalid envelope")
    width=len(rows[0])
    if any(len(row)!=width or any(not math.isfinite(r) or r<=0 for r in row) for row in rows):
        raise ValueError("Invalid radial samples")
    result=[list(row) for row in rows]
    for row in result:
        for i in range(1,width):row[i]=max(row[i],row[i-1]-max_step)
        for i in range(width-2,-1,-1):row[i]=max(row[i],row[i+1]-max_step)
    for j in range(1,len(result)):
        for i in range(width):result[j][i]=max(result[j][i],result[j-1][i]-max_step)
    for j in range(len(result)-2,-1,-1):
        for i in range(width):result[j][i]=max(result[j][i],result[j+1][i]-max_step)
    return result

def metrics(raw,conditioned):
    def step(rows):
        return max([0.]+[abs(a-b) for row in rows for a,b in zip(row,row[1:])]+
                   [abs(a-b) for x,y in zip(rows,rows[1:]) for a,b in zip(x,y)])
    additions=[b-a for x,y in zip(raw,conditioned) for a,b in zip(x,y)]
    if min(additions)<-1e-12:raise ValueError("Envelope retracted")
    return {"raw_max_adjacent_radial_step_m":step(raw),
            "conditioned_max_adjacent_radial_step_m":step(conditioned),
            "max_outward_addition_m":max(additions),
            "mean_outward_addition_m":sum(additions)/len(additions)}
