import { Mesh, type AssetContainer } from './babylon.ts';
/** Preserve material and vertex layout; some exported tubes have no UV attribute. */
export function flattenPrototype(container: AssetContainer): Mesh[] {
  const groups = new Map<string, Mesh[]>();
  for (const mesh of container.meshes) {
    if (
      !(mesh instanceof Mesh) ||
      !mesh.material ||
      !mesh.getTotalVertices()
    )
      continue;
    mesh.computeWorldMatrix(true);
    const key =
      mesh.material.uniqueId +
      ':' +
      mesh.getVerticesDataKinds().sort().join(',');
    const group = groups.get(key) ?? [];
    group.push(mesh);
    groups.set(key, group);
  }
  const parts: Mesh[] = [];
  for (const group of groups.values()) {
    const merged = Mesh.MergeMeshes(group, true, true);
    if (merged) {
      merged.parent = null;
      merged.isPickable = false;
      merged.setEnabled(false);
      parts.push(merged);
    }
  }
  for (const node of container.transformNodes) node.dispose();
  return parts;
}
