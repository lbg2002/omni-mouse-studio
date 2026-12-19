// Deterministic timing, real model construction, no DOM or GPU dependencies.
const assert = require("node:assert/strict");
const frames = new Map(), timers = new Map();
let drawn = 0, id = 0, time = 0;
global.window = { devicePixelRatio: 3 };
global.requestAnimationFrame = (cb) => { frames.set(++id, cb); return id; };
global.cancelAnimationFrame = (key) => frames.delete(key);
global.setTimeout = (cb) => { timers.set(++id, cb); return id; };
global.clearTimeout = (key) => timers.delete(key);
global.ResizeObserver = class { observe() {} };
const gl = new Proxy({
  drawElements() { drawn++; }, getExtension: () => true,
  getProgramParameter: () => true, getShaderParameter: () => true,
}, {get: (target, key) => target[key] ?? (() => {})});
const events = {};
const canvas = { clientWidth: 1000, clientHeight: 800, getContext: () => gl,
  addEventListener: (name, cb) => { events[name] = cb; } };
global.document = { createElement: () => ({ getContext: () => gl }), getElementById: () => null };
require("../omni_mouse/ui/web/mouse3d.js");
function advance(limit = 150) {
  for (let i = 0; i < limit && frames.size; i++) {
    const callbacks = [...frames.values()];
    frames.clear();
    time += 16.67;
    callbacks.forEach(cb => cb(time));
  }
}

for (const model of ["inphic_w1", "delux_m618xsd"]) {
  const before = drawn;
  const view = new window.M618XSDViewer3D(canvas, null, null, model);
  advance();
  assert.equal(drawn, before + 1);
  assert(canvas.width * canvas.height <= 1500000);
  view.updateTelemetry({...view.state, rgbColor: [...view.state.rgbColor]});
  assert.equal(frames.size, 0);
  for (let i = 0; i < 12; i++) events.wheel({preventDefault(){}, deltaY: 1});
  assert.equal(frames.size, 1);
  advance();
  assert.equal(view.distance, view.targetDistance);
  assert.equal(frames.size, 0);
  view.toggleAutoRotate();
  advance(5);
  assert.equal(frames.size, 1);
  view.setActive(false);
  assert.equal(frames.size, 0);
  view.setCameraPreset("top");
  assert.equal(frames.size, 0);
  view.setActive(true);
  advance();
  assert.equal(view.pitch, view.targetPitch);
  view.toggleLighting();
  advance();
  assert.equal(timers.size, 1);
  view.setActive(false);
  assert.equal(timers.size, 0);
}
