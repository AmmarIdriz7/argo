// Checks the sea paths of the demo map (docs/plans/demo-map.md, section 9.3), without a browser.
//   node scripts/demo_paths.js
// Loads the two generated files and viewer/demo/js/world.js, asks for every pair of ports the stream needs
// (load to discharge, discharge to discharge, free port of each table ship to load) and prints how many have
// a sea path. Exit code 1 if any pair has none.
global.window = global;
require('../viewer/demo/data.js');
require('../viewer/demo/mapdata.js');
require('../viewer/demo/js/world.js');

const t0 = Date.now();
const res = global.ARGO.world.checkPaths();
console.log(`sea paths: ${res.pairs} pairs needed, ${res.pairs - res.missing.length} found, ${res.missing.length} missing` +
  ` (${Date.now() - t0} ms)`);
if (res.missing.length) console.log('missing: ' + res.missing.join(', '));
process.exit(res.missing.length ? 1 : 0);
