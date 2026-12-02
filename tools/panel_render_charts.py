"""Render-only textile charts for the fixed 32x48 open-neck panel topology.
Split UV boundaries, never move physical vertices or modify collision geometry.
"""
import numpy as np

def render_charts(tri, nv):
    tri=np.asarray(tri)
    if nv!=3554 or tri.shape!=(6904,3) or not np.issubdtype(tri.dtype,np.integer) or tri.min()<0 or tri.max()>=nv:
        raise ValueError("Unexpected fixed panel topology")
    grid=1617; shoulder_start=3234; side_start=3314
    cols=[i for i in range(33) if abs(2*i/32-1)>=.4375]
    # Metric-like repeating coordinates, with consistent warp direction.
    # Each chart can repeat the same verified textile rather than forcing
    # a discontinuous side strip to share a flat front/back UV edge.
    def coordinate(chart,i):
        if chart in (0,1):
            k=i-chart*grid
            if not 0<=k<grid:raise ValueError("Panel chart membership")
            j,x=divmod(k,33)
            return (.55*x/32,.78*j/48)
        if chart==2:
            if i<grid:
                j,x=divmod(i,33);t=0.
            elif i<shoulder_start:
                j,x=divmod(i-grid,33);t=1.
            else:
                col,k=divmod(i-shoulder_start,4);j=48;x=cols[col];t=(k+1)/5
            if j!=48 or x not in cols:raise ValueError("Shoulder chart membership")
            return (.55*x/32,.24*t)
        start=side_start+(chart-3)*120
        expected_col=0 if chart==3 else 32
        if i<grid:
            j,x=divmod(i,33);t=0.
        elif i<shoulder_start:
            j,x=divmod(i-grid,33);t=1.
        elif start<=i<start+120:
            j,k=divmod(i-start,4);x=expected_col;t=(k+1)/5
        else:raise ValueError("Side chart membership")
        if x!=expected_col or not 0<=j<=29:raise ValueError("Side seam coordinate")
        return (.24*t,.78*j/48)
    lookup={}; physical=[];uv=[];faces=[];counts=[0]*5
    for face in tri:
        top=int(max(face))
        chart=0 if top<1617 else 1 if top<3234 else 2 if top<3314 else 3 if top<3434 else 4
        counts[chart]+=1;row=[]
        for index in face:
            k=(chart,int(index))
            if k not in lookup:
                lookup[k]=len(physical);physical.append(int(index));uv.append(coordinate(*k))
            row.append(lookup[k])
        faces.append(row)
    if counts!=[3072,3072,180,290,290]:raise ValueError("Unexpected triangle chart inventory")
    physical=np.asarray(physical,dtype=np.int32);faces=np.asarray(faces,dtype=np.uint32);uv=np.asarray(uv,dtype=np.float32)
    if not np.array_equal(physical[faces],tri):raise ValueError("Render charts changed physical face correspondence")
    a=uv[faces[:,1]]-uv[faces[:,0]];b=uv[faces[:,2]]-uv[faces[:,0]]
    area=np.abs(a[:,0]*b[:,1]-a[:,1]*b[:,0])
    if not np.isfinite(area).all() or np.min(area)<1e-7:raise ValueError("Degenerate UV triangle")
    return physical,faces,uv,{"chart_triangles":counts,"physical_vertices":nv,"render_vertices":len(physical),"minimum_uv_double_area":float(area.min()),"degenerate_uv_triangles":0}
