import type { TransformNode } from './babylon.ts';
import { updateLiveMegaprojectRigs } from './megaproject-animations.ts';

export function animateMegaproject(root: TransformNode, time: number): void {
  updateLiveMegaprojectRigs(root, time);
}
