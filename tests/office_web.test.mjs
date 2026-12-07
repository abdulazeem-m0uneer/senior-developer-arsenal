import assert from 'node:assert/strict';
import { test } from 'node:test';

import { createSim } from '../.agents/skills/office/web/actors.mjs';
import { placeLabels } from '../.agents/skills/office/web/labels.mjs';
import { rosterOrder } from '../.agents/skills/office/web/panel.mjs';
import { DESKS, ENTRANCE, PM_DESK, SPOTS, findPath, walkable } from '../.agents/skills/office/web/world.mjs';

const same = (a, b) => a.x === b.x && a.y === b.y;
const engineer = (key, status, extra = {}) => ({ key, type: key.split('#')[0], visitor: false, status, pose: 'type', task: '', tools: [], ...extra });
const snapshot = (engineers, pm = 'idle') => ({ pm: { status: pm, pose: 'read', task: '', sessions: [] }, engineers });
const run = (sim, seconds) => { for (let i = 0; i < seconds * 20; i += 1) sim.step(0.05); };
const seeded = (seed = 7) => () => { seed = (seed * 48271) % 2147483647; return seed / 2147483647; };

test('every desk and spot is reachable from the entrance', () => {
  const places = [PM_DESK, ...DESKS, ...Object.values(SPOTS).flat()];
  for (const place of places) {
    assert.ok(findPath(ENTRANCE, place.seat ?? place).length > 0, JSON.stringify(place));
  }
});

test('paths step tile by tile and never cross furniture or walls', () => {
  let previous = ENTRANCE;
  for (const tile of findPath(ENTRANCE, PM_DESK.seat)) {
    assert.ok(walkable(tile.x, tile.y));
    assert.equal(Math.abs(tile.x - previous.x) + Math.abs(tile.y - previous.y), 1);
    previous = tile;
  }
});

test('no path to a blocked or outside tile', () => {
  assert.deepEqual(findPath(ENTRANCE, { x: -1, y: 0 }), []);
  assert.deepEqual(findPath(ENTRANCE, { x: 0, y: 0 }), []);
});

test('work brings an engineer to its own desk; finishing lets it leave', () => {
  const sim = createSim({ random: seeded() });
  sim.sync(snapshot([engineer('code-reviewer', 'idle'), engineer('db-architect', 'idle')]));
  sim.sync(snapshot([engineer('code-reviewer', 'working'), engineer('db-architect', 'idle')]));
  run(sim, 20);
  const worker = sim.actors.get('code-reviewer');
  assert.ok(same(worker.pos, worker.desk.seat));
  assert.equal(worker.activity, 'work');
  sim.sync(snapshot([engineer('code-reviewer', 'idle'), engineer('db-architect', 'idle')]));
  let left = false;
  for (let i = 0; i < 400; i += 1) { sim.step(0.05); left ||= !same(worker.pos, worker.desk.seat); }
  assert.ok(left);
});

test('idle agents take breaks of several kinds and never share a spot', () => {
  const sim = createSim({ random: seeded(3) });
  sim.sync(snapshot(['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h'].map((key) => engineer(key, 'idle'))));
  const seen = new Set();
  for (let i = 0; i < 4000; i += 1) {
    sim.step(0.05);
    const resting = [...sim.actors.values()].filter((actor) => !actor.path.length);
    resting.forEach((actor) => seen.add(actor.activity));
    assert.equal(new Set(resting.map((actor) => `${actor.pos.x},${actor.pos.y}`)).size, resting.length);
  }
  for (const activity of ['coffee', 'chat', 'meeting', 'sofa']) assert.ok(seen.has(activity), activity);
});

test('awaiting approval goes to the desk and says so', () => {
  const sim = createSim({ random: seeded() });
  sim.sync(snapshot([], 'awaiting'));
  run(sim, 20);
  const pm = sim.actors.get('pm');
  assert.ok(same(pm.pos, PM_DESK.seat));
  assert.equal(pm.bubble, 'awaiting you');
});

test('visitors walk in, take a temp desk and leave when done', () => {
  const sim = createSim({ random: seeded() });
  sim.sync(snapshot([]));
  const visitors = ['Explore#a', 'Explore#b'].map((key) => engineer(key, 'working', { visitor: true }));
  sim.sync(snapshot(visitors));
  assert.ok(same(sim.actors.get('Explore#a').pos, ENTRANCE));
  assert.ok(!same(sim.actors.get('Explore#a').desk.seat, sim.actors.get('Explore#b').desk.seat));
  run(sim, 20);
  sim.sync(snapshot([]));
  run(sim, 30);
  assert.equal(sim.actors.has('Explore#a'), false);
});

test('more visitors than temp desks still get distinct places', () => {
  const sim = createSim({ random: seeded() });
  sim.sync(snapshot(Array.from({ length: 12 }, (_, i) => engineer(`x#${i}`, 'working', { visitor: true }))));
  const seats = [...sim.actors.values()].map((actor) => `${actor.desk.seat.x},${actor.desk.seat.y}`);
  assert.equal(new Set(seats).size, seats.length);
});

test('reduced motion seats everyone and never wanders', () => {
  const sim = createSim({ reducedMotion: true, random: seeded() });
  sim.sync(snapshot([engineer('a', 'idle'), engineer('b', 'working')]));
  run(sim, 60);
  for (const actor of sim.actors.values()) assert.ok(same(actor.pos, actor.desk.seat), actor.key);
});

test('labels never overlap and stay inside the floor', () => {
  const bounds = { width: 200, height: 120 };
  const items = Array.from({ length: 20 }, (_, i) => ({ id: i, x: 5 + (i % 3), y: 60, w: 70, h: 10 }));
  const placed = [...placeLabels(items, bounds).values()];
  assert.equal(placed.length, items.length);
  for (const [i, a] of placed.entries()) {
    assert.ok(a.x >= 0 && a.y >= 0 && a.x + a.w <= bounds.width && a.y + a.h <= bounds.height);
    for (const b of placed.slice(i + 1)) {
      assert.ok(a.x + a.w <= b.x || b.x + b.w <= a.x || a.y + a.h <= b.y || b.y + b.h <= a.y);
    }
  }
});

test('a finished engineer gets up within a second', () => {
  const sim = createSim({ random: seeded(11) });
  sim.sync(snapshot([engineer('a', 'working')]));
  run(sim, 20);
  sim.sync(snapshot([engineer('a', 'idle')]));
  run(sim, 1);
  const actor = sim.actors.get('a');
  assert.ok(actor.path.length > 0 || !same(actor.pos, actor.desk.seat));
});

test('roster order, which is also tab order: PM, then waiting, working, idle', () => {
  const members = [{ key: 'pm', status: 'idle' }, { key: 'a', status: 'idle' }, { key: 'b', status: 'working' },
    { key: 'c', status: 'awaiting' }, { key: 'd', status: 'working' }];
  assert.deepEqual(rosterOrder(members).map((member) => member.key), ['pm', 'c', 'b', 'd', 'a']);
});
