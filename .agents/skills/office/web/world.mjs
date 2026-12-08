// The floor plan on a tile grid: walls, furniture, desks, break spots and pathfinding.

export const TILE = 16;
export const COLS = 60;
export const ROWS = 37;
export const ENTRANCE = { x: 29, y: 35 };

const rect = (kind, x, y, w, h) => ({ kind, x, y, w, h });
const at = (x, y) => ({ x, y });
const deskAt = (x, y, temp) => ({ ...rect('desk', x, y, 4, 2), seat: at(x + 1, y + 2), temp });

export const PM_DESK = { ...rect('pm-desk', 4, 6, 4, 2), seat: at(5, 5), temp: false };

export const DESKS = [13, 19, 25, 31].flatMap((y, row) =>
  [3, 12, 21, 34, 43, 52].map((x) => deskAt(x, y, row === 3)));

export const WALLS = [
  rect('wall', 0, 0, COLS, 3), rect('wall', 0, 36, COLS, 1), rect('wall', 0, 3, 1, 33), rect('wall', 59, 3, 1, 33),
  rect('wall', 11, 3, 1, 8), rect('wall', 31, 3, 1, 8), rect('wall', 43, 3, 1, 8),
  rect('wall', 1, 11, 6, 1), rect('wall', 9, 11, 11, 1), rect('wall', 23, 11, 9, 1),
  rect('wall', 43, 11, 5, 1), rect('wall', 53, 11, 6, 1),
];

export const FURNITURE = [
  PM_DESK, ...DESKS,
  rect('table', 15, 6, 13, 2),
  rect('coffee', 45, 3, 3, 2), rect('fridge', 49, 3, 2, 2), rect('shelf', 55, 3, 3, 2),
  rect('sofa', 52, 7, 6, 1), rect('whiteboard', 34, 3, 7, 1),
  rect('plant', 1, 3, 1, 1), rect('plant', 10, 10, 1, 1), rect('plant', 12, 3, 1, 1), rect('plant', 30, 3, 1, 1),
  rect('plant', 42, 10, 1, 1), rect('plant', 1, 35, 1, 1), rect('plant', 58, 35, 1, 1), rect('cooler', 41, 3, 1, 2),
];

export const SPOTS = {
  coffee: [at(45, 5), at(47, 5), at(49, 5), at(41, 5)],
  sofa: [at(52, 8), at(54, 8), at(56, 8)],
  meeting: [16, 19, 22, 25].flatMap((x) => [at(x, 5), at(x, 8)]),
  chat: [[at(34, 8), at(36, 8)], [at(9, 17), at(11, 17)], [at(28, 23), at(30, 23)], [at(49, 29), at(51, 29)]].flat(),
  wander: [at(33, 5), at(39, 6), at(9, 9), at(2, 17), at(30, 17), at(49, 17), at(10, 23), at(40, 23),
    at(57, 23), at(18, 29), at(32, 29), at(2, 29), at(57, 29), at(20, 35), at(40, 35), at(8, 35), at(52, 35)],
};

const blocked = new Set();
for (const item of [...WALLS, ...FURNITURE]) {
  for (let x = item.x; x < item.x + item.w; x += 1) {
    for (let y = item.y; y < item.y + item.h; y += 1) blocked.add(y * COLS + x);
  }
}

export function walkable(x, y) {
  return x >= 0 && y >= 0 && x < COLS && y < ROWS && !blocked.has(y * COLS + x);
}

/** Shortest 4-way path from one tile to another, without the start tile; empty when there is none. */
export function findPath(from, to) {
  const start = from.y * COLS + from.x;
  const goal = to.y * COLS + to.x;
  if (!walkable(to.x, to.y) || start === goal) return [];
  const previous = new Map([[start, null]]);
  const queue = [start];
  for (let head = 0; head < queue.length; head += 1) {
    const current = queue[head];
    if (current === goal) {
      const path = [];
      for (let node = goal; node !== start; node = previous.get(node)) path.push(at(node % COLS, Math.floor(node / COLS)));
      return path.reverse();
    }
    const x = current % COLS;
    const y = Math.floor(current / COLS);
    for (const [nx, ny] of [[x + 1, y], [x - 1, y], [x, y + 1], [x, y - 1]]) {
      const next = ny * COLS + nx;
      if (walkable(nx, ny) && !previous.has(next)) {
        previous.set(next, current);
        queue.push(next);
      }
    }
  }
  return [];
}
