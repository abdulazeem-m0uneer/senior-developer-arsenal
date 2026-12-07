// Original pixel art drawn with rectangles: the room, its furniture and the people.
import { COLS, FURNITURE, ROWS, TILE, WALLS } from './world.mjs';

const INK = '#2a2430';
const box = (ctx, color, x, y, w, h) => {
  ctx.fillStyle = color;
  ctx.fillRect(Math.round(x), Math.round(y), w, h);
};
const framed = (ctx, color, x, y, w, h) => {
  box(ctx, INK, x - 1, y - 1, w + 2, h + 2);
  box(ctx, color, x, y, w, h);
};

export function drawRoom(ctx, time, hour) {
  box(ctx, '#92a995', 0, 0, COLS * TILE, ROWS * TILE);
  for (let x = 0; x < COLS; x += 3) {
    for (let y = 3; y < ROWS; y += 3) {
      box(ctx, '#86a08b', x * TILE, y * TILE, TILE * 3, 1);
      box(ctx, '#86a08b', x * TILE, y * TILE, 1, TILE * 3);
      box(ctx, '#7c9884', x * TILE - 2, y * TILE - 2, 5, 5);
    }
  }
  box(ctx, '#c9b79c', 12 * TILE, 3 * TILE, 19 * TILE, 8 * TILE);
  box(ctx, '#d9d4c4', 44 * TILE, 3 * TILE, 15 * TILE, 8 * TILE);
  for (const wall of WALLS) framed(ctx, '#ece8dc', wall.x * TILE + 1, wall.y * TILE + 1, wall.w * TILE - 2, wall.h * TILE - 2);
  const sky = hour >= 6 && hour < 17 ? '#a9d6f5' : hour >= 17 && hour < 20 ? '#f2a65a' : '#2c3566';
  for (const x of [15, 22, 49]) drawWindow(ctx, x * TILE, 8, sky, time);
  drawClock(ctx, 6 * TILE, 22);
}

function drawWindow(ctx, x, y, sky, time) {
  framed(ctx, '#7b8794', x, y, 52, 30);
  box(ctx, sky, x + 3, y + 3, 22, 24);
  box(ctx, sky, x + 27, y + 3, 22, 24);
  box(ctx, '#ffffff', x + 4 + (Math.floor(time * 2) % 14), y + 8, 8, 3);
}

function drawClock(ctx, x, y) {
  const now = new Date();
  framed(ctx, '#fdf8ea', x - 11, y - 11, 22, 22);
  for (const [turn, length] of [[(now.getHours() % 12) / 12, 5], [now.getMinutes() / 60, 8]]) {
    const angle = turn * Math.PI * 2 - Math.PI / 2;
    for (let step = 0; step <= length; step += 1) box(ctx, INK, x + Math.cos(angle) * step, y + Math.sin(angle) * step, 2, 2);
  }
}

const PAINTERS = {
  desk: (ctx, x, y, w, h) => drawDesk(ctx, x, y, w, h),
  'pm-desk': (ctx, x, y, w, h) => drawDesk(ctx, x, y, w, h),
  table: (ctx, x, y, w, h) => {
    for (let chair = x + 12; chair < x + w - 12; chair += 48) {
      framed(ctx, '#8c4a63', chair, y - 12, 18, 10);
      framed(ctx, '#8c4a63', chair, y + h + 3, 18, 9);
    }
    framed(ctx, '#c8935a', x, y, w, h);
    box(ctx, '#dba96e', x + 4, y + 4, w - 8, 4);
    framed(ctx, '#fdf8ea', x + w - 34, y + 8, 20, 14);
  },
  coffee: (ctx, x, y, w, h, time) => {
    framed(ctx, '#c8935a', x, y + 14, w, h - 14);
    framed(ctx, '#5d6670', x + 8, y, 16, 20);
    box(ctx, '#e5533d', x + 12, y + 4, 3, 3);
    framed(ctx, '#ffffff', x + 13, y + 14, 6, 6);
    box(ctx, '#ffffffaa', x + 15, y + 9 - (Math.floor(time * 6) % 4), 2, 2);
  },
  fridge: (ctx, x, y, w, h) => {
    framed(ctx, '#cfd8dc', x + 2, y, w - 4, h);
    box(ctx, INK, x + 2, y + 12, w - 4, 1);
    box(ctx, '#6b7680', x + w - 9, y + 4, 2, 6);
  },
  shelf: (ctx, x, y, w, h) => {
    framed(ctx, '#6f4e37', x, y, w, h);
    const colors = ['#e5533d', '#f2c14e', '#4f7cac', '#6a994e'];
    for (let i = 0; i < 18; i += 1) box(ctx, colors[i % 4], x + 4 + (i % 9) * 5, y + 4 + Math.floor(i / 9) * 14, 3, 9);
  },
  sofa: (ctx, x, y, w, h) => {
    framed(ctx, '#4f6f8f', x, y - 4, w, h + 4);
    for (let seat = x + 4; seat < x + w - 8; seat += 30) framed(ctx, '#6b8fb3', seat, y + 2, 26, 10);
  },
  whiteboard: (ctx, x, y, w, h) => {
    framed(ctx, '#ffffff', x, y - 20, w, h + 18);
    for (let i = 0; i < 3; i += 1) box(ctx, ['#e5533d', '#4f7cac', '#6a994e'][i], x + 8, y - 14 + i * 8, 40 + i * 18, 2);
  },
  plant: (ctx, x, y, w, h, time) => {
    const sway = Math.round(Math.sin(time * 1.4 + x));
    framed(ctx, '#d9d4c4', x + 3, y + 6, 10, 9);
    for (const [dx, dy] of [[7, -6], [2, -1], [11, -1], [7, 0]]) box(ctx, '#3f7d4e', x + dx + (dy < 0 ? sway : 0), y + dy, 4, 7);
  },
  cooler: (ctx, x, y, w, h) => {
    framed(ctx, '#cfd8dc', x + 2, y + 12, 12, h - 12);
    framed(ctx, '#8ecae6', x + 3, y, 10, 12);
  },
};

function drawDesk(ctx, x, y, w, h) {
  framed(ctx, '#c8935a', x, y + 6, w, h - 12);
  box(ctx, '#dba96e', x + 3, y + 8, w - 6, 3);
  box(ctx, '#8a5f3a', x + 4, y + h - 6, 4, 6);
  box(ctx, '#8a5f3a', x + w - 8, y + h - 6, 4, 6);
}

/** Furniture as drawables sorted with the people by the row they stand on. */
export function furnitureDrawables(ctx, time) {
  return FURNITURE.map((item) => ({
    base: (item.y + item.h) * TILE - 4,
    draw: () => PAINTERS[item.kind](ctx, item.x * TILE, item.y * TILE, item.w * TILE, item.h * TILE, time),
  }));
}

/** The screen on a desk, animated by what its owner is doing. */
export function drawScreen(ctx, desk, owner, time) {
  const x = desk.x * TILE + (desk.kind === 'pm-desk' ? 36 : 18); // the PM sits behind the desk, facing us
  const y = desk.y * TILE - 8;
  const working = owner?.activity === 'work';
  framed(ctx, '#3b3f4a', x, y, 28, 20);
  box(ctx, working ? '#14213d' : '#2d2f36', x + 2, y + 2, 24, 15);
  box(ctx, '#3b3f4a', x + 11, y + 20, 6, 3);
  framed(ctx, '#e8e4d8', x + 3, y + 25, 22, 4);
  if (!working) return;
  const frame = Math.floor(time * 8);
  const row = (index, color, width) => box(ctx, color, x + 4, y + 4 + index * 3, width, 2);
  if (owner.pose === 'test') {
    for (let i = 0; i < 12; i += 1) box(ctx, i < frame % 14 ? '#7bd88f' : '#4a5068', x + 4 + (i % 6) * 4, y + 5 + Math.floor(i / 6) * 5, 3, 3);
  } else if (owner.pose === 'run') {
    for (let i = 0; i < 4; i += 1) row(i, '#7bd88f', 4 + ((frame + i * 5) % 17));
  } else if (owner.pose === 'type') {
    for (let i = 0; i < 4; i += 1) row(i, ['#f2c14e', '#8ecae6', '#ffffff'][(i + (frame >> 2)) % 3], i === 3 ? frame % 18 : 8 + (i * 7) % 12);
  } else {
    box(ctx, '#f4f1e8', x + 4, y + 3, 20, 13);
    for (let i = 0; i < 4; i += 1) box(ctx, '#8b93a7', x + 6, y + 5 + ((i * 3 + frame) % 12), 14 - (i % 2) * 5, 1);
  }
}

/** Whose desk it is, written on its front. */
export function drawNameplate(ctx, desk, name) {
  ctx.font = '8px "DejaVu Sans Mono", Consolas, monospace';
  const width = Math.ceil(ctx.measureText(name).width) + 6;
  const x = Math.round(desk.x * TILE + (desk.w * TILE - width) / 2);
  framed(ctx, '#f3e6c4', x, desk.y * TILE + 19, width, 9);
  ctx.fillStyle = INK;
  ctx.fillText(name, x + 3, desk.y * TILE + 26);
}

/** One person; (x, y) is the point between the feet. */
export function drawPerson(ctx, x, y, look, actor, time) {
  const walking = actor.path.length > 0;
  const seated = !walking && (actor.activity === 'work' || actor.activity === 'meeting' || actor.activity === 'sofa');
  const stride = walking ? Math.floor(actor.walked * 3) % 4 : 0;
  const bob = walking ? stride % 2 : Math.floor(time * 1.5 + x) % 4 === 0 ? 1 : 0;
  const top = y - 26 - bob + (seated ? 3 : 0);
  const back = actor.facing === 'up';
  const side = actor.facing === 'left' ? -1 : actor.facing === 'right' ? 1 : 0;

  box(ctx, '#00000030', x - 8, y - 2, 16, 4);
  if (seated) framed(ctx, '#a9763f', x - 7, y - 10, 14, 8);
  else {
    framed(ctx, '#3a3f55', x - 5, y - 8 - (stride === 1 ? 2 : 0), 4, 7);
    framed(ctx, '#3a3f55', x + 1, y - 8 - (stride === 3 ? 2 : 0), 4, 7);
  }
  framed(ctx, look.shirt, x - 6, top + 12, 12, 10);
  drawArms(ctx, x, top, look, actor, time, stride);
  framed(ctx, look.skin, x - 5, top + 1, 10, 10);
  drawHair(ctx, x, top, look, back);
  if (!back) {
    const blink = Math.floor(time * 3 + x) % 17 === 0;
    for (const eye of [-3, 2]) box(ctx, INK, x + eye + side, top + 6, 2, blink ? 1 : 2);
    if (look.glasses) box(ctx, '#2f3b52', x - 4 + side, top + 5, 9, 1);
    if (actor.activity === 'chat' && !walking && Math.floor(time * 5) % 2) box(ctx, INK, x - 1 + side, top + 9, 3, 1);
  }
  if (actor.activity === 'sofa' && !walking) {
    ctx.fillStyle = INK;
    ctx.font = 'bold 8px monospace';
    ctx.fillText('z', x + 7, top - (Math.floor(time * 3) % 6));
  }
}

function drawArms(ctx, x, top, look, actor, time, stride) {
  const arm = (dx, dy, height = 8) => {
    framed(ctx, look.shirt, x + dx, top + dy, 3, height - 2);
    box(ctx, look.skin, x + dx, top + dy + height - 2, 3, 2);
  };
  const still = !actor.path.length;
  if (still && actor.status === 'awaiting') {
    arm(-9, 13);
    const wave = Math.floor(time * 6) % 2;
    framed(ctx, look.shirt, x + 7 + wave, top + 5, 3, 9);
    box(ctx, look.skin, x + 7 + wave, top + 2, 4, 4);
  } else if (still && actor.activity === 'work' && actor.pose !== 'read') {
    const tap = Math.floor(time * (actor.pose === 'type' ? 12 : 4)) % 2;
    arm(-9, 12 - tap);
    arm(6, 11 + tap);
  } else if (still && actor.activity === 'coffee') {
    arm(-9, 13);
    arm(6, 11, 6);
    framed(ctx, '#ffffff', x + 8, top + (Math.floor(time) % 3 ? 15 : 9), 5, 5);
  } else {
    arm(-9, 13 + (stride === 1 ? -1 : 0));
    arm(6, 13 + (stride === 3 ? -1 : 0));
  }
}

function drawHair(ctx, x, top, look, back) {
  box(ctx, look.hair, x - 6, top, 12, 4);
  if (back) box(ctx, look.hair, x - 5, top + 3, 10, 6);
  if (look.style === 1) {
    box(ctx, look.hair, x - 6, top + 3, 2, 10);
    box(ctx, look.hair, x + 4, top + 3, 2, 10);
  } else if (look.style === 2) box(ctx, look.hair, x - 3, top - 3, 6, 4);
  else if (look.style === 3) box(ctx, look.hair, x - 6, top + 3, 3, 3);
}

/** A dark name tag or a white speech bubble inside the given rectangle. */
export function drawTag(ctx, rectangle, text, { bubble = false, alert = false, selected = false } = {}) {
  const { x, y, w, h } = rectangle;
  if (bubble) framed(ctx, alert ? '#ffd166' : '#ffffff', x + 1, y + 1, w - 2, h - 2);
  else box(ctx, selected ? '#b5651d' : '#1d1a24d9', x, y, w, h);
  ctx.fillStyle = bubble ? INK : '#ffffff';
  ctx.fillText(text, x + 4, y + h - 3);
}
