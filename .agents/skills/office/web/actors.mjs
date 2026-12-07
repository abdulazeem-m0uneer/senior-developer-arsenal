// Behaviour of the people: at the desk while working, breaks around the office while idle.
import { DESKS, ENTRANCE, PM_DESK, SPOTS, findPath } from './world.mjs';

const RUSH = 9; // tiles per second when work arrives
const STROLL = 3.2;
const BREAKS = ['wander', 'wander', 'coffee', 'chat', 'meeting', 'sofa'];
const SMALL_TALK = [['ship it?', 'after tests'], ['coffee?', 'always'], ['flaky again', 'read the log'],
  ['nice diff', 'small diff'], ['any bugs?', 'none reported'], ['lunch?', 'one more PR']];

const busy = (status) => status !== 'idle';
const place = (tile) => `${tile.x},${tile.y}`;

export function createSim({ reducedMotion = false, random = Math.random } = {}) {
  const actors = new Map();
  const staffDesks = DESKS.filter((desk) => !desk.temp);
  let synced = false;

  const pick = (list) => list[Math.floor(random() * list.length)];
  const taken = () => new Set([...actors.values()].flatMap((actor) =>
    [place(actor.path.at(-1) ?? actor.pos), place(actor.desk.seat)]));
  const free = (spots) => {
    const used = taken();
    return spots.filter((spot) => !used.has(place(spot)));
  };

  function deskFor(member) {
    if (member.key === 'pm') return PM_DESK;
    const used = new Set([...actors.values()].map((actor) => place(actor.desk.seat)));
    const open = (desks) => desks.find((desk) => !used.has(place(desk.seat)));
    const own = member.visitor ? open(DESKS.filter((desk) => desk.temp)) : open(staffDesks);
    if (own) return own;
    const spare = [...SPOTS.wander, ...SPOTS.meeting].find((spot) => !used.has(place(spot)));
    return { seat: spare ?? ENTRANCE, temp: true };
  }

  function walkTo(actor, target) {
    // finish the step in progress first, so nobody cuts across a desk when plans change
    const next = actor.path[0] ?? actor.pos;
    const from = { x: Math.round(next.x), y: Math.round(next.y) };
    const rest = findPath(from, target);
    actor.path = place(from) === place(actor.pos) ? rest : [from, ...rest];
    if (reducedMotion) {
      actor.pos = { ...target };
      actor.path = [];
    }
  }

  function arrive(member) {
    const desk = deskFor(member);
    const resting = free(SPOTS.wander);
    let pos = desk.seat;
    if (member.visitor && synced) pos = ENTRANCE;
    else if (!busy(member.status) && !reducedMotion && member.key !== 'pm' && resting.length) pos = pick(resting);
    const actor = { key: member.key, type: member.type, desk, pos: { ...pos }, path: [], status: 'idle', pose: 'read',
      activity: 'idle', bubble: '', bubbleFor: 0, wait: random() * 4, facing: 'down', walked: 0, leaving: false };
    actors.set(member.key, actor);
    return actor;
  }

  function say(actor, text, seconds = 3) {
    actor.bubble = text;
    actor.bubbleFor = seconds;
  }

  function assign(actor, member) {
    const was = actor.status;
    actor.status = member.status;
    actor.pose = member.pose;
    actor.task = member.task;
    actor.leaving = false;
    if (busy(member.status)) {
      if (!busy(was)) {
        say(actor, 'on it');
        actor.activity = 'walk';
        walkTo(actor, actor.desk.seat);
      }
      if (member.status === 'awaiting') say(actor, 'awaiting you', Infinity);
      else if (was === 'awaiting') say(actor, '', 0);
    } else if (busy(was)) {
      say(actor, 'done');
      actor.activity = 'idle';
      actor.wait = 0.8;
    }
  }

  function sync(snapshot) {
    const members = [{ key: 'pm', type: 'pm', visitor: false, ...snapshot.pm }, ...snapshot.engineers];
    for (const member of members) assign(actors.get(member.key) ?? arrive(member), member);
    const present = new Set(members.map((member) => member.key));
    for (const actor of actors.values()) {
      if (present.has(actor.key) || actor.leaving) continue;
      Object.assign(actor, { leaving: true, status: 'idle', activity: 'walk' });
      say(actor, 'bye');
      walkTo(actor, ENTRANCE);
    }
    synced = true;
  }

  function startChat(actor) {
    const partner = pick([...actors.values()].filter((other) =>
      other !== actor && !busy(other.status) && !other.leaving && !other.path.length && other.activity !== 'chat'));
    const used = taken();
    const pairs = [];
    for (let i = 0; i < SPOTS.chat.length; i += 2) {
      const pair = [SPOTS.chat[i], SPOTS.chat[i + 1]];
      if (pair.every((spot) => !used.has(place(spot)))) pairs.push(pair);
    }
    if (!partner || !pairs.length) return false;
    const lines = pick(SMALL_TALK);
    const spots = pick(pairs);
    [actor, partner].forEach((talker, index) => {
      Object.assign(talker, { activity: 'chat', line: lines[index], wait: 7 + index, turn: index, said: false });
      walkTo(talker, spots[index]);
    });
    return true;
  }

  function takeBreak(actor) {
    const kind = pick(BREAKS);
    if (kind === 'chat' && startChat(actor)) return;
    const name = kind === 'chat' ? 'wander' : kind;
    const spots = free(SPOTS[name]);
    if (!spots.length) {
      actor.wait = 2;
      return;
    }
    actor.activity = name;
    actor.wait = name === 'wander' ? 2 + random() * 3 : 6 + random() * 6;
    walkTo(actor, pick(spots));
  }

  function move(actor, distance) {
    let left = distance;
    while (left > 0 && actor.path.length) {
      const next = actor.path[0];
      const dx = next.x - actor.pos.x;
      const dy = next.y - actor.pos.y;
      const gap = Math.abs(dx) + Math.abs(dy);
      if (gap) actor.facing = Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? 'right' : 'left') : (dy > 0 ? 'down' : 'up');
      if (gap <= left) {
        actor.pos = { ...next };
        actor.path.shift();
      } else {
        actor.pos = { x: actor.pos.x + Math.sign(dx) * left, y: actor.pos.y + Math.sign(dy) * left };
      }
      actor.walked += Math.min(gap, left);
      left -= gap;
    }
  }

  function settle(actor, seconds) {
    if (busy(actor.status)) {
      actor.activity = 'work';
      actor.facing = actor.key === 'pm' ? 'down' : 'up';
      return;
    }
    if (actor.activity === 'meeting') actor.facing = actor.pos.y < 6 ? 'down' : 'up';
    if (actor.activity === 'chat') {
      actor.facing = actor.turn ? 'left' : 'right';
      if (!actor.said && actor.wait <= (actor.turn ? 4 : 6)) {
        actor.said = true;
        say(actor, actor.line);
      }
    }
    actor.wait -= seconds;
    if (!reducedMotion && actor.wait <= 0) takeBreak(actor);
  }

  function step(seconds) {
    for (const actor of [...actors.values()]) {
      if (actor.bubbleFor > 0) {
        actor.bubbleFor -= seconds;
        if (actor.bubbleFor <= 0) actor.bubble = '';
      }
      if (actor.path.length) move(actor, (busy(actor.status) ? RUSH : STROLL) * seconds);
      else if (actor.leaving) actors.delete(actor.key);
      else settle(actor, seconds);
    }
  }

  return { actors, sync, step };
}
