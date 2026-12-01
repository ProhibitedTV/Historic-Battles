"""Independent local fit experiment for the folded neckline.

Keep all source topology and correspondence weights. Minimize offset-induced
foldovers using a tangent-constrained smoothing pass. No changes to VAT.
"""
from mathutils import Vector
import math
def repair(mesh,selected,indices,index,coords,neckline,height):
    before=[v.copy() for v in coords]
    source=[mesh.vertices[i].co.copy() for i in indices]
    normals=[mesh.vertices[i].normal.normalized() for i in indices]
    adj=[set() for _ in coords];faces=[];boundary=set()
    edges={}
    for p in selected:
        face=[index[i] for i in p.vertices]
        faces.append(face)
        for a,b in zip(face,face[1:]+face[:1]):
            adj[a].add(b);adj[b].add(a);e=tuple(sorted((a,b)));edges[e]=edges.get(e,0)+1
    boundary={i for e,n in edges.items() if n==1 for i in e}
    near={index[i] for i in neckline}
    if not near:raise ValueError("No neckline to repair")
    local=set(near)
    for _ in range(3):local.update(j for i in tuple(local) for j in adj[i])
    # Use each source polygon's triangulation (quads split along both possible
    # diagonals) to find orientation flips relative to the unchanged body.
    triangles=[]
    for face in faces:
        if not local.intersection(face):continue
        for i in range(1,len(face)-1):
            t=(face[0],face[i],face[i+1])
            source_normal=(source[t[1]]-source[t[0]]).cross(source[t[2]]-source[t[0]])
            if source_normal.length>1e-10:triangles.append((t,source_normal.normalized()))
        if len(face)==4:
            for t in ((face[0],face[1],face[3]),(face[1],face[2],face[3])):
                normal=(source[t[1]]-source[t[0]]).cross(source[t[2]]-source[t[0]])
                if normal.length>1e-10:triangles.append((t,normal.normalized()))
    def score(points):
        bad=0;penalty=0.
        for (a,b,c),n in triangles:
            normal=(points[b]-points[a]).cross(points[c]-points[a])
            dot=normal.normalized().dot(n) if normal.length>1e-12 else -1.
            bad+=dot<=0
            penalty+=max(0.,.25-dot)
        return bad,penalty
    initial=score(before);best=before;best_score=initial
    for strength in (.12,.24,.38):
        current=[v.copy() for v in before]
        for step in range(12):
            nxt=current.copy()
            for i in local:
                neighbors=adj[i] & boundary if i in boundary else adj[i]
                if not neighbors:continue
                target=sum((current[j] for j in neighbors),Vector())/len(neighbors)
                move=(target-current[i])*strength
                n=normals[i]
                # Smooth tangentially; never collapse source clearance.
                move-=n*move.dot(n)
                proposed=current[i]+move
                diff=proposed-before[i]
                if diff.length>.004:proposed=before[i]+diff.normalized()*.004
                separation=(proposed-source[i]).dot(n)
                if separation<.010:proposed+=n*(.010-separation)
                if (proposed-before[i]).length<=.0041:nxt[i]=proposed
            current=nxt;new_score=score(current)
            if new_score<best_score:best=[v.copy() for v in current];best_score=new_score
    if best_score>initial:raise ValueError("Collar repair worsened local orientation")
    variants=[]
    for scale in (1.,.75,.5,.25,.125,.0625):
        points=[a.lerp(b,scale) for a,b in zip(before,best)]
        candidate_score=score(points)
        if candidate_score<initial:
            variants.append((points,{"scale":scale,"orientation_flips":candidate_score[0],"orientation_penalty":candidate_score[1],"maximum_displacement_m":max((a-b).length for a,b in zip(before,points))}))
    return variants,{"status":"candidate","affected_vertices":len(local),"moved_vertices":sum((a-b).length>1e-5 for a,b in zip(before,best)),"maximum_displacement_m":max((a-b).length for a,b in zip(before,best)),"orientation_flips_before":initial[0],"orientation_flips_after":best_score[0],"orientation_penalty_before":initial[1],"orientation_penalty_after":best_score[1],"visual_approved":False}
