import type { Anim, Atlas } from '../atlas';
import { pt } from './parts';

export class ArtAliases {
  private readonly saved = new Map<string, Anim | undefined>();
  private readonly map: Map<string, Anim> | null;

  constructor(atlas: Atlas) {
    const m = (atlas as unknown as { anims?: unknown }).anims;
    this.map = m instanceof Map ? (m as Map<string, Anim>) : null;
    if (!this.map) return;
    const boulder = atlas.get('l2.boulder');
    if (boulder) this.set('haz.boulder', boulder);
    const block = atlas.get('l2.block');
    const hook = atlas.get('l2.hook');
    const chain = atlas.get('l2.chain');
    if (block && hook && chain) {
      const hang = pt((block.meta as { hang?: unknown }).hang, [0, 1.42]);
      const eye = pt(hook.meta.eye, [0, 1.15]);
      this.set('haz.log', { ...block, key: 'haz.log', meta: { ...block.meta, rings: [[0, hang[1] + eye[1]]] } });
      this.set('sup.rope', chain);
    }
  }

  private set(key: string, a: Anim): void {
    if (!this.map) return;
    if (!this.saved.has(key)) this.saved.set(key, this.map.get(key));
    this.map.set(key, a);
  }

  restore(): void {
    if (!this.map) return;
    for (const [k, a] of this.saved) {
      if (a) this.map.set(k, a);
      else this.map.delete(k);
    }
    this.saved.clear();
  }
}
