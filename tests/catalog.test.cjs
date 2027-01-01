const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const context = {};
vm.runInNewContext(fs.readFileSync('docs/catalog.js','utf8'), context);
const {parseCatalog, affirmative, assess} = context;
const examples=parseCatalog(fs.readFileSync('docs/sample.csv','utf8'),true);
assert.equal(examples.length,3);
[96,47,64].forEach((score,i)=>assert.equal(assess(examples[i]).score,score));
assert.equal(assess(examples[1]).level,3);
assert.equal(assess(examples[2]).coverage,33);
assert.equal(affirmative('Not Run & Drive'),false);
assert.equal(affirmative('Runs and Drives'),true);
assert.equal(parseCatalog('id,title\r\n1,"Car, ""blue"""',true)[0].title,'Car, "blue"');
for (const input of ['id,title\n1,A\n1,B','id,title\n2,"broken','id,title,year\n3,A,1850','id,title,bid\n1,A,-2']) {
  assert.throws(()=>parseCatalog(input,true));
}
const [car]=parseCatalog('[{"id":"a","title":"Car","primary_damage":"frame damage","bid":3200}]',false);
assert.equal(car.price,3200);
assert.equal(assess(car).level,1);
console.log('Catalog checks passed');
