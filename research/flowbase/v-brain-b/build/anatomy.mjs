// Brain pieces out of the open anatomy models (BodyParts3D, CC BY 4.0) as plain arrays: node anatomy.mjs <models dir> <work dir>
import {NodeIO} from '@gltf-transform/core';import {ALL_EXTENSIONS} from '@gltf-transform/extensions';import {MeshoptDecoder} from 'meshoptimizer';import fs from 'fs';
const [,,M,W]=process.argv;await MeshoptDecoder.ready;const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.decoder':MeshoptDecoder});
const out={};async function dump(file,names){const d=await io.read(`${M}/${file}`);for(const n of d.getRoot().listNodes()){const m=n.getMesh();if(!m||(names&&!names.includes(n.getName())))continue;
 const p=m.listPrimitives()[0],a=p.getAttribute('POSITION'),w=n.getWorldMatrix(),k=a.getCount(),v=new Float32Array(k*3),e=[];
 for(let i=0;i<k;i++){a.getElement(i,e);v.set([w[0]*e[0]+w[12],w[5]*e[1]+w[13],w[10]*e[2]+w[14]],i*3)}
 const nm=n.getName();fs.writeFileSync(`${W}/${nm}.pos`,Buffer.from(v.buffer));fs.writeFileSync(`${W}/${nm}.idx`,Buffer.from(new Uint32Array(p.getIndices().getArray()).buffer));
 const q=p.getAttribute('_PART');if(q){const r=new Uint32Array(k);for(let i=0;i<k;i++)r[i]=q.getScalar(i);fs.writeFileSync(`${W}/${nm}.part`,Buffer.from(r.buffer))}}}
await dump('models/anatomy-male.glb',['brain','cerebellum','brainstem','spinal_cord','heart','eye_l','skin']);await dump('detail/organs-male.glb');
