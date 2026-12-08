// Polls the office state and animates it.
import { createSim } from './actors.mjs';
import { identity, lookOf } from './cast.mjs';
import { placeLabels } from './labels.mjs';
import { createPanel } from './panel.mjs';
import { drawNameplate, drawPerson, drawRoom, drawScreen, drawTag, furnitureDrawables } from './sprites.mjs';
import { COLS, DESKS, PM_DESK, ROWS, TILE } from './world.mjs';

const POLL_MS = 700;
const WIDTH = COLS * TILE;
const HEIGHT = ROWS * TILE;

const canvas = document.getElementById('floor');
const ctx = canvas.getContext('2d');
const sim = createSim({ reducedMotion: matchMedia('(prefers-reduced-motion: reduce)').matches });
const panel = createPanel();
const token = new URLSearchParams(location.search).get('token') ?? '';
const hits = [];

async function poll() {
  try {
    const response = await fetch(`/state?token=${encodeURIComponent(token)}`, { signal: AbortSignal.timeout(4000) });
    if (!response.ok) throw new Error(String(response.status));
    const state = await response.json();
    sim.sync(state);
    panel.update(state);
    panel.connection(true);
  } catch {
    panel.connection(false);
  }
  setTimeout(poll, POLL_MS);
}

function resize() {
  const scale = Math.min(canvas.parentElement.clientWidth / WIDTH, canvas.parentElement.clientHeight / HEIGHT);
  canvas.style.width = `${WIDTH * scale}px`;
  canvas.style.height = `${HEIGHT * scale}px`;
  canvas.width = Math.round(WIDTH * scale * devicePixelRatio);
  canvas.height = Math.round(HEIGHT * scale * devicePixelRatio);
}

// Feet position in pixels; a seated person is centred on the desk rather than on the tile.
function feet(actor) {
  const atDesk = !actor.path.length && actor.pos.x === actor.desk.seat.x && actor.pos.y === actor.desk.seat.y;
  return { x: (actor.pos.x + (atDesk && actor.desk.w ? 1 : 0.5)) * TILE, y: (actor.pos.y + 1) * TILE - 1 };
}

function draw(time) {
  ctx.setTransform(canvas.width / WIDTH, 0, 0, canvas.height / HEIGHT, 0, 0);
  ctx.imageSmoothingEnabled = false;
  drawRoom(ctx, time, new Date().getHours());

  const actors = [...sim.actors.values()];
  const owners = new Map(actors.map((actor) => [actor.desk, actor]));
  const drawables = furnitureDrawables(ctx, time);
  for (const desk of [PM_DESK, ...DESKS]) {
    const owner = owners.get(desk);
    const seatedThere = owner && !owner.path.length && owner.activity === 'work';
    drawables.push({ base: (desk.y + desk.h) * TILE - 3, draw: () => {
      drawScreen(ctx, desk, seatedThere ? owner : null, time);
      if (owner && !desk.temp) drawNameplate(ctx, desk, identity(owner.key).name);
    } });
  }
  hits.length = 0;
  for (const actor of actors) {
    const at = feet(actor);
    hits.push({ key: actor.key, x: at.x - 10, y: at.y - 30, w: 20, h: 32 });
    drawables.push({ base: at.y, draw: () => drawPerson(ctx, at.x, at.y, lookOf(actor.key), actor, time) });
  }
  drawables.sort((a, b) => a.base - b.base).forEach((item) => item.draw());
  drawTags(actors);
}

function drawTags(actors) {
  ctx.font = '9px "DejaVu Sans Mono", Consolas, monospace';
  const tags = [];
  for (const actor of actors) {
    const at = feet(actor);
    const add = (id, text, y, options) => {
      const w = Math.ceil(ctx.measureText(text).width) + 8;
      tags.push({ id, text, options, x: at.x - w / 2, y, w, h: 12 });
    };
    const { name, role } = identity(actor.key);
    const working = actor.activity === 'work' && !actor.path.length;
    const behindDesk = working && actor.desk === PM_DESK; // keep the tag off the person behind the desk
    add(`name:${actor.key}`, `${name} (${role})`, behindDesk ? (PM_DESK.y + PM_DESK.h) * TILE : at.y + 1,
      { selected: panel.selected() === actor.key });
    const bubble = actor.bubble || (working ? (actor.task ?? '').slice(0, 28) : '');
    // above the monitor, so the bubble never hides what is on the screen
    const height = working && actor.desk.w && actor.desk !== PM_DESK ? 68 : 42;
    if (bubble) add(`say:${actor.key}`, bubble, at.y - height, { bubble: true, alert: actor.status === 'awaiting' });
  }
  const placed = placeLabels(tags, { width: WIDTH, height: HEIGHT });
  for (const tag of tags) drawTag(ctx, placed.get(tag.id), tag.text, tag.options);
}

canvas.addEventListener('click', (event) => {
  const area = canvas.getBoundingClientRect();
  const x = ((event.clientX - area.left) / area.width) * WIDTH;
  const y = ((event.clientY - area.top) / area.height) * HEIGHT;
  const hit = hits.findLast((box) => x >= box.x && x <= box.x + box.w && y >= box.y && y <= box.y + box.h);
  if (hit) panel.select(hit.key);
});

let last = performance.now();
function frame(now) {
  sim.step(Math.min((now - last) / 1000, 0.25));
  last = now;
  draw(now / 1000);
  requestAnimationFrame(frame);
}

new ResizeObserver(resize).observe(canvas.parentElement);
resize();
poll();
requestAnimationFrame(frame);
