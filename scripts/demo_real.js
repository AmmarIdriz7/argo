// scripts/demo_real.js: the animation check of the demo with the browser's real frame timer.
//
//   .venv/bin/python scripts/polite.py -- node scripts/demo_real.js
//
// tests/test_demo_page.py runs the same check with ?frames=timer and virtual time: fast, but the page's frame
// clock is then a plain timer. This script runs it in real time, in headless Chrome, with the browser's own frame
// timer, as on the day of the talk. It takes about 2 minutes. One Chrome, closed at the end. It needs node 22 or
// newer. It talks to Chrome only on this machine (the DevTools port on 127.0.0.1), no network.
const { spawn } = require('child_process');
const fs = require('fs');
const os = require('os');
const path = require('path');

const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const PORT = 9347;
const PAGE = 'file://' + path.resolve(__dirname, '..', 'viewer', 'demo', 'index.html') + '?animtest=1';
const LIMIT_S = 360;
const READ = "(document.getElementById('animtest') || {}).textContent || ''";
const sleep = (ms) => new Promise((ok) => setTimeout(ok, ms));

async function main() {
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'argo-demo-chrome-'));   // an empty browser profile
  const chrome = spawn(CHROME, ['--headless=new', '--disable-gpu', '--window-size=1280,720', '--no-first-run',
    '--remote-debugging-port=' + PORT, '--user-data-dir=' + profile, 'about:blank'], { stdio: 'ignore' });
  let code = 1;
  try {
    let tab = null;
    for (let i = 0; i < 50 && !tab; i++) {   // wait until Chrome answers
      await sleep(200);
      try {
        tab = (await (await fetch('http://127.0.0.1:' + PORT + '/json/list')).json()).find((t) => t.type === 'page');
      } catch (e) { /* not up yet */ }
    }
    if (!tab) throw new Error('Chrome did not start');
    const ws = new WebSocket(tab.webSocketDebuggerUrl);
    await new Promise((ok, bad) => { ws.onopen = ok; ws.onerror = bad; });
    const waiting = {};
    let id = 0;
    ws.onmessage = (m) => { const d = JSON.parse(m.data); if (waiting[d.id]) { waiting[d.id](d.result); delete waiting[d.id]; } };
    const send = (method, params) => new Promise((ok) => { waiting[++id] = ok; ws.send(JSON.stringify({ id, method, params })); });
    await send('Page.navigate', { url: PAGE });
    const start = process.hrtime.bigint();
    const seconds = () => Number(process.hrtime.bigint() - start) / 1e9;
    let text = '';
    while (!text && seconds() < LIMIT_S) {   // the page writes its result when it has played everything
      await sleep(2000);
      const r = await send('Runtime.evaluate', { expression: READ, returnByValue: true });
      text = (r && r.result && r.result.value) || '';
    }
    if (!text) throw new Error('no result after ' + LIMIT_S + ' s');
    const res = JSON.parse(text);
    console.log(text);
    console.log((res.ok ? 'ok' : 'NOT OK') + ': ' + res.steps + ' steps, ' + res.problems.length + ' problems, ' +
      seconds().toFixed(0) + ' s of real time, frame clock: the browser');
    code = res.ok ? 0 : 1;
    ws.close();
  } catch (e) {
    console.error('demo_real: ' + e.message);
  } finally {
    chrome.kill();
    await sleep(500);
    fs.rmSync(profile, { recursive: true, force: true });
  }
  process.exit(code);
}

main();
