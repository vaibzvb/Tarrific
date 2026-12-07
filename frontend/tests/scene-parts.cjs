const assert=require('node:assert/strict');
const fs=require('node:fs');
const ts=require('typescript');
const Module=require('node:module');
const filename=require('node:path').resolve('src/sceneParts.ts');
const unit=new Module(filename,module);
unit._compile(ts.transpileModule(fs.readFileSync(filename,'utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS}}).outputText,filename);
const {ATLAS_PARTS,scenePose}=unit.exports;
assert.equal(ATLAS_PARTS.filter(p=>p.part==='tires').length,2);
for(const part of ATLAS_PARTS){
 const reference=scenePose(part,1);
 assert.equal(reference.x,part.x*16.74);
 assert.equal(reference.y,part.y*9.4);
 assert.equal(scenePose(part,1,true).y,reference.y-10);
 assert.deepEqual(scenePose(part,0,true),scenePose(part,0));
 assert.deepEqual(scenePose(part,3),scenePose(part,1.55));
 assert.ok(part.path.startsWith('M'));
}
const scene=fs.readFileSync('src/CarScene.tsx','utf8');
assert.ok(scene.includes('Hood'));
assert.ok(scene.includes('onKeyDown'));
console.log('Car registration: both wheels, hover lift, closed pose and explosion bounds passed.');
