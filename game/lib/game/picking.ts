import type { AbstractMesh } from './babylon.ts';

// A custom Babylon picking predicate replaces the default visibility checks.
// Disabled parents hide the other island layer but its geometry still exists.
export function visiblePickTarget(mesh: AbstractMesh) {
  return mesh.isEnabled() && mesh.isVisible && mesh.isPickable;
}

export function selectableEntity(mesh: AbstractMesh) {
  return (
    visiblePickTarget(mesh) &&
    !!(
      mesh.metadata?.building ||
      mesh.metadata?.orderVip ||
      mesh.metadata?.statueGroup
    )
  );
}
