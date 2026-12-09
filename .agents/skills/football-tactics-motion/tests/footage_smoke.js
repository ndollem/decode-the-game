// node footage_smoke.js <path to effects.js>: horizontal footage draws graphics, not words
const FTM = require(require('path').resolve(process.argv[2]));
const assert = require('assert');

const texts = [], moves = [];
const gradient = { addColorStop() {} };
const context = () => new Proxy({}, {
  get(target, key) {
    if (key in target) return target[key];
    if (key === 'measureText') return text => ({ width: text.length * 20 });
    if (key === 'createLinearGradient' || key === 'createRadialGradient') return () => gradient;
    if (key === 'fillText') return text => texts.push(text);
    if (key === 'translate') return (x, y) => moves.push([x, y]);
    return () => {};
  },
  set(target, key, value) { target[key] = value; return true; },
});

const scene = {
  fps: 30, duration: 1, brand: 'MEREK', match: 'LAGA', header: false, captions: [],
  layout: { top: 0, height: 1080, width: 1920, canvas: 1080 },
  effects: [{ type: 'label', start: 0, end: 1, colour: '#ffffff', text: 'NAMA', keys: ['a'] },
            { type: 'slam', start: 0, end: 1, colour: '#ffffff', text: 'GOL', keys: [] }],
  frames: Array.from({ length: 30 }, () => ({ z: 1, trail: {}, p: { a: [1700, 200, 100, 1] } })),
};
FTM.draw({ ground: context(), light: context(), top: context() }, scene, 15);

assert.deepStrictEqual([...new Set(texts)].sort(), ['GOL', 'NAMA']);
const label = moves.find(([x]) => x > 1000);
assert.ok(label && Math.abs(label[0] - 1700) < 1, 'the label stays on its player: ' + JSON.stringify(moves));
// 88 is as high as a label can sit; with a title it would be pushed down to 380
assert.ok(Math.abs(label[1] - 88) < 1, 'no room is kept for a title: ' + label[1]);
assert.ok(moves.some(([x, y]) => x === 960 && y > 600 && y < 900), 'GOL sits inside the frame');
console.log('ok');
