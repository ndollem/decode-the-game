// node effects_smoke.js <path to effects.js> <JSON list of effect types>
const FTM = require(require('path').resolve(process.argv[2]));
const types = JSON.parse(process.argv[3]);
const assert = require('assert');

function context() {
  const gradient = { addColorStop() {} };
  return new Proxy({}, {
    get(target, key) {
      if (key in target) return target[key];
      if (key === 'measureText') return text => ({ width: text.length * 40 });
      if (key === 'createLinearGradient' || key === 'createRadialGradient') return () => gradient;
      return (...args) => {
        for (const a of args) if (typeof a === 'number' && !Number.isFinite(a)) {
          throw new Error(`${String(key)} got ${a}`);
        }
      };
    },
    set(target, key, value) { target[key] = value; return true; },
  });
}

assert.deepStrictEqual([...FTM.TYPES].sort(), [...types].sort());
assert.strictEqual(FTM.clampX(1075, 200), 920);
assert.strictEqual(FTM.clampX(10, 200), 160);
assert.strictEqual(FTM.fitted(90, 2000, 1000), 45);
assert.strictEqual(FTM.fitted(90, 500, 1000), 90);

const scene = {
  fps: 30, duration: 3, brand: 'B', match: 'M',
  effects: types.map(type => ({
    type, start: 0.2, end: 2.5, colour: '#00e5ff', text: 'TEKS', sub: 'SUB', closed: true, bend: 0.3,
    keys: ['formation', 'ring'].includes(type) ? ['a', 'b', 'c']
      : ['run_arrow', 'pass_arrow', 'distance'].includes(type) ? ['a', 'b']
      : ['trail', 'slam', 'endcard'].includes(type) ? [] : ['a'],
  })),
  captions: [{ start: 0, end: 3, lines: [[{ text: 'KATA', key: true, at: 0.1 }]] }],
  frames: [],
};
const trailIndex = scene.effects.findIndex(e => e.type === 'trail');
for (let i = 0; i < 90; i++) {
  scene.frames.push({
    z: 1.3, trail: { [trailIndex]: [[100, 500], [140, 480], [200, 470]] },
    // "c" and a pitch point without height are the awkward cases
    p: i % 10 === 0 ? {} : { a: [300, 900, 120, 1], b: [700, 950, 0, 0.5], c: [500, 800, 90, 1] },
  });
}
const layers = { ground: context(), light: context(), top: context() };
for (const layout of [{ top: 320, height: 1200 }, { top: 0, height: 1920 }]) {
  scene.layout = layout;
  for (let i = -1; i <= 91; i++) FTM.draw(layers, scene, i);
}
console.log('ok');
