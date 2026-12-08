// The text side of the office: header, tabs and the roster. All content is set as text, never as HTML.
import { identity, lookOf } from './cast.mjs';

const $ = (id) => document.getElementById(id);
const el = (tag, className, text) => {
  const node = document.createElement(tag);
  node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
};

function duration(seconds) {
  if (seconds < 60) return `${Math.max(0, Math.floor(seconds))}s`;
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m`;
  return `${Math.floor(seconds / 3600)}h ${Math.floor((seconds % 3600) / 60)}m`;
}

const who = (key) => `${identity(key).name} (${identity(key).role})`;

/** PM first, then whoever needs the user, then working, then free. DOM order, so tab order matches. */
export function rosterOrder(members) {
  const rank = (member) => (member.key === 'pm' ? -1 : { awaiting: 0, working: 1, idle: 2 }[member.status]);
  return [...members].sort((a, b) => rank(a) - rank(b));
}

export function createPanel() {
  const cards = new Map();
  let state = null;
  let tab = 'activity';
  let selected = 'pm';

  const members = () => [{ key: 'pm', ...state.pm }, ...state.engineers];

  function select(key) {
    selected = key;
    show('agent');
  }

  function show(name) {
    tab = name;
    for (const button of $('tabs').children) button.setAttribute('aria-pressed', String(button.dataset.tab === name));
    if (state) render();
  }

  for (const button of $('tabs').children) button.addEventListener('click', () => show(button.dataset.tab));

  function card(key) {
    const button = el('button', 'card');
    button.type = 'button';
    const face = el('span', 'face');
    face.style.background = lookOf(key).shirt;
    face.setAttribute('aria-hidden', 'true');
    const parts = { name: el('span', 'name', who(key)), status: el('span', 'badge'), task: el('span', 'task') };
    button.append(face, parts.name, parts.status, parts.task);
    button.addEventListener('click', () => select(key));
    cards.set(key, { button, parts });
  }

  function renderRoster() {
    const list = rosterOrder(members());
    const present = new Set(list.map((member) => member.key));
    for (const [key, { button }] of cards) {
      if (present.has(key)) continue;
      button.remove();
      cards.delete(key);
    }
    list.forEach((member, index) => {
      if (!cards.has(member.key)) card(member.key);
      const { button, parts } = cards.get(member.key);
      const since = member.since ? ` ${duration(state.now - member.since)}` : '';
      parts.status.textContent = `${member.status}${since}${member.model ? ` · ${member.model}` : ''}`;
      parts.status.dataset.status = member.status;
      parts.task.textContent = member.task || (member.status === 'idle' ? 'no task' : '');
      if ($('roster').children[index] !== button) {
        const focused = document.activeElement === button;
        $('roster').insertBefore(button, $('roster').children[index] ?? null);
        if (focused) button.focus();
      }
      button.setAttribute('aria-pressed', String(member.key === selected));
    });
  }

  const row = (title, detail) => {
    const item = el('li', 'row');
    item.append(el('span', 'row-title', title), el('span', 'row-detail', detail));
    return item;
  };

  const rows = {
    activity: () => state.activity.map((entry) =>
      row(`${who(entry.who)}: ${entry.tool}`, `${entry.label ? `${entry.label} · ` : ''}${duration(state.now - entry.t)} ago`)),
    tasks: () => state.tasks.map((task) =>
      row(task.title || 'Task started before the office opened',
        `${who(task.who)} · ${task.status} · ${duration((task.end ?? state.now) - task.start)}`)),
    agent: () => {
      const member = members().find((item) => item.key === selected);
      if (!member) return [row(who(selected), 'has left the office')];
      const head = [row(who(member.key), member.status), row('Current task', member.task || 'none')];
      if (member.since && member.status !== 'idle') head.push(row('Time on it', duration(state.now - member.since)));
      if (member.key === 'pm') return head.concat(member.sessions.map((session) => row(`Session ${session.id}`, session.status)));
      return head.concat(member.tools.map((tool) => row(tool.tool, `${tool.label} · ${duration(state.now - tool.t)} ago`)));
    },
  };

  function render() {
    const list = rows[tab]();
    $('list').replaceChildren(...(list.length ? list : [row('Nothing yet', 'Activity appears as your sessions work.')]));
    renderRoster();
  }

  return {
    select,
    selected: () => selected,
    update(next) {
      state = next;
      $('project').textContent = state.project;
      $('pm-status').textContent = state.pm.status;
      $('pm-status').dataset.status = state.pm.status;
      const working = state.engineers.filter((member) => member.status !== 'idle').length;
      $('summary').textContent = `${working} working, ${state.engineers.length - working} free`;
      render();
    },
    connection(online) {
      $('connection').textContent = online ? 'live' : 'office closed: run the office command again';
      $('connection').dataset.status = online ? 'working' : 'awaiting';
    },
  };
}
