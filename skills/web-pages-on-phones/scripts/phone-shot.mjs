// Screenshot a page at a real phone viewport through the Chrome DevTools Protocol.
// Start Chrome first: "<chrome>" --headless=new --remote-debugging-port=9333 --user-data-dir=<tmp dir> about:blank
// Usage: node phone-shot.mjs <port> <url> <out.png> <width> <dark 0|1> [fullPage 0|1]
// Prints scrollWidth vs clientWidth, loaded fonts, elements wider than the viewport, console errors.
import { writeFileSync } from 'node:fs';
const [port, url, out, width, dark, full = '1'] = process.argv.slice(2);
const list = await (await fetch(`http://127.0.0.1:${port}/json/new?about:blank`, { method: 'PUT' })).json();
const ws = new WebSocket(list.webSocketDebuggerUrl);
await new Promise((r) => ws.addEventListener('open', r));
let id = 0;
const pending = new Map();
const logs = [];
ws.addEventListener('message', (e) => {
  const m = JSON.parse(e.data);
  if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
  if (m.method === 'Runtime.consoleAPICalled') logs.push(`console.${m.params.type}: ${m.params.args.map((a) => a.value ?? a.description).join(' ')}`);
  if (m.method === 'Log.entryAdded') logs.push(`log.${m.params.entry.level}: ${m.params.entry.text}`);
  if (m.method === 'Runtime.exceptionThrown') logs.push(`exception: ${m.params.exceptionDetails.exception?.description ?? m.params.exceptionDetails.text}`);
});
const send = (method, params = {}) => new Promise((r) => { const i = ++id; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const w = Number(width);
const mobile = w < 600;
await send('Runtime.enable');
await send('Log.enable');
await send('Page.enable');
await send('Emulation.setDeviceMetricsOverride', { width: w, height: mobile ? 844 : 900, deviceScaleFactor: 1, mobile });
await send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: dark === '1' ? 'dark' : 'light' }] });
await send('Page.navigate', { url });
await new Promise((r) => setTimeout(r, 2500));
const ev = await send('Runtime.evaluate', { expression: 'JSON.stringify({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, h: document.documentElement.scrollHeight, fonts: [...document.fonts].filter(f=>f.status==="loaded").map(f=>f.family+" "+f.weight), href: location.href, theme: document.documentElement.dataset.theme || "", wide: [...document.querySelectorAll("body *")].filter(el=>el.getBoundingClientRect().right > document.documentElement.clientWidth + 1).slice(0,8).map(el=>el.tagName+"."+el.className)})', returnByValue: true });
console.log(ev.result.result.value);
const h = JSON.parse(ev.result.result.value).h;
const shot = await send('Page.captureScreenshot', full === '1'
  ? { format: 'png', captureBeyondViewport: true, clip: { x: 0, y: 0, width: w, height: h, scale: 1 } }
  : { format: 'png' });
writeFileSync(out, Buffer.from(shot.result.data, 'base64'));
console.log(logs.join('\n') || 'no console output');
ws.close();
