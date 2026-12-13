import { type TransformNode, type Vector3 } from './babylon.ts';

/** Shares geometry/materials with the original; cancellation only disposes the clone. */
export class PlacementPreview {
  readonly root: TransformNode;
  constructor(source: TransformNode) {
    this.root = source.clone('relocation-preview', null)!;
    this.root.metadata = null;
    for(const mesh of this.root.getChildMeshes()) { mesh.isPickable=false;mesh.metadata=null;mesh.visibility=.55; }
    this.root.setEnabled(false);
  }
  show(position: Vector3, rotation: number) {
    this.root.position.copyFrom(position);this.root.rotation.y=rotation*Math.PI/2;this.root.setEnabled(true);
  }
  hide() { this.root.setEnabled(false); }
  dispose() { this.root.dispose(); }
}
