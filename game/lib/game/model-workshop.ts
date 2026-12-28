import type {
  GlowLayer,
  Mesh,
  Scene,
  StandardMaterial,
  TransformNode,
} from './babylon.ts';

/** Minimal primitive geometry factory shared by stylized humanoid/actor renderers. */
export interface Workshop {
  scene: Scene;
  glow: GlowLayer;
  mat(color: string, alpha?: number): StandardMaterial;
  box(
    n: string,
    w: number,
    h: number,
    d: number,
    x: number,
    y: number,
    z: number,
    c: string,
    parent?: TransformNode,
  ): Mesh;
  cylinder(
    n: string,
    diameter: number,
    height: number,
    x: number,
    y: number,
    z: number,
    c: string,
    parent?: TransformNode,
    top?: number,
    sides?: number,
  ): Mesh;
  sphere(
    n: string,
    size: number,
    x: number,
    y: number,
    z: number,
    c: string,
    parent?: TransformNode,
  ): Mesh;
}
