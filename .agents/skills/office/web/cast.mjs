// Who the characters are: a name, a short role and a stable look per agent type.

const CAST = {
  pm: ['Rami', 'PM'],
  'code-explorer': ['Pax', 'Explorer'],
  'code-reviewer': ['Nora', 'Reviewer'],
  'db-architect': ['Idris', 'Database'],
  'devops-engineer': ['Vera', 'DevOps'],
  'dotnet-specialist': ['Hugo', '.NET'],
  'epistemic-debugger': ['Sana', 'Debugger'],
  'frontend-architect': ['Leo', 'Frontend'],
  'fullstack-architect': ['Maya', 'Fullstack'],
  'infra-reviewer': ['Tariq', 'Infra'],
  'legacy-analyst': ['Agnes', 'Legacy'],
  'node-specialist': ['Kenji', 'Node.js'],
  'python-specialist': ['Zola', 'Python'],
  'qa-engineer': ['Bruno', 'QA'],
  'risk-manager': ['Ines', 'Risk'],
  'security-auditor': ['Omar', 'Security'],
  'spec-reviewer': ['Frida', 'Specs'],
  'test-engineer': ['Ravi', 'Tests'],
  'ui-ux-architect': ['Lina', 'UI/UX'],
};

const SKIN = ['#f6cfa8', '#e8b088', '#c98a5e', '#9c6644', '#7a4a30'];
const HAIR = ['#2b1d16', '#5a3825', '#8d5a2b', '#c98b3c', '#1b1b24', '#7d7d86', '#a4442f'];
const SHIRT = ['#c2556b', '#4f7cac', '#6a994e', '#8e6bb8', '#d08c3f', '#3d8f8a', '#a15c5c', '#586994'];

function hash(text) {
  let value = 2166136261;
  for (const char of text) value = Math.imul(value ^ char.codePointAt(0), 16777619);
  return value >>> 0;
}

export function identity(key) {
  const type = key.split('#')[0];
  const [name, role] = CAST[type] ?? [type, 'Visitor'];
  return { name, role: key.includes('#') ? 'Visitor' : role };
}

export function lookOf(key) {
  const seed = hash(key);
  const choose = (list, shift) => list[(seed >>> shift) % list.length];
  return { skin: choose(SKIN, 0), hair: choose(HAIR, 5), shirt: choose(SHIRT, 10), style: (seed >>> 15) % 4, glasses: (seed >>> 19) % 4 === 0 };
}
