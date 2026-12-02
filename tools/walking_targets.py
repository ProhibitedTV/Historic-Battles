"""Ordinary walking target curves and contact audit, not an approved rig animation.

World-space foot targets remain stationary in stance while root advances.
The numerical parameters are animation audition choices, not historic claims.
No battle choreography or historical positions.
"""
import math
from dataclasses import dataclass

@dataclass(frozen=True)
class Gait:
    cycle_seconds: float=1.2
    stride_m: float=.96
    stance_fraction: float=.60
    swing_clearance_m: float=.075
    stance_width_m: float=.18

    def __post_init__(self):
        if not (.8<=self.cycle_seconds<=1.8 and .4<=self.stride_m<=1.4 and .50<self.stance_fraction<.75 and .02<=self.swing_clearance_m<=.15 and .08<=self.stance_width_m<=.32):
            raise ValueError("Outside ordinary walking audition envelope")

def smooth(t):
    return t*t*t*(10+t*(-15+6*t))

def targets(t,gait=Gait()):
    if not math.isfinite(t):raise ValueError("Nonfinite animation time")
    root=gait.stride_m*t/gait.cycle_seconds
    feet={}
    for side,offset,sign in (("L",0.,-1),("R",.5,1)):
        phase=t/gait.cycle_seconds+offset
        cycle=math.floor(phase);u=phase-cycle
        contact=gait.stride_m*(cycle-offset+.5*gait.stance_fraction)
        stance=u<gait.stance_fraction
        if stance:advance=contact;height=0.
        else:
            v=(u-gait.stance_fraction)/(1.-gait.stance_fraction)
            advance=contact+gait.stride_m*smooth(v)
            height=gait.swing_clearance_m*math.sin(math.pi*v)**2
        feet[side]={"world_m":(sign*gait.stance_width_m/2,advance,height),
                    "root_relative_m":(sign*gait.stance_width_m/2,advance-root,height),"stance":stance}
    return {"time_s":t,"root_advance_m":root,"feet":feet}

def audit_contact(samples,gait=Gait(),max_drift_m=.005,max_penetration_m=.005):
    """Inspect actual evaluated sole anchors in a caller-defined level ground frame.

    Every sample supplies measured left/right sole position, not target data.
    Report consecutive planted-foot displacement and whole-contact excursion;
    the caller must separately verify the expected sampling cadence and rig.
    """
    if len(samples)<2:raise ValueError("Need evaluated time series")
    active={"L":None,"R":None};maximum=0.;penetration=0.;contacts=0;previous=-math.inf
    for sample in samples:
        t=sample["time_s"]
        if not math.isfinite(t) or t<=previous:raise ValueError("Unordered samples")
        previous=t;expected=targets(t,gait)
        for side in active:
            pos=sample["sole_m"][side]
            if len(pos)!=3 or not all(math.isfinite(x) for x in pos):raise ValueError("Invalid measured sole anchor")
            penetration=max(penetration,-pos[2])
            if expected["feet"][side]["stance"]:
                if active[side] is None:active[side]=tuple(pos);contacts+=1
                maximum=max(maximum,math.dist(active[side],pos))
            else:active[side]=None
    return {"contact_intervals":contacts,"max_stance_excursion_m":maximum,"max_penetration_m":penetration,
            "pass":contacts>=2 and maximum<=max_drift_m and penetration<=max_penetration_m}
