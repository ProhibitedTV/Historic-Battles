"""Validate the exported domestic prop itself, including exact embedded PBR bytes.

Original audit code; no asset generation, source changes or approval promotion.
Standard library only so native Blender and ordinary Python share the same gate.
"""
import hashlib,json,math,struct
from pathlib import Path


def inspect(path,maps,expected_triangles):
    raw=Path(path).read_bytes()
    if len(raw)<28 or struct.unpack_from('<4sII',raw)!=(b'glTF',2,len(raw)):
        raise ValueError('Invalid GLB header')
    length,kind=struct.unpack_from('<II',raw,12)
    if kind!=0x4e4f534a or 20+length+8>len(raw):raise ValueError('Invalid GLB JSON chunk')
    doc=json.loads(raw[20:20+length]);offset=20+length
    size,kind=struct.unpack_from('<II',raw,offset)
    if kind!=0x004e4942 or offset+8+size!=len(raw):raise ValueError('Invalid GLB binary chunk')
    binary=raw[offset+8:]
    if len(doc.get('buffers',[]))!=1 or doc['buffers'][0].get('uri') is not None:
        raise ValueError('External GLB buffer')
    def view(index):
        row=doc['bufferViews'][index];start=row.get('byteOffset',0);end=start+row['byteLength']
        if row.get('buffer',0)!=0 or start<0 or end>len(binary):raise ValueError('Invalid buffer view')
        return binary[start:end],row
    def accessor(index):
        row=doc['accessors'][index]
        components={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}.get(row['type'])
        code={5121:'B',5123:'H',5125:'I',5126:'f'}.get(row['componentType'])
        if not components or not code or row.get('sparse') or row.get('normalized'):
            raise ValueError('Unsupported prop accessor')
        buf,v=view(row['bufferView']);width=struct.calcsize('<'+code)*components
        stride=v.get('byteStride',width);start=row.get('byteOffset',0);count=row['count']
        if count<=0 or stride<width or start<0 or start+(count-1)*stride+width>len(buf):
            raise ValueError('Invalid prop accessor bounds')
        values=[struct.unpack_from('<'+code*components,buf,start+i*stride) for i in range(count)]
        if any(not all(math.isfinite(x) for x in r) for r in values):raise ValueError('Nonfinite exported attribute')
        return values
    record=json.loads((Path(maps)/'maps.json').read_text())
    roles={'baseColorTexture':'basecolor.png','metallicRoughnessTexture':'metalrough.png','normalTexture':'normal.png'}
    image_evidence={};image_indices=set()
    for material in doc.get('materials',[]):
        pbr=material['pbrMetallicRoughness']
        for role,name in roles.items():
            ref=(material if role=='normalTexture' else pbr)[role]
            if ref.get('texCoord',0)!=0 or ref.get('extensions'):raise ValueError('Unexpected texture transform')
            image_index=doc['textures'][ref['index']]['source'];image_indices.add(image_index)
            image=doc['images'][image_index]
            if image.get('mimeType')!='image/png' or image.get('uri') is not None:raise ValueError('Expected embedded PNG')
            data,_=view(image['bufferView']);digest=hashlib.sha256(data).hexdigest()
            if data[:8]!=b'\x89PNG\r\n\x1a\n' or len(data)<24:raise ValueError('Invalid embedded PNG')
            dimensions=struct.unpack_from('>II',data,16)
            expected=record['files'][name]
            if digest!=expected or hashlib.sha256((Path(maps)/name).read_bytes()).hexdigest()!=expected:
                raise ValueError('Exported PBR image differs from verified source: '+role)
            if dimensions!=(2048,2048):raise ValueError('Expected full 2K material maps')
            image_evidence[role]={'sha256':digest,'size':list(dimensions),'image':image_index}
    if set(image_evidence)!=set(roles) or len(image_indices)!=3 or len(doc.get('images',[]))!=3:
        raise ValueError('Incomplete or unexpected embedded material inventory')
    total=0;minimum_uv_area=math.inf;minimum_area=math.inf
    for mesh in doc.get('meshes',[]):
        for primitive in mesh['primitives']:
            if primitive.get('mode',4)!=4:raise ValueError('Expected exported triangles')
            a=primitive['attributes'];pos=accessor(a['POSITION']);normals=accessor(a['NORMAL'])
            uv=accessor(a['TEXCOORD_0']);tangents=accessor(a['TANGENT'])
            if not len(pos)==len(normals)==len(uv)==len(tangents):raise ValueError('Mismatched exported attributes')
            for n,t in zip(normals,tangents):
                if abs(sum(x*x for x in n)-1)>.01 or abs(sum(x*x for x in t[:3])-1)>.01 or abs(abs(t[3])-1)>.001 or abs(sum(x*y for x,y in zip(n,t)))>.02:
                    raise ValueError('Invalid exported tangent basis')
            indices=[x[0] for x in accessor(primitive['indices'])]
            if len(indices)%3 or any(not isinstance(i,int) or i<0 or i>=len(pos) for i in indices):
                raise ValueError('Invalid exported triangle indices')
            for j in range(0,len(indices),3):
                i,k,l=indices[j:j+3];u,v,w=uv[i],uv[k],uv[l]
                uv_area=abs((v[0]-u[0])*(w[1]-u[1])-(v[1]-u[1])*(w[0]-u[0]))
                p,q,r=pos[i],pos[k],pos[l]
                e=[q[x]-p[x] for x in range(3)];f=[r[x]-p[x] for x in range(3)]
                area=math.sqrt(sum(x*x for x in (e[1]*f[2]-e[2]*f[1],e[2]*f[0]-e[0]*f[2],e[0]*f[1]-e[1]*f[0])))
                if uv_area<=1e-12 or area<=1e-12:raise ValueError('Degenerate exported triangle or UV')
                minimum_uv_area=min(minimum_uv_area,uv_area);minimum_area=min(minimum_area,area)
            total+=len(indices)//3
    if total!=expected_triangles:raise ValueError('Unexpected exported triangle count')
    return {'glb_sha256':hashlib.sha256(raw).hexdigest(),'triangles':total,
            'embedded_pbr':image_evidence,'minimum_uv_double_area':minimum_uv_area,
            'minimum_geometric_double_area_m2':minimum_area,'tangent_basis_verified':True,
            'historical_approved':False,'visual_approved':False,'publication_approved':False}
