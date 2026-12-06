'use strict';
const fs = require('fs');
const html = fs.readFileSync(process.argv[2], 'utf8');
const m = html.match(/<script>([\s\S]*)<\/script>/);
if (!m) { console.error('no script found'); process.exit(1); }
const Karton = new Function(m[1] + '\nreturn Karton;')();
let pass = 0, fail = 0;
function eq(got, want, label) {
  if (got === want) { pass++; }
  else { fail++; console.log('FAIL', label, 'got', got, 'want', want); }
}
// ---- classify: 12 cases ----
eq(Karton.classify(null), 'closed', 'classify null');
eq(Karton.classify({ rms: 0.01, fric: 0, high: 0, centroid: 0, low: 0, mid: 0 }), 'closed', 'classify silence gate');
eq(Karton.classify({ rms: 0.049, fric: 0, high: 0, centroid: 1000, low: 0.5, mid: 0.3 }), 'closed', 'classify just under gate');
eq(Karton.classify({ rms: 0.5, fric: 0.7, high: 0.3, centroid: 3000, low: 0.2, mid: 0.2 }), 'F', 'classify fricative beats I');
eq(Karton.classify({ rms: 0.5, fric: 0.1, high: 0.4, centroid: 2500, low: 0.3, mid: 0.3 }), 'I', 'classify high centroid');
eq(Karton.classify({ rms: 0.5, fric: 0.1, high: 0.3, centroid: 1600, low: 0.3, mid: 0.4 }), 'E', 'classify mid-high centroid');
eq(Karton.classify({ rms: 0.5, fric: 0.05, high: 0.05, centroid: 400, low: 0.5, mid: 0.3 }), 'U', 'classify weak-low round');
eq(Karton.classify({ rms: 0.5, fric: 0.05, high: 0.1, centroid: 700, low: 0.8, mid: 0.5 }), 'O', 'classify round no-highs');
eq(Karton.classify({ rms: 0.6, fric: 0.05, high: 0.2, centroid: 1000, low: 0.9, mid: 0.6 }), 'A', 'classify low-dominant loud');
eq(Karton.classify({ rms: 0.5, fric: 0.05, high: 0.3, centroid: 800, low: 0.5, mid: 0.3 }), 'A', 'classify O boundary high too big');
eq(Karton.classify({ rms: 0.5, fric: 0.05, high: 0.1, centroid: 450, low: 0.7, mid: 0.3 }), 'O', 'classify U boundary low too big -> O');
eq(Karton.classify({ rms: 0.05, fric: 0, high: 0, centroid: 1000, low: 0.5, mid: 0.3 }), 'A', 'classify gate edge');
// ---- letterViseme: 16 cases ----
eq(Karton.letterViseme('ب'), 'closed', 'letter ba');
eq(Karton.letterViseme('م'), 'closed', 'letter mim');
eq(Karton.letterViseme('و'), 'U', 'letter waw');
eq(Karton.letterViseme('ا'), 'A', 'letter alif');
eq(Karton.letterViseme('ع'), 'A', 'letter ain');
eq(Karton.letterViseme('ي'), 'I', 'letter ya');
eq(Karton.letterViseme('ف'), 'F', 'letter fa');
eq(Karton.letterViseme('س'), 'I', 'letter sin');
eq(Karton.letterViseme('ش'), 'I', 'letter shin');
eq(Karton.letterViseme('ت'), 'E', 'letter ta');
eq(Karton.letterViseme('a'), 'A', 'letter a');
eq(Karton.letterViseme('o'), 'O', 'letter o');
eq(Karton.letterViseme('f'), 'F', 'letter f');
eq(Karton.letterViseme('x'), 'E', 'letter x fallback');
eq(Karton.letterViseme(''), 'closed', 'letter empty');
eq(Karton.letterViseme('5'), 'closed', 'letter digit');
console.log('unit tests: ' + pass + ' passed, ' + fail + ' failed');
process.exit(fail ? 1 : 0);
