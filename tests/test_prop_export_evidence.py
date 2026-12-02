import binascii,copy,hashlib,json,struct,sys,tempfile,unittest,zlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import prop_export_evidence as gate


def png(color,size=2048):
    def chunk(name,data):return struct.pack('>I',len(data))+name+data+struct.pack('>I',binascii.crc32(name+data)&0xffffffff)
    scan=(b'\0'+bytes(color)*size)*size
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',size,size,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(scan))+chunk(b'IEND',b'')


class ExportEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.maps=self.root/'maps';self.maps.mkdir();self.bin=bytearray();self.views=[];self.accessors=[]
        def add(data):
            while len(self.bin)%4:self.bin.append(0)
            start=len(self.bin);self.bin.extend(data);self.views.append({'buffer':0,'byteOffset':start,'byteLength':len(data)})
            return len(self.views)-1
        def attr(values,kind,components,code='f',component=5126):
            view=add(struct.pack('<'+code*len(values),*values))
            self.accessors.append({'bufferView':view,'componentType':component,'count':len(values)//components,'type':kind})
            return len(self.accessors)-1
        attrs={'POSITION':attr([0,0,0,1,0,0,0,1,0],'VEC3',3),'NORMAL':attr([0,0,1]*3,'VEC3',3),
               'TEXCOORD_0':attr([0,0,1,0,0,1],'VEC2',2),'TANGENT':attr([1,0,0,1]*3,'VEC4',4)}
        indices=attr([0,1,2],'SCALAR',1,'H',5123);images=[];files={}
        for name,color in [('basecolor.png',(120,80,40)),('metalrough.png',(255,120,245)),('normal.png',(128,128,255))]:
            data=png(color);(self.maps/name).write_bytes(data);files[name]=hashlib.sha256(data).hexdigest()
            images.append({'mimeType':'image/png','bufferView':add(data)})
        (self.maps/'maps.json').write_text(json.dumps({'files':files}))
        self.doc={'asset':{'version':'2.0'},'buffers':[{'byteLength':len(self.bin)}],'bufferViews':self.views,
                  'accessors':self.accessors,'images':images,'textures':[{'source':i} for i in range(3)],
                  'materials':[{'pbrMetallicRoughness':{'baseColorTexture':{'index':0},'metallicRoughnessTexture':{'index':1}},'normalTexture':{'index':2}}],
                  'meshes':[{'primitives':[{'attributes':attrs,'indices':indices,'material':0}]}]}
    def tearDown(self):self.temp.cleanup()
    def write(self):
        doc=json.dumps(self.doc).encode();doc+=b' '*((-len(doc))%4);binary=bytes(self.bin);binary+=b'\0'*((-len(binary))%4)
        p=self.root/'fixture.glb';p.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(doc)+len(binary))+struct.pack('<II',len(doc),0x4e4f534a)+doc+struct.pack('<II',len(binary),0x004e4942)+binary)
        return p
    def test_exact_exported_material_and_geometry(self):
        report=gate.inspect(self.write(),self.maps,1)
        self.assertEqual(len(report['embedded_pbr']),3);self.assertTrue(report['tangent_basis_verified'])
        self.assertFalse(report['publication_approved'])
    def test_corrupt_embedded_image_rejected(self):
        view=self.views[self.doc['images'][0]['bufferView']];self.bin[view['byteOffset']+40]^=1
        with self.assertRaises(ValueError):gate.inspect(self.write(),self.maps,1)
    def test_wrong_material_channel_binding_rejected(self):
        self.doc['materials'][0]['normalTexture']['index']=0
        with self.assertRaises(ValueError):gate.inspect(self.write(),self.maps,1)
    def test_bad_tangent_rejected(self):
        v=self.views[self.accessors[3]['bufferView']];struct.pack_into('<f',self.bin,v['byteOffset']+12,0)
        with self.assertRaises(ValueError):gate.inspect(self.write(),self.maps,1)
    def test_collapsed_uv_rejected(self):
        v=self.views[self.accessors[2]['bufferView']];struct.pack_into('<6f',self.bin,v['byteOffset'],0,0,0,0,0,0)
        with self.assertRaises(ValueError):gate.inspect(self.write(),self.maps,1)
    def test_out_of_range_accessor_rejected(self):
        self.accessors[0]['count']=100000
        with self.assertRaises(ValueError):gate.inspect(self.write(),self.maps,1)
