// node captions_smoke.js <path to effects.js>
const FTM = require(require('path').resolve(process.argv[2]));
const assert = require('assert');

// Remembers what was written, how strongly, and where the last translate put the pen.
function context(log) {
  const gradient = { addColorStop() {} };
  return new Proxy({}, {
    get(target, key) {
      if (key in target) return target[key];
      if (key === 'measureText') return text => ({ width: text.length * 40 });
      if (key === 'createLinearGradient' || key === 'createRadialGradient') return () => gradient;
      if (key === 'translate') return (x, y) => { target.at = y; };
      if (key === 'fillText') return text => log.push({ text, alpha: target.globalAlpha, y: target.at });
      return () => {};
    },
    set(target, key, value) { target[key] = value; return true; },
  });
}

function written(scene, seconds) {
  const log = [];
  const layers = { ground: context([]), light: context([]), top: context(log) };
  FTM.draw(layers, scene, Math.round(seconds * scene.fps));
  return log;
}

const word = (text, at) => ({ text, key: false, at });
const base = { fps: 100, duration: 3, brand: '', match: '', layout: { top: 0, height: 1920 },
               effects: [], frames: Array.from({ length: 300 }, () => ({ z: 1, trail: {}, p: {} })) };

// one caption is gone before the next one appears
const swap = { ...base, captions: [
  { start: 0, end: 1, lines: [[word('LAMA', 0)]] },
  { start: 1, end: 2, lines: [[word('BARU', 1)]] }] };
for (const t of [1.0, 1.02, 1.08]) {
  const old = written(swap, t).filter(w => w.text === 'LAMA' && w.alpha > 0.01);
  assert.strictEqual(old.length, 0, `old caption still visible at ${t}`);
}
assert.ok(written(swap, 0.6).some(w => w.text === 'LAMA' && w.alpha > 0.9));

// the big word moves up only when a two-line caption shares the screen with it
const slam = lines => ({ ...base,
  effects: [{ type: 'slam', start: 0.5, end: 2, keys: [], colour: '#00e5ff', text: 'GOL!' }],
  captions: [{ start: 0.4, end: 2, lines }] });
const height = scene => written(scene, 1.2).find(w => w.text === 'GOL!').y;
assert.strictEqual(height(slam([[word('SATU', 0.4)]])), 1180);
assert.strictEqual(height(slam([[word('SATU', 0.4)], [word('DUA', 0.4)]])), 1080);
console.log('ok');
