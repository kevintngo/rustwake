import { chromium } from 'playwright-core';
import fs from 'node:fs';
import path from 'node:path';

const argv = process.argv.slice(2);
if (argv.length < 2) {
  console.log('usage: node tools/shot.mjs <url or ?query> <out.png> [--size 844x390] [--scale 1] [--steps \'[{"wait":800},{"click":[422,270]},{"down":"KeyD"},{"wait":3000},{"shot":"a.png"},{"up":"KeyD"},{"press":"Space"},{"eval":"1+1"}]\']');
  process.exit(1);
}
const opt = (name, d) => {
  const i = argv.indexOf('--' + name);
  return i >= 0 ? argv[i + 1] : d;
};
const base = process.env.RUSTWAKE_URL || 'http://127.0.0.1:5188/';
const url = /^https?:/.test(argv[0]) ? argv[0] : base + (argv[0].startsWith('?') ? argv[0] : argv[0].replace(/^\//, ''));
const out = argv[1];
const [W, H] = opt('size', '844x390').split('x').map(Number);
const scale = Number(opt('scale', '1'));
const steps = JSON.parse(opt('steps', '[{"wait":2500}]'));
const chrome = process.env.CHROME || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';

const browser = await chromium.launch({
  headless: true,
  executablePath: chrome,
  args: ['--hide-scrollbars', '--mute-audio', '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--autoplay-policy=no-user-gesture-required'],
});
const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: scale });
const errors = [];
page.on('console', (m) => {
  if (m.type() === 'error') errors.push(m.text());
});
page.on('pageerror', (e) => errors.push(String(e)));
await page.goto(url, { waitUntil: 'load' });
const save = async (file) => {
  fs.mkdirSync(path.dirname(path.resolve(file)), { recursive: true });
  await page.screenshot({ path: file });
  console.log('wrote', file);
};
for (const s of steps) {
  if (s.wait !== undefined) await page.waitForTimeout(s.wait);
  else if (s.click) await page.mouse.click(s.click[0], s.click[1]);
  else if (s.down) await page.keyboard.down(s.down);
  else if (s.up) await page.keyboard.up(s.up);
  else if (s.press) await page.keyboard.press(s.press);
  else if (s.shot) await save(s.shot);
  else if (s.eval) console.log('eval:', JSON.stringify(await page.evaluate(s.eval)));
}
await save(out);
if (errors.length) console.log('console errors:\n' + errors.slice(0, 20).join('\n'));
else console.log('no console errors');
await browser.close();
