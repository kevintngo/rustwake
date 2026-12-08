import fs from 'node:fs';
import { open } from './rig.mjs';
const rep = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const film = await open({ level: rep.level, view: rep.view, scale: 1, snap: 'film/snap/20261208-194640', ppu: rep.ppu });
await film.start(rep);
await film.ff(Number(process.argv[3]));
for (let i = 0; i < Number(process.argv[4]); i++) {
  await film.ff(30);
  const s = await film.eval(() => {
    const w = window.rustwake.world;
    const l2 = w.l2;
    const a = l2.road.filter((r) => r.kind === 'arch').map((r) => `${r.active ? 'A' : '-'}x${r.x.toFixed(1)} vx${r.vx.toFixed(1)} w${r.warn.toFixed(2)}`).join(' ');
    return `${w.ticks} ${l2.phase} h${w.hero.x.toFixed(1)} archT${l2.archT.toFixed(2)} roadV${w.roadV} ${a}`;
  });
  console.log(s);
}
await film.close();
