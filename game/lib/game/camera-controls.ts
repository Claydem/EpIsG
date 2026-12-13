import type { ArcRotateCamera } from './babylon.ts';

export function configureOrbit(camera: ArcRotateCamera) {
  camera.lowerAlphaLimit = null;
  camera.upperAlphaLimit = null;
  // A short left click belongs to the game; dragging pans on either map layer.
  camera.attachControl(false, false, 1);
  // Babylon 9.25 resolves explicit button mappings; changing the pan button alone leaves right-drag unmapped.
  camera.movement.input.setInteraction('pointer', { button: 2 }, 'rotate');
  camera.movement.input.setInteraction('pointer', { button: 1 }, 'pan');
  camera.movement.input.setInteraction('pointer', { button: 0 }, 'pan');
  camera.movement.input.setInteraction('pointer', { button: 0, modifiers: { shift: true } }, 'pan');
  // Reserve Shift + left drag for painting paths. Babylon caches this entry on pointer-down.
  const paint = camera.movement.input.getEntry('pointer', 'pan', { button: 0, modifiers: { shift: true } });
  if (paint) paint.sensitivity = 0;
  const pointers = camera.inputs.attached.pointers as unknown as { buttons: number[]; angularSensibilityX: number; angularSensibilityY: number } | undefined;
  if (pointers) { pointers.buttons = [0, 1, 2]; pointers.angularSensibilityX = 450; pointers.angularSensibilityY = 600; }
}

/** Track the entire gesture, including a drag that returns to its starting point. */
export class MapPointerGesture {
  private start?: { id: number; x: number; y: number };
  moved = false;
  painting = false;
  begin(id: number, x: number, y: number, painting: boolean) {
    this.start = { id, x, y }; this.moved = false; this.painting = painting;
  }
  move(id: number, x: number, y: number) {
    if (this.start?.id === id && Math.hypot(x-this.start.x,y-this.start.y)>8) this.moved = true;
  }
  end(id: number, x: number, y: number) {
    this.move(id,x,y);
    const click = this.start?.id === id && !this.moved && !this.painting;
    this.cancel(); return click;
  }
  cancel() { this.start = undefined; this.moved = false; this.painting = false; }
}
