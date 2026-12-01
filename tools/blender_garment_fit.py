"""Actual evaluated neckline-to-body triangle intersections and signed offsets.
Diagnostic only; rest/pose contacts are retained rather than hidden.
"""
from mathutils.bvhtree import BVHTree
def inspect(body,cloth,height):
    body.calc_loop_triangles();cloth.calc_loop_triangles()
    bv=[v.co.copy() for v in body.vertices];cv=[v.co.copy() for v in cloth.vertices]
    bt=[tuple(t.vertices) for t in body.loop_triangles]
    ct=[tuple(t.vertices) for t in cloth.loop_triangles if max(cv[i].z for i in t.vertices)>.80*height and min(abs(cv[i].x) for i in t.vertices)<.15*height]
    if not ct:raise ValueError("Missing neckline triangles")
    face=BVHTree.FromPolygons(bv,bt,all_triangles=True)
    shell=BVHTree.FromPolygons(cv,ct,all_triangles=True)
    ids=sorted({i for t in ct for i in t});signed=[]
    for i in ids:
        point,normal,_,distance=face.find_nearest(cv[i])
        if point is None:raise ValueError("Missing body surface")
        signed.append((cv[i]-point).dot(normal))
    pairs={(min(a,b),max(a,b)) for a,b in shell.overlap(shell) if a!=b and not set(ct[a]).intersection(ct[b])}
    return {"nonadjacent_neckline_self_contact_pairs":len(pairs),"neckline_triangles":len(ct),"sampled_vertices":len(ids),"intersection_pairs":len(face.overlap(shell)),"minimum_signed_offset_m":min(signed),"inward_samples":sum(x<-.001 for x in signed),"visual_approved":False}
