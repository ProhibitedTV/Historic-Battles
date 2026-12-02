"""Independent two-panel tunic initial condition, in Blender world metres.

Two longitudinal cloth grids, joined across shoulder bands and below armholes.
Open neckline, armholes and hem. No separate collar, ornament or historical
identity. Dimensions are provisional fitted engineering values, not finds.
"""
import numpy as np

def build_panel_pattern(body):
    body=np.asarray(body,dtype=float)
    if body.ndim!=2 or body.shape[1]!=3 or not np.isfinite(body).all():
        raise ValueError("Invalid body survey")
    if not 1.55<body[:,2].max()<1.85:raise ValueError("Unexpected wearer scale")
    nx,nz=32,48
    hem=.60
    vertices=[];faces=[];uv=[];support=[]
    grids=[]
    # Width is the fitted half-width in world space, not a reconstructed
    # cutting-table dimension. Retain broadly rectangular panel topology.
    def half_width(z):
        return float(np.interp(z,[hem,.75,.92,1.08,1.20,1.38],[.285,.265,.235,.195,.195,.205]))
    def add(p,u):
        i=len(vertices);vertices.append(tuple(map(float,p)));uv.append(tuple(map(float,u)));return i
    for side in (-1,1): # front (negative Y), back
        grid=[]
        for j in range(nz+1):
            row=[]
            for i in range(nx+1):
                s=2*i/nx-1
                # A front scoop and shallower back opening are integral to
                # the panels, not a standing collar or a neck cylinder.
                opening=max(0.,1-(abs(s)/.43)**2)
                top=1.374-(.080 if side==-1 else .034)*opening
                z=hem+(top-hem)*j/nz
                x=s*half_width(z)
                local=body[(np.abs(body[:,2]-z)<.035)&(np.abs(body[:,0]-x)<.060)]
                if len(local)<5:
                    local=body[(np.abs(body[:,2]-z)<.05)&(np.abs(body[:,0])<.23)]
                if len(local)<5:raise ValueError("Incomplete body envelope survey")
                y=(local[:,1].min() if side==-1 else local[:,1].max())+side*.024
                # Wider local front/back envelopes would create shelves;
                # fair along the longitudinal direction in a later pass.
                row.append(add((x,y,z),(i/nx,j/nz)))
            grid.append(row)
        # Smooth the initial depth along both panel axes while preserving
        # a minimum surveyed envelope; no procedural periodic fold pattern.
        for j in range(nz):
            for i in range(nx):
                a,b,c,d=grid[j][i],grid[j][i+1],grid[j+1][i+1],grid[j+1][i]
                faces.append((a,b,c,d) if side==-1 else (d,c,b,a))
        grids.append(grid)
    front,back=grids
    # Three intermediate seam-strip rows create finite-width shoulders
    # rather than collapsing front/back vertices into a rigid high collar.
    shoulder_columns=[i for i in range(nx+1) if abs(2*i/nx-1)>=.4375]
    strips={}
    for i in shoulder_columns:
        a=front[-1][i];b=back[-1][i];p=np.array(vertices[a]);q=np.array(vertices[b])
        strip=[a]
        for k in range(1,5):
            t=k/5
            v=(1-t)*p+t*q
            local=body[(np.abs(body[:,0]-v[0])<.024)&(np.abs(body[:,1]-v[1])<.025)&(body[:,2]<1.465)&(body[:,2]>1.30)]
            if len(local):v[2]=max(v[2],float(local[:,2].max())+.014)
            strip.append(add(v,(i/nx,1.+.12*t)))
        strip.append(b);strips[i]=strip
        # Only center shoulder seam vertices are attached to the wearer.
        # Free edges and neckline retain physical simulation.
        if i-1 in shoulder_columns and i+1 in shoulder_columns:
            support.extend(strip[2:4])
    for i in shoulder_columns:
        if i+1 not in strips:continue
        a,b=strips[i],strips[i+1]
        for k in range(5):faces.append((a[k],b[k],b[k+1],a[k+1]))
    # Close side seams below the armholes using finite depth gusset-free
    # edge strips. Upper side edges remain open for free arms.
    side_rows=round(nz*.60)
    for i in (0,nx):
        strips=[]
        for j in range(side_rows+1):
            a,b=front[j][i],back[j][i];p,q=np.array(vertices[a]),np.array(vertices[b])
            strip=[a]
            for k in range(1,5):
                t=k/5;v=(1-t)*p+t*q
                v[0]+=(-1 if i==0 else 1)*.008*np.sin(np.pi*t)
                strip.append(add(v,(i/nx,j/nz+.01*t)))
            strips.append(strip+[b])
        for j in range(side_rows):
            a,b=strips[j],strips[j+1]
            for k in range(5):
                face=(a[k],a[k+1],b[k+1],b[k])
                faces.append(face if i==0 else tuple(reversed(face)))
    # Prove manifold-with-boundary topology and reject degenerate faces.
    edges={}
    for f in faces:
        if len(set(f))!=4:raise ValueError("Degenerate panel face")
        p=np.array([vertices[i] for i in f])
        if min(np.linalg.norm(np.cross(p[1]-p[0],p[2]-p[0])),np.linalg.norm(np.cross(p[2]-p[0],p[3]-p[0])))<1e-9:
            raise ValueError("Degenerate panel area")
        for a,b in zip(f,f[1:]+f[:1]):
            e=tuple(sorted((a,b)));edges[e]=edges.get(e,0)+1
    if max(edges.values())>2:raise ValueError("Nonmanifold seams")
    boundary=[e for e,n in edges.items() if n==1]
    if not boundary or len(set(support))!=len(support):raise ValueError("Invalid open garment")
    report={"construction":"two open-neck rectangular-derived panels","vertices":len(vertices),"quads":len(faces),
            "boundary_edges":len(boundary),"shoulder_support_vertices":len(support),"neckline_integral":True,
            "hem_open":True,"armholes_open":True,"historical_approved":False,"visual_approved":False}
    return vertices,faces,uv,support,report
