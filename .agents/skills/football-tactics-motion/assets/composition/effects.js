/* Canvas drawing. Every position arrives in canvas pixels: 1080x1920, or 1920x1080 for
   horizontal footage. */
(function (root) {
  let W = 1080, H = 1920;
  const SAFE = { left: 60, right: 1020, top: 328 };
  let TOP = 320, WH = 1200;   // the video window, taken from the scene on every draw
  const FONT = "FTM,'Arial Narrow',sans-serif";
  const CYAN = '#00e5ff', BALL = '#ffd400';

  const clamp = v => Math.max(0, Math.min(1, v));
  const back = p => 1 + 2.7 * Math.pow(p - 1, 3) + 1.7 * Math.pow(p - 1, 2);
  const out3 = p => 1 - Math.pow(1 - p, 3);
  const vis = (t, a, b) => clamp((t - a) / 0.15) * (1 - clamp((t - b) / 0.25));
  const mix = (a, b, p) => [a[0] + (b[0] - a[0]) * p, a[1] + (b[1] - a[1]) * p];
  const foot = p => [p[0], p[1] - p[2] * 0.04];
  const clampX = (x, width) => Math.max(SAFE.left + width / 2, Math.min(SAFE.right - width / 2, x));
  const fitted = (size, measured, max) => (measured > max ? size * max / measured : size);

  function curve(a, b, bend, steps) {            // same formula as effects.py
    const c = [(a[0] + b[0]) / 2 - (b[1] - a[1]) * bend * 0.5,
               (a[1] + b[1]) / 2 + (b[0] - a[0]) * bend * 0.5];
    return Array.from({ length: steps + 1 }, (_, i) => mix(mix(a, c, i / steps), mix(c, b, i / steps), i / steps));
  }

  function segment(g, a, b) { g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(b[0], b[1]); g.stroke(); }

  function ring(g, player, colour, t, age, alpha) {
    if (age < 0 || alpha <= 0) return;
    const [x, y] = foot(player), R = (player[2] || 100) * 0.46;
    const k = 1 + (1 - back(clamp(age / 0.4))) * 1.1;
    g.save(); g.globalAlpha = alpha; g.translate(x, y); g.scale(k, 0.4 * k);
    const pool = g.createRadialGradient(0, 0, R * 0.3, 0, 0, R * 2.3);
    pool.addColorStop(0, 'rgba(255,255,255,.60)'); pool.addColorStop(0.5, 'rgba(255,255,255,.20)');
    pool.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = pool; g.beginPath(); g.arc(0, 0, R * 2.3, 0, 7); g.fill();
    const disc = g.createRadialGradient(0, 0, R * 0.1, 0, 0, R);
    disc.addColorStop(0, colour + '55'); disc.addColorStop(1, colour + 'f0');
    g.fillStyle = disc; g.beginPath(); g.arc(0, 0, R, 0, 7); g.fill();
    g.shadowColor = colour; g.shadowBlur = 26;
    g.strokeStyle = '#fff'; g.lineWidth = R * 0.11; g.stroke();
    g.save(); g.rotate(t * Math.PI * 2 * 0.7); g.lineWidth = R * 0.2;       // spinning arcs
    for (let i = 0; i < 3; i++) {
      const a = i * Math.PI * 2 / 3;
      g.strokeStyle = '#fff'; g.beginPath(); g.arc(0, 0, R * 1.36, a, a + 1.35); g.stroke();
      g.strokeStyle = colour; g.beginPath(); g.arc(0, 0, R * 1.36, a + 1.45, a + 1.75); g.stroke();
    }
    g.restore();
    g.save(); g.rotate(-t * Math.PI * 2 * 0.28); g.lineWidth = R * 0.07;    // counter-rotating dashes
    g.strokeStyle = colour; g.setLineDash([R * 0.16, R * 0.2]);
    g.beginPath(); g.arc(0, 0, R * 1.72, 0, 7); g.stroke(); g.restore();
    if (age < 0.7) {                                                         // landing shockwave
      g.globalAlpha = alpha * (1 - age / 0.7); g.strokeStyle = '#fff'; g.lineWidth = R * 0.12;
      g.beginPath(); g.arc(0, 0, R * (1 + age * 4), 0, 7); g.stroke();
    }
    g.restore();
  }

  function link(g, a, b, colour, p, t, alpha) {
    if (p <= 0 || alpha <= 0) return;
    const from = foot(a), to = foot(b), end = mix(from, to, out3(p));
    g.save(); g.globalAlpha = alpha; g.lineCap = 'round';
    g.strokeStyle = 'rgba(0,0,0,.35)'; g.lineWidth = 18;
    segment(g, [from[0], from[1] + 7], [end[0], end[1] + 7]);
    g.shadowColor = colour; g.shadowBlur = 40; g.strokeStyle = colour;
    g.globalAlpha = alpha * 0.45; g.lineWidth = 28; segment(g, from, end);
    g.globalAlpha = alpha; g.lineWidth = 13; segment(g, from, end);
    g.shadowBlur = 12; g.strokeStyle = '#fff'; g.lineWidth = 4; segment(g, from, end);
    if (p >= 1) {                                        // light travelling along the line
      for (const shift of [0, 0.5]) {
        const u = (t * 0.9 + shift) % 1;
        const s = mix(from, to, Math.max(0, u - 0.22)), e = mix(from, to, u);
        const glow = g.createLinearGradient(s[0], s[1], e[0], e[1]);
        glow.addColorStop(0, 'rgba(255,255,255,0)'); glow.addColorStop(1, 'rgba(255,255,255,1)');
        g.strokeStyle = glow; g.shadowColor = '#fff'; g.shadowBlur = 30; g.lineWidth = 14;
        segment(g, s, e);
      }
    }
    g.restore();
  }

  function zone(g, x, y, rx, colour, p, t, alpha) {
    if (p <= 0 || alpha <= 0 || rx <= 0) return;
    const k = Math.max(0, back(clamp(p))), ry = rx * 0.42;
    g.save(); g.globalAlpha = alpha; g.translate(x, y); g.scale(k, k);
    g.beginPath(); g.ellipse(0, 0, rx, ry, 0, 0, 7); g.fillStyle = colour + '47'; g.fill();
    g.save(); g.clip(); g.strokeStyle = 'rgba(255,255,255,.65)'; g.lineWidth = 7;
    const move = (t * 46) % 30;
    for (let i = -rx * 2; i < rx * 2; i += 30) segment(g, [i + move, -ry], [i + move + ry * 1.7, ry]);
    g.restore();
    g.shadowColor = colour; g.shadowBlur = 36; g.strokeStyle = colour; g.lineWidth = 7;
    g.beginPath(); g.ellipse(0, 0, rx, ry, 0, 0, 7); g.stroke();
    g.setLineDash([22, 18]); g.lineDashOffset = -t * 70; g.lineWidth = 4;
    g.beginPath(); g.ellipse(0, 0, rx * 1.13, ry * 1.13, 0, 0, 7); g.stroke();
    g.restore();
  }

  function arrow(g, a, b, bend, colour, dashed, p, t, alpha) {
    if (p <= 0 || alpha <= 0) return;
    const all = curve(a, b, bend, 40);
    const shown = all.slice(0, Math.max(2, Math.round(40 * out3(clamp(p)))) + 1);
    g.save(); g.globalAlpha = alpha; g.lineCap = 'round'; g.lineJoin = 'round';
    g.strokeStyle = colour; g.fillStyle = colour; g.shadowColor = colour; g.shadowBlur = 30;
    if (dashed) {
      g.setLineDash([30, 20]); g.lineDashOffset = -t * 90; g.lineWidth = 15;
      g.beginPath(); g.moveTo(...shown[0]);
      for (const q of shown.slice(1)) g.lineTo(...q);
      g.stroke(); g.setLineDash([]);
    } else {
      for (let i = 1; i < shown.length; i++) { g.lineWidth = 6 + 20 * i / 40; segment(g, shown[i - 1], shown[i]); }
    }
    const tip = shown[shown.length - 1], tail = shown[shown.length - 3] || shown[0];
    const angle = Math.atan2(tip[1] - tail[1], tip[0] - tail[0]);
    const corner = turn => [tip[0] + Math.cos(angle + turn) * 36, tip[1] + Math.sin(angle + turn) * 36];
    g.beginPath(); g.moveTo(...corner(0)); g.lineTo(...corner(2.5)); g.lineTo(...corner(-2.5));
    g.closePath(); g.fill(); g.restore();
  }

  function distance(g, a, b, colour, p, t, alpha) {
    if (p <= 0 || alpha <= 0) return;
    const end = mix(a, b, out3(clamp(p)));
    g.save(); g.globalAlpha = alpha; g.strokeStyle = colour; g.shadowColor = colour; g.shadowBlur = 26;
    g.lineWidth = 11; g.setLineDash([26, 17]); g.lineDashOffset = -t * 80; segment(g, a, end);
    g.setLineDash([]); g.fillStyle = colour;
    for (const dot of [a, end]) { g.beginPath(); g.ellipse(dot[0], dot[1], 17, 8, 0, 0, 7); g.fill(); }
    g.restore();
  }

  function spotlight(g, player, colour, t, alpha) {
    if (alpha <= 0) return;
    const [x, y] = foot(player), h = player[2] || 100, mid = y - h * 0.5;
    const dim = g.createRadialGradient(x, mid, h * 1.1, x, mid, h * 4);
    dim.addColorStop(0, 'rgba(2,6,14,0)'); dim.addColorStop(1, `rgba(2,6,14,${0.62 * alpha})`);
    g.fillStyle = dim; g.fillRect(0, TOP, W, WH);
    g.save(); g.globalAlpha = alpha * (0.92 + 0.08 * Math.sin(t * 19));
    for (const [half, strength] of [[h * 0.95, '59'], [h * 0.5, '99']]) {
      const column = g.createLinearGradient(0, TOP, 0, y);
      column.addColorStop(0, colour + '00'); column.addColorStop(1, colour + strength);
      g.fillStyle = column; g.beginPath();
      g.moveTo(x - half * 0.35, TOP); g.lineTo(x + half * 0.35, TOP);
      g.lineTo(x + half, y); g.lineTo(x - half, y); g.fill();
    }
    g.fillStyle = colour;
    for (let i = 0; i < 18; i++) {                       // rising dust
      const rise = (t * 110 + i * 71) % 330;
      g.globalAlpha = alpha * (1 - rise / 330);
      g.beginPath(); g.arc(x + Math.sin(i * 12.9) * h * 0.55, y - rise, 2 + (i % 3), 0, 7); g.fill();
    }
    g.restore();
  }

  function trail(g, points, colour, t, alpha) {
    const n = points.length;
    if (n < 2 || alpha <= 0) return;
    g.save(); g.lineCap = 'round'; g.shadowColor = colour; g.shadowBlur = 30; g.strokeStyle = colour;
    for (let i = 1; i < n; i++) {
      const u = i / (n - 1);
      g.globalAlpha = alpha * (0.35 + 0.65 * u); g.strokeStyle = colour; g.lineWidth = 7 + 13 * u * u;
      segment(g, points[i - 1], points[i]);
      if (u > 0.55) {
        g.globalAlpha = alpha * (u - 0.55) * 2; g.strokeStyle = '#fff'; g.lineWidth = 5;
        segment(g, points[i - 1], points[i]);
      }
    }
    const [x, y] = points[n - 1], size = 46 * (1 + 0.18 * Math.sin(t * 16));
    const head = g.createRadialGradient(x, y, 2, x, y, size);
    head.addColorStop(0, '#ffffffff'); head.addColorStop(0.3, colour + 'cc'); head.addColorStop(1, colour + '00');
    g.globalAlpha = alpha; g.fillStyle = head; g.beginPath(); g.arc(x, y, size, 0, 7); g.fill();
    g.restore();
  }

  function burst(g, x, y, colour, age) {
    if (age < 0) return;
    g.save(); g.shadowColor = colour; g.shadowBlur = 30; g.strokeStyle = colour; g.lineCap = 'round';
    for (let i = 0; i < 3; i++) {
      const a = age - i * 0.16;
      if (a < 0 || a > 0.8) continue;
      g.globalAlpha = 1 - a / 0.8; g.lineWidth = 12 * (1 - a);
      g.beginPath(); g.arc(x, y, 30 + a * 330, 0, 7); g.stroke();
    }
    if (age < 0.7) {
      g.globalAlpha = 1 - age / 0.7; g.lineWidth = 9;
      for (let i = 0; i < 14; i++) {
        const a = i * Math.PI * 2 / 14 + 0.2, r = 50 + out3(age / 0.7) * (170 + (i % 3) * 60);
        segment(g, [x + Math.cos(a) * r, y + Math.sin(a) * r],
                [x + Math.cos(a) * (r + 46), y + Math.sin(a) * (r + 46)]);
      }
    }
    g.restore();
  }

  function rim(g, x, y, alpha) {
    g.save(); g.globalAlpha = alpha; g.shadowColor = '#fff'; g.shadowBlur = 30;
    g.strokeStyle = '#fff'; g.lineWidth = 10; g.beginPath(); g.arc(x, y, 190 * alpha, 0, 7); g.stroke();
    g.restore();
  }

  function tag(g, x, y, text, accent, age, alpha) {
    if (age < 0 || alpha <= 0) return;
    const k = Math.max(0, back(clamp(age / 0.3)));
    g.save(); g.font = `800 46px ${FONT}`;
    const width = g.measureText(text).width + 52, height = 66;
    g.globalAlpha = alpha; g.translate(clampX(x, width), Math.max(y, SAFE.top + height + 14)); g.scale(k, k);
    g.shadowColor = 'rgba(0,0,0,.55)'; g.shadowBlur = 18; g.fillStyle = 'rgba(9,13,30,.94)';
    g.beginPath(); g.roundRect(-width / 2, -height - 14, width, height, 8); g.fill();
    g.beginPath(); g.moveTo(-12, -15); g.lineTo(12, -15); g.lineTo(0, 0); g.fill();
    g.shadowBlur = 0; g.fillStyle = accent;
    g.beginPath(); g.moveTo(-width / 2, -height - 14); g.lineTo(-width / 2 + 20, -height - 14);
    g.lineTo(-width / 2 + 8, -14); g.lineTo(-width / 2, -14); g.fill();
    g.fillStyle = '#fff'; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillText(text, 8, -height / 2 - 12);
    g.restore();
  }

  function caption(g, block, t) {
    const alpha = vis(t, block.start, block.end - 0.25);   // gone before the next one
    if (alpha <= 0) return;
    g.save(); g.lineJoin = 'round'; g.textBaseline = 'middle'; g.textAlign = 'left';
    block.lines.forEach((line, row) => {
      let size = 96;
      const measure = () => {
        g.font = `italic 900 ${size}px ${FONT}`;
        return line.reduce((sum, w) => sum + g.measureText(w.text).width, 0) + 24 * (line.length - 1);
      };
      size = fitted(size, measure(), 940);
      let x = (W - measure()) / 2;
      const y = 1405 - (block.lines.length - 1) * 52 + row * 104;
      for (const word of line) {
        const width = g.measureText(word.text).width, age = t - word.at;
        if (age >= 0) {
          const k = 1 + (1 - back(clamp(age / 0.22))) * 0.45;
          g.save(); g.globalAlpha = alpha * clamp(age / 0.08); g.translate(x + width / 2, y); g.scale(k, k);
          g.shadowColor = 'rgba(0,0,0,.6)'; g.shadowBlur = 16; g.strokeStyle = '#05080f'; g.lineWidth = 17;
          g.strokeText(word.text, -width / 2, 0); g.shadowBlur = 0;
          g.fillStyle = word.key ? CYAN : '#fff'; g.fillText(word.text, -width / 2, 0);
          g.restore();
        }
        x += width + 24;
      }
    });
    g.restore();
  }

  function slam(g, effect, age, alpha, y) {
    if (age < 0 || alpha <= 0) return;
    g.save();
    g.fillStyle = `rgba(255,255,255,${Math.max(0, 0.85 - age * 3.2)})`; g.fillRect(0, TOP, W, WH);
    g.font = `italic 900 340px ${FONT}`;
    const size = fitted(340, g.measureText(effect.text).width, 920);
    const k = 1 + (1 - out3(clamp(age / 0.25))) * 1.6;
    g.translate(W / 2, y); g.scale(k, k); g.rotate(-0.06); g.globalAlpha = alpha * clamp(age / 0.1);
    g.font = `italic 900 ${size}px ${FONT}`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.lineJoin = 'round';
    g.shadowColor = effect.colour; g.shadowBlur = 70; g.strokeStyle = effect.colour; g.lineWidth = 36;
    g.strokeText(effect.text, 0, 0); g.shadowBlur = 0; g.fillStyle = '#fff'; g.fillText(effect.text, 0, 0);
    g.restore();
  }

  function endcard(g, effect, age, alpha) {
    if (age < 0 || alpha <= 0) return;
    const rise = out3(clamp(age / 0.45));
    g.save(); g.globalAlpha = alpha * clamp(age / 0.25);
    g.fillStyle = 'rgba(7,11,18,.86)'; g.fillRect(0, TOP, W, WH);
    g.textAlign = 'center'; g.textBaseline = 'middle';
    g.font = `italic 900 128px ${FONT}`;
    g.font = `italic 900 ${fitted(128, g.measureText(effect.text).width, 920)}px ${FONT}`;
    g.fillStyle = '#fff'; g.fillText(effect.text, W / 2, 860 + (1 - rise) * 90);
    g.fillStyle = effect.colour; g.fillRect(W / 2 - 220 * rise, 950, 440 * rise, 10);
    if (effect.sub) {
      g.font = `700 54px ${FONT}`;
      g.font = `700 ${fitted(54, g.measureText(effect.sub).width, 920)}px ${FONT}`;
      g.fillStyle = '#c4d0e3'; g.fillText(effect.sub, W / 2, 1030 + (1 - rise) * 60);
    }
    g.restore();
  }

  function scrims(g) {        // full-screen footage: darken behind the title and the captions
    for (const [edge, fade] of [[0, 440], [H, 1150]]) {
      const shade = g.createLinearGradient(0, edge, 0, fade);
      shade.addColorStop(0, 'rgba(5,8,15,.82)'); shade.addColorStop(1, 'rgba(5,8,15,0)');
      g.fillStyle = shade; g.fillRect(0, Math.min(edge, fade), W, Math.abs(fade - edge));
    }
  }

  function header(g, scene, t) {
    const k = out3(clamp(t / 0.4));
    g.save(); g.textBaseline = 'alphabetic'; g.textAlign = 'left';
    g.fillStyle = CYAN; g.fillRect(64, 118, 12, 84 * k);
    g.globalAlpha = k; g.fillStyle = '#fff'; g.font = `italic 900 74px ${FONT}`;
    g.font = `italic 900 ${fitted(74, g.measureText(scene.brand).width, 880)}px ${FONT}`;
    g.fillText(scene.brand, 98 - (1 - k) * 60, 180);
    g.fillStyle = '#93a4bd'; g.font = `700 42px ${FONT}`;
    g.font = `700 ${fitted(42, g.measureText(scene.match).width, 880)}px ${FONT}`;
    g.fillText(scene.match, 98, 262);
    if (TOP > 0) {
      g.fillStyle = CYAN; g.shadowColor = CYAN; g.shadowBlur = 18;
      g.fillRect(0, TOP - 4, W * k, 4); g.fillRect(W * (1 - k), TOP + WH, W * k, 4);
    }
    g.restore();
  }

  // type -> painter(layers, effect, points, state); listed in drawing order
  const PAINT = {
    beam: (L, e, [p], s) => p && spotlight(L.ground, p, e.colour, s.t, s.alpha * p[3]),
    zone: (L, e, [p], s) => p && zone(L.ground, p[0], p[1],
      e.radius ? e.radius * s.z : (p[2] || 100 * s.z) * 1.5, e.colour, s.age / 0.35, s.t, s.alpha * p[3]),
    formation: (L, e, ps, s) => {
      const chain = e.closed ? [...ps, ps[0]] : ps;
      for (let i = 1; i < chain.length; i++) {
        const a = chain[i - 1], b = chain[i];
        if (a && b) link(L.ground, a, b, e.colour, clamp((s.age - (i - 1) * 0.2) / 0.25), s.t,
                         s.alpha * Math.min(a[3], b[3]));
      }
    },
    run_arrow: (L, e, [a, b], s) => a && b &&
      arrow(L.ground, foot(a), foot(b), e.bend || 0, e.colour, true, s.age / 0.45, s.t, s.alpha),
    pass_arrow: (L, e, [a, b], s) => a && b &&
      arrow(L.ground, foot(a), foot(b), e.bend || 0, e.colour, false, s.age / 0.45, s.t, s.alpha),
    distance: (L, e, [a, b], s) => a && b &&
      distance(L.ground, foot(a), foot(b), e.colour, s.age / 0.5, s.t, s.alpha),
    ring: (L, e, ps, s) => ps.forEach((p, i) => p &&
      ring(L.ground, p, e.colours ? e.colours[i] : e.colour, s.t, s.age - i * 0.15, s.alpha * p[3])),
    trail: (L, e, ps, s) => s.trail && trail(L.light, s.trail, e.colour || BALL, s.t, s.alpha),
    burst: (L, e, [p], s) => p && burst(L.light, p[0], p[1], e.colour, s.age),
    magnifier: (L, e, [p], s) => p && rim(L.top, p[0], p[1] - p[2] * 0.5, s.alpha * p[3]),
    label: (L, e, [p], s) => p &&
      tag(L.top, p[0], p[1] - p[2] * 1.14, e.text, e.colour, s.age, s.alpha * p[3]),
    slam: (L, e, ps, s) => slam(L.top, e, s.age, s.alpha,       // above a two-line caption
      W > H ? H * 0.7
        : s.captions.some(c => c.lines.length > 1 && c.start < e.end && c.end > e.start) ? 1080 : 1180),
    endcard: (L, e, ps, s) => endcard(L.top, e, s.age, s.alpha),
  };

  function draw(layers, scene, frame) {
    const index = Math.max(0, Math.min(scene.frames.length - 1, frame));
    const data = scene.frames[index], t = index / scene.fps;
    const { ground, light, top } = layers;
    ({ top: TOP, height: WH, width: W = 1080, canvas: H = 1920 } =
      scene.layout || { top: 320, height: 1200 });
    for (const g of [ground, light, top]) g.clearRect(0, 0, W, H);
    const titled = scene.header !== false;
    SAFE.right = W - SAFE.left;
    SAFE.top = titled ? Math.max(TOP + 8, 300) : TOP + 8;
    if (titled && TOP === 0) scrims(top);
    for (const g of [ground, light]) { g.save(); g.beginPath(); g.rect(0, TOP, W, WH); g.clip(); }
    for (const type of Object.keys(PAINT)) {
      scene.effects.forEach((effect, i) => {
        if (effect.type !== type) return;
        const alpha = vis(t, effect.start, effect.end);
        if (alpha <= 0) return;
        PAINT[type](layers, effect, effect.keys.map(key => data.p[key]),
                    { t, age: t - effect.start, alpha, z: data.z, trail: data.trail[i],
                      captions: scene.captions });
      });
    }
    // The lens shows an enlarged picture, so ground graphics must not paint over it.
    for (const effect of scene.effects) {
      const p = effect.type === 'magnifier' && data.p[effect.keys[0]];
      const alpha = p ? vis(t, effect.start, effect.end) * p[3] : 0;
      if (alpha <= 0) continue;
      ground.save(); ground.globalCompositeOperation = 'destination-out';
      ground.beginPath(); ground.arc(p[0], p[1] - p[2] * 0.5, 190 * alpha, 0, 7); ground.fill();
      ground.restore();
    }
    ground.restore(); light.restore();
    for (const block of scene.captions) caption(top, block, t);
    if (titled) header(top, scene, t);
  }

  const FTM = { draw, clampX, fitted, TYPES: Object.keys(PAINT) };
  root.FTM = FTM;
  if (typeof module !== 'undefined') module.exports = FTM;
})(typeof window !== 'undefined' ? window : globalThis);
