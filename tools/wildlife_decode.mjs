// Decode only the pinned Meshopt/Basis sources. No resampling, retopology or rig edits.
// Uses meshoptimizer's official decoder and Khronos ktx extract.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {MeshoptDecoder} from 'meshoptimizer';
const [root,out,pinsPath]=process.argv.slice(2);
const pins=JSON.parse(fs.readFileSync(pinsPath)).assets;
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
await MeshoptDecoder.ready;
fs.mkdirSync(out,{recursive:true});
for(const species of ['roe-deer','red-fox']){
  for(let lod=0;lod<3;lod++){
    const name='lod'+lod+'.glb', source=fs.readFileSync(path.join(root,species,name));
    if(hash(source)!==pins[species][name])throw Error('Source changed');
    if(source.toString('ascii',0,4)!=='glTF'||source.readUInt32LE(4)!==2||source.readUInt32LE(8)!==source.length)throw Error('GLB header');
    const jlen=source.readUInt32LE(12), off=20+jlen;
    if(source.toString('ascii',16,20)!=='JSON'||source.toString('ascii',off+4,off+8)!=='BIN\0')throw Error('GLB chunks');
    const g=JSON.parse(source.toString('utf8',20,off));
    const orig=source.subarray(off+8,off+8+source.readUInt32LE(off));
    const origNodes=JSON.stringify(g.nodes), origSkins=JSON.stringify(g.skins), origMeshes=JSON.stringify(g.meshes), origAccessors=JSON.stringify(g.accessors);
    const dest=path.join(out,species,'lod'+lod);fs.mkdirSync(dest,{recursive:true});
    const chunks=[];let cursor=0;
    const append=data=>{const offset=cursor;chunks.push(data);cursor+=data.length;const pad=(4-cursor%4)%4;if(pad){chunks.push(Buffer.alloc(pad));cursor+=pad}return offset};
    const viewBytes=[];
    for(const v of g.bufferViews){
      const e=v.extensions?.EXT_meshopt_compression;
      let data;
      if(e){
        if(e.buffer!==0||e.count*e.byteStride!==v.byteLength||e.byteLength+e.byteOffset>orig.length||v.byteLength>64*1024*1024)throw Error('Invalid compression witness');
        data=Buffer.alloc(v.byteLength);
        MeshoptDecoder.decodeGltfBuffer(data,e.count,e.byteStride,orig.subarray(e.byteOffset,e.byteOffset+e.byteLength),e.mode,e.filter||'NONE');
        delete v.extensions.EXT_meshopt_compression;
        if(!Object.keys(v.extensions).length)delete v.extensions;
      }else{
        if(v.buffer!==0||(v.byteOffset||0)+v.byteLength>orig.length)throw Error('Invalid source view');
        data=orig.subarray(v.byteOffset||0,(v.byteOffset||0)+v.byteLength);
      }
      viewBytes.push(data);v.buffer=0;v.byteOffset=append(data);
    }
    const textures=[];
    for(const [i,img] of g.images.entries()){
      if(img.mimeType!=='image/ktx2'||!Number.isInteger(img.bufferView))throw Error('Expected embedded Basis image');
      const raw=viewBytes[img.bufferView];
      const ktx=path.join(dest,'texture-'+i+'.ktx2'),png=path.join(dest,'texture-'+i+'.png');
      fs.writeFileSync(ktx,raw);
      execFileSync('ktx',['extract','--transcode','rgba8','--level','0',ktx,png],{timeout:120000,stdio:'inherit'});
      const pixels=fs.readFileSync(png);
      if(pixels.subarray(0,8).toString('hex')!=='89504e470d0a1a0a')throw Error('Missing decoded PNG');
      const width=pixels.readUInt32BE(16),height=pixels.readUInt32BE(20);
      if(width<1||height<1||width>4096||height>4096)throw Error('Invalid image size');
      img.bufferView=g.bufferViews.length;img.mimeType='image/png';
      g.bufferViews.push({buffer:0,byteOffset:append(pixels),byteLength:pixels.length});
      textures.push({name:img.name,width,height,ktx_sha256:hash(raw),png_sha256:hash(pixels)});
      fs.unlinkSync(ktx);
    }
    for(const t of g.textures){
      const e=t.extensions?.KHR_texture_basisu;if(!e)throw Error('Expected Basis source');
      t.source=e.source;delete t.extensions.KHR_texture_basisu;
      if(!Object.keys(t.extensions).length)delete t.extensions;
    }
    const omit=new Set(['EXT_meshopt_compression','KHR_texture_basisu']);
    for(const k of ['extensionsUsed','extensionsRequired'])g[k]=(g[k]||[]).filter(x=>!omit.has(x));
    const originalActions=g.animations.map(x=>x.name);
    if(species==='red-fox')g.animations=g.animations.filter(x=>x.name!=='graze');
    if(JSON.stringify(g.nodes)!==origNodes||JSON.stringify(g.skins)!==origSkins||JSON.stringify(g.meshes)!==origMeshes||JSON.stringify(g.accessors)!==origAccessors)throw Error('Unexpected geometry or rig metadata change');
    g.buffers=[{byteLength:cursor}];
    let j=Buffer.from(JSON.stringify(g));j=Buffer.concat([j,Buffer.alloc((4-j.length%4)%4,32)]);
    const bin=Buffer.concat(chunks),head=Buffer.alloc(20),binhead=Buffer.alloc(8);
    head.write('glTF');head.writeUInt32LE(2,4);head.writeUInt32LE(28+j.length+bin.length,8);head.writeUInt32LE(j.length,12);head.write('JSON',16);
    binhead.writeUInt32LE(bin.length,0);binhead.write('BIN\0',4);
    const result=Buffer.concat([head,j,binhead,bin]);
    fs.writeFileSync(path.join(dest,'decoded.glb'),result);
    const triangles=g.meshes.reduce((n,m)=>n+m.primitives.reduce((s,p)=>s+g.accessors[p.indices].count/3,0),0);
    fs.writeFileSync(path.join(dest,'receipt.json'),JSON.stringify({species,lod,source_sha256:hash(source),decoded_sha256:hash(result),textures,triangles,joints:g.skins[0].joints.length,originalActions,actions:g.animations.map(x=>x.name),removed_actions:species==='red-fox'?['graze']:[],native_approved:false,visual_approved:false,publication_approved:false},null,2)+'\n');
  }
}
