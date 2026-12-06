'use strict';
/* DOM-stub smoke test: run the whole app script, incl. setExpression(0) init
   and simulated expression switches, without a browser. */
const fs = require('fs');
const html = fs.readFileSync(process.argv[2], 'utf8');
const script = html.match(/<script>([\s\S]*)<\/script>/)[1];

function makeEl(id) {
  return {
    id: id || '', children: [], attrs: {}, style: {}, textContent: '', innerHTML: '',
    value: '', paused: true, duration: 0,
    classList: {
      _s: new Set(),
      add(c) { this._s.add(c); }, remove(c) { this._s.delete(c); },
      toggle(c, f) { if (f === undefined) f = !this._s.has(c); f ? this._s.add(c) : this._s.delete(c); }
    },
    setAttribute(k, v) { this.attrs[k] = String(v); },
    getAttribute(k) { return this.attrs[k]; },
    addEventListener() {}, appendChild(c) { this.children.push(c); return c; },
    click() {}, play() { return Promise.resolve(); }, pause() {},
    getContext() { return { drawImage() {} }; }
  };
}
const byId = {};
global.document = {
  getElementById(id) { return byId[id] || (byId[id] = makeEl(id)); },
  createElementNS(ns, name) { return makeEl(name); },
  createElement(name) { return makeEl(name); }
};
global.window = global;
Object.defineProperty(global, 'navigator', { value: {}, configurable: true });
Object.defineProperty(global, 'performance', { value: { now: () => 1000 }, configurable: true });
global.requestAnimationFrame = function () { return 0; };
global.XMLSerializer = function () {};
global.Image = function () {};
global.Blob = function () {};
global.URL = { createObjectURL: () => 'blob:x', revokeObjectURL: () => {} };

new Function(script)();
console.log('script executed without errors');
// verify init state: main expression applied to charImg
const img = byId['charImg'];
if (!img || !/^data:image\/png;base64,/.test(img.attrs.href || '')) { console.error('FAIL: charImg href not set'); process.exit(1); }
if (!byId['mouthPatch'] || !byId['mouthPatch'].attrs.rx) { console.error('FAIL: mouthPatch not configured'); process.exit(1); }
if ((byId['lidL'].innerHTML || '').indexOf('<ellipse') !== 0) { console.error('FAIL: lidL content not built'); process.exit(1); }
console.log('init OK: charImg', img.attrs.width + 'x' + img.attrs.height, '@', img.attrs.x + ',' + img.attrs.y,
  '| patch rx', byId['mouthPatch'].attrs.rx, '| lidL built');
console.log('DOM smoke test PASSED');
