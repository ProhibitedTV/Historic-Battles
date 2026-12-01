"""Measure source eye/face contacts; intersections at the lid rim can be intentional.
Do not shrink or displace the commissioned eyes without a reviewed anatomical reason.
"""
import math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
def inspect(body,eyes,arm):
    def triangles(mesh):
        mesh.calc_loop_triangles()
        return [tuple(t.vertices) for t in mesh.loop_triangles]
    bv=[v.co.copy() for v in body.data.vertices]
    ev=[v.co.copy() for v in eyes.data.vertices]
    bt=triangles(body.data);et=triangles(eyes.data)
    face=BVHTree.FromPolygons(bv,bt,all_triangles=True)
    eye=BVHTree.FromPolygons(ev,et,all_triangles=True)
    overlaps=face.overlap(eye)
    centers={name:arm.data.bones[name].head_local.copy() for name in ("eye.L","eye.R")}
    result={}
    for name,center in centers.items():
        ids=[i for i,p in enumerate(ev) if name==min(centers,key=lambda n:(p-centers[n]).length_squared)]
        side=set(ids)
        contact={(a,b) for a,b in overlaps if all(i in side for i in et[b])}
        nearby=[p for p in bv if (p-center).length<.045]
        distances=[]
        for p in nearby:
            hit,normal,_,distance=eye.find_nearest(p)
            if hit is not None and distance<.009:distances.append((p-hit).dot(normal))
        if not nearby or not distances or len(ids)!=532:raise ValueError("Incomplete bilateral fit survey")
        result[name]={"center_m":list(center),"eye_vertices":len(ids),"nearby_face_vertices":len(nearby),"near_surface_samples":len(distances),"triangle_contact_pairs":len(contact),"max_signed_offset_m":max(distances),"min_signed_offset_m":min(distances),"inward_samples":sum(d<-.001 for d in distances)}
    return {"policy":"bilateral-rest-surface-contact-survey-v1","sockets":result,"visual_approved":False,"note":"Face/eye overlap and signed nearest surface diagnostics; includes legitimate lid contact, not a segmentation or clinical fit test."}
