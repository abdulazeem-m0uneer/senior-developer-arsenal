// Name tags and bubbles that never cover each other.

const clamp = (value, max) => Math.min(Math.max(value, 0), Math.max(max, 0));
const overlaps = (a, b) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;

/** items: {id, x, y, w, h} wanted top-left corners. Returns id -> free rectangle inside bounds. */
export function placeLabels(items, bounds) {
  const placed = new Map();
  const taken = [];
  for (const item of [...items].sort((a, b) => a.y - b.y || a.x - b.x)) {
    const box = { x: clamp(item.x, bounds.width - item.w), y: clamp(item.y, bounds.height - item.h), w: item.w, h: item.h };
    const spot = nearestFree(box, taken, bounds);
    placed.set(item.id, spot);
    taken.push(spot);
  }
  return placed;
}

// Try the wanted row, then rows above and below, then neighbouring columns.
function nearestFree(box, taken, bounds) {
  const rows = Math.ceil(bounds.height / (box.h + 1));
  const columns = Math.ceil(bounds.width / (box.w + 1));
  for (let column = 0; column <= columns * 2; column += 1) {
    const x = clamp(box.x + zigzag(column) * (box.w + 1), bounds.width - box.w);
    for (let row = 0; row <= rows * 2; row += 1) {
      const candidate = { ...box, x, y: clamp(box.y - zigzag(row) * (box.h + 1), bounds.height - box.h) };
      if (!taken.some((other) => overlaps(candidate, other))) return candidate;
    }
  }
  return box; // only when the floor cannot hold every label
}

// 0, 1, -1, 2, -2, ...
const zigzag = (step) => (step % 2 ? (step + 1) / 2 : -step / 2);
