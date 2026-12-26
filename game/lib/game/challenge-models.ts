import {
  LoadAssetContainerAsync,
  Mesh,
  TransformNode,
  StandardMaterial,
  Color3,
  Vector3,
  type Scene,
  type ShadowGenerator,
} from './babylon.ts';
import { flattenPrototype } from './asset-geometry';
import { carveShrine } from './shrine-carvings.ts';
import { attachMegaprojectRig, type MegaprojectKind } from './megaproject-animations.ts';
import { attachBuildingRig, hasLiveBuildingRig } from './building-animations.ts';
import { applySubtleSkyReflection } from './lighting-pipeline.ts';
import type { Building } from './content';
const names: Record<string, string> = {
  // Sector I · Golden Coast
  pier: 'pier',
  lemonade: 'lemonade',
  cafe: 'cafe',
  gift: 'gift',
  casino: 'casino',
  warehouse: 'warehouse',
  // Sector II · Elite Residency
  house: 'house',
  bungalow: 'bungalow',
  airport: 'airport',
  museum: 'museum',
  garden: 'garden',
  lamp: 'lamp',
  bench: 'bench',
  bin: 'bin',
  // Sector III · Thrill Bay
  toilet: 'toilet',
  ringToss: 'ring-toss',
  miniGolf: 'mini-golf',
  lookout: 'lookout',
  beach: 'beach-zone',
  carousel: 'carousel',
  stage: 'open-air-stage',
  neverland: 'neverland',
  atlantis: 'atlantis',
  eden: 'eden',
  // Sector IV · Coastal Shield
  generator: 'generator',
  water: 'water',
  staff: 'staff',
  seawall: 'seawall',
  pump: 'pump-station',
  weatherStation: 'weather-station',
  pressCenter: 'press-center',
  newsOffice: 'news-office',
  // Sector V · Secret Sanctuary
  chapel: 'chapel',
  entrance: 'entrance',
  sealedEntrance: 'sealed-entrance',
  hall: 'hall',
  library: 'library',
  quarters: 'quarters',
};
/** Shared, flattened native prototypes. Instance geometry rather than loading every copy. */
export class ChallengeModels {
  private templates = new Map<string, Promise<Mesh[]>>();
  constructor(
    private scene: Scene,
    private shadow: ShadowGenerator,
    private load = LoadAssetContainerAsync,
  ) {}
  name(b: Building) {
    return b.kind === 'statue'
      ? 'deity-' + (b.god ?? 'cthulhu')
      : (names[b.kind] ??
          (['cafe', 'generator'].includes(b.kind) && b.level > 1
            ? b.kind + '-l' + b.level
            : null));
  }
  private loadPrototype(name: string, shrineGod: Building['god'] | null = null): Promise<Mesh[]> {
    let promise = this.templates.get(name);
    if (!promise) {
      promise = this.load(
        '/art/challenge/models/' + name + '.babylon',
        this.scene,
      ).then((container) => {
        if (this.scene.isDisposed) { container.dispose(); return []; }
        container.addAllToScene();
        try {
          const isBakedHero = container.meshes.some(
            (m) => m.name.endsWith('_hero_baked'),
          );
          if (isBakedHero) {
            for (const m of container.materials) {
              if (m instanceof StandardMaterial) {
                applySubtleSkyReflection(m, this.scene);
              }
            }
          }
          if (shrineGod && !isBakedHero) {
            // Legacy unbaked shrine fallback: linearize flat vertex colors and apply procedural carving.
            for (const m of container.materials) {
              if (!(m instanceof StandardMaterial)) continue;
              const rawLum = m.diffuseColor.r * 0.299 + m.diffuseColor.g * 0.587 + m.diffuseColor.b * 0.114;
              const isWarmMetal = m.diffuseColor.r > 0.52 && m.diffuseColor.r - m.diffuseColor.b > 0.18;
              const lin = m.diffuseColor.toLinearSpace();
              const scale = isWarmMetal ? 0.85 : rawLum > 0.4 ? 0.72 : 0.92;
              m.diffuseColor = new Color3(
                lin.r * scale * (isWarmMetal ? 1.04 : 0.92),
                lin.g * scale * (isWarmMetal ? 0.98 : 0.94),
                lin.b * scale * (isWarmMetal ? 0.86 : 1.14),
              );
              m.specularColor = isWarmMetal ? new Color3(.42, .34, .18) : new Color3(.18, .17, .22);
              m.specularPower = isWarmMetal ? 48 : 34;
              m.emissiveColor = m.diffuseColor.scale(0.28);
            }
            carveShrine(container, shrineGod);
          }
          const parts=flattenPrototype(container);
          if(!parts.length)throw new Error('Building asset contains no geometry: '+name);
          return parts;
        } catch (error) {
          container.dispose();
          throw error;
        }
      }).catch(error => {
        // A transient network failure must not poison this asset for the whole session.
        this.templates.delete(name);
        throw error;
      });
      this.templates.set(name, promise);
    }
    return promise;
  }
  async attach(b: Building, root: TransformNode, span: number) {
    const name = this.name(b);
    if (!name) return false;
    const shrineGod = b.kind === 'statue' ? b.god ?? 'cthulhu' : null;
    try {
      const parts = await this.loadPrototype(name, shrineGod);
      if (root.isDisposed() || this.scene.isDisposed) return true;
      if (!parts.length || parts.some(p => p.isDisposed() || !p.getTotalVertices()))
        throw new Error('Empty building prototype: ' + name);
      const isMega = b.kind === 'neverland' || b.kind === 'atlantis' || b.kind === 'eden';
      const visual = new TransformNode(isMega ? 'mega-visual-' + b.kind : 'challenge-model', this.scene);
      visual.parent = root;
      let min = new Vector3(Infinity, Infinity, Infinity),
        max = new Vector3(-Infinity, -Infinity, -Infinity);
      for (const part of parts) {
        part.computeWorldMatrix(true);
        const bounds = part.getBoundingInfo().boundingBox;
        min = Vector3.Minimize(min, bounds.minimumWorld);
        max = Vector3.Maximize(max, bounds.maximumWorld);
      }
      const scale =
          (span * 0.94) / Math.max(max.x - min.x, max.z - min.z, 0.01),
        cx = (min.x + max.x) / 2,
        cz = (min.z + max.z) / 2;
      if (![min.x,min.y,min.z,max.x,max.y,max.z,scale].every(Number.isFinite)) {
        visual.dispose();
        throw new Error('Invalid building bounds: ' + name);
      }
      for (const part of parts) {
        // Instances inherit shadow reception from the shared source mesh.
        part.receiveShadows = true;
        const instance = part.createInstance('challenge-part');
        instance.parent = visual;
        instance.position.set(-cx, -min.y, -cz);
        instance.metadata = { building: b.id };
        instance.isPickable = true;
        instance.isVisible = true;
        instance.visibility = 1;
        instance.setEnabled(true);
        this.shadow.addShadowCaster(instance);
      }
      visual.scaling.setAll(scale);
      // Native idols face +Z; the room entrance and default camera face their -Z side.
      if (shrineGod) visual.rotation.y = Math.PI;
      if (isMega) {
        await attachMegaprojectRig(
          b.kind as MegaprojectKind,
          visual,
          -cx,
          -min.y,
          -cz,
          this.scene,
          this.shadow,
          (sub) => this.loadPrototype(sub).catch(() => null),
        );
      } else if (hasLiveBuildingRig(b)) {
        await attachBuildingRig(
          b,
          visual,
          -cx,
          -min.y,
          -cz,
          this.scene,
          this.shadow,
          (sub) => this.loadPrototype(sub).catch(() => null),
        );
      }
      if (root.isDisposed() || this.scene.isDisposed) return true;
      for (const child of root.getChildren())
        if (child !== visual && !child.metadata?.keepDecor) child.dispose();
      return true;
    } catch (error) {
      console.error('Challenge model failed:', name, error);
      return false;
    }
  }
}
