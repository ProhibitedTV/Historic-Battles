import hashlib,json,struct,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
try:
 import numpy as np
 import cloth_cache_export as c
except ImportError:
 np=None

@unittest.skipIf(np is None,'NumPy required for actual cache conversion')
class ClothCacheTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name);self.out=self.root/'cache'
  y,x=np.mgrid[0:41,0:81];v=np.stack([x.ravel()/80,y.ravel()/40,np.zeros(3321)],axis=1).astype(np.float32)
  p=np.repeat(v[None,:,:],145,axis=0);p[:,:,2]+=np.sin(np.arange(145)[:,None]/30)*.001
  tri=[]
  for j in range(40):
   for i in range(80):
    a=j*81+i;tri.extend([(a,a+1,a+82),(a,a+82,a+81)])
  np.savez_compressed(self.root/'cloth-deformation.npz',positions=p,triangles=np.asarray(tri,dtype=np.uint32),uv=v[:,:2],frames=np.arange(49,194),fps=np.asarray([30]))
  self.r={'sources':c.PINS,'technical_pass':True,'cache_exported':True,'settling_pass':True,'settling_gate':{'window_frames':12,'maximum_rms_velocity_m_s':.03,'maximum_vertex_velocity_m_s':.12},'publication_approved':False,
          'motion_start':49,'motion_end':193,'cache_sha256':c.sha(self.root/'cloth-deformation.npz'),
          'samples':[{'frame':i,'rms_velocity_m_s':0,'maximum_velocity_m_s':0,'body_intersections':0,'underlayer_intersections':0,'self_intersections':0} for i in range(1,194)]}
  self.a={'schema':1,'source_sha256':c.PINS['motion'],'fps':30,'publication_approved':False,
          'source_frame_start':1,'source_frame_end':145,'source_start_seconds':1/30,'source_end_seconds':145/30,
          'bone_names':['fixture-'+str(i) for i in range(163)],'joints_godot_m':np.zeros((145,163,3)).tolist()}
  self.save()
 def tearDown(self):self.temp.cleanup()
 def save(self):
  (self.root/'simulation.json').write_text(json.dumps(self.r))
  self.a['simulation_sha256']=c.sha(self.root/'simulation.json')
  (self.root/'actor-samples.json').write_text(json.dumps(self.a))
 def test_complete_geometry_and_source_clock(self):
  c.convert(self.root,self.out);raw=(self.out/'cloth.bin').read_bytes()
  self.assertEqual(struct.unpack_from('<4sIIII',raw),(b'HBC1',3321,19200,145,30))
  r=json.loads((self.out/'cloth.json').read_text())
  self.assertEqual(r['actor_start_seconds'],1/30);self.assertEqual(r['actor_end_seconds'],145/30)
  self.assertEqual(r['actor_samples_sha256'],c.sha(self.root/'actor-samples.json'))
  self.assertFalse(r['publication_approved'])
 def test_one_penetrating_frame_cannot_export(self):
  self.r['samples'][121]['body_intersections']=1;self.save()
  with self.assertRaises(ValueError):c.convert(self.root,self.out)
  self.assertFalse(self.out.exists())
 def test_missing_frame_cannot_export(self):
  self.r['samples'].pop(72);self.save()
  with self.assertRaises(ValueError):c.convert(self.root,self.out)
 def test_wrong_actor_clock_cannot_export(self):
  self.a['source_end_seconds']+=1/30;self.save()
  with self.assertRaises(ValueError):c.convert(self.root,self.out)
 def test_wrong_source_cannot_export(self):
  self.a['source_sha256']='0'*64;self.save()
  with self.assertRaises(ValueError):c.convert(self.root,self.out)

 def test_unsettled_cloth_cannot_export(self):
  self.r['settling_pass']=False;self.save()
  with self.assertRaises(ValueError):c.convert(self.root,self.out)

 def test_false_settle_claim_cannot_export(self):
  self.r['samples'][47]['rms_velocity_m_s']=.42;self.save()
  with self.assertRaises(ValueError):c.convert(self.root,self.out)
