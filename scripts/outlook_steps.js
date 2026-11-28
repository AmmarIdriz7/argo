// Checks the path of the mail preview (viewer/outlook/app.js) without a browser, and prints its steps as JSON.
// Run: node scripts/outlook_steps.js
'use strict';
const path = require('path');
const dir = path.join(__dirname, '..', 'viewer', 'outlook');
global.window = {};
require(path.join(dir, 'data.js'));
const app = require(path.join(dir, 'app.js'));

const problems = [];
const steps = app.STEPS.map((step, n) => {
  const a = app.stateAt(n), b = app.stateAt(n);
  if (JSON.stringify(a) !== JSON.stringify(b)) problems.push(`step ${n}: stateAt gives two different states`);
  const html = app.html(a);
  // the thing to click must be in the drawing of its step
  const mark = step.target.startsWith('#') ? `id="${step.target.slice(1)}"` : step.target.split('.').filter(Boolean).pop();
  if (!html.includes(mark)) problems.push(`step ${n}: ${step.target} is not drawn`);
  // score before feedback: right or wrong shows only after the person's reply
  if (a.phase !== 'sent' && html.includes('class="verdict')) problems.push(`step ${n}: a verdict before the reply`);
  if (/\{\w+\}/.test(html)) problems.push(`step ${n}: a {placeholder} is not filled in`);
  const coach = step.coach ? app.fill(app.T.coach[step.coach], app.V) : null;
  return { n, id: step.id, target: step.target, coach, phase: a.phase, scene: a.scene };
});
console.log(JSON.stringify({ ok: problems.length === 0, problems, steps }, null, 1));
process.exit(problems.length ? 1 : 0);
