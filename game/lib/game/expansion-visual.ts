import { Mesh, MeshBuilder, type Scene, type Material } from './babylon.ts';
import { world, isLand, originalWorld, type WorldProfile } from './world.ts';
import { roomPortal, type DungeonRoom } from './expansion.ts';

export function createRoomFloor(scene: Scene,room: DungeonRoom,profile: WorldProfile,material: Material): Mesh {
  const mesh=MeshBuilder.CreateGround('chamber-floor-'+room.id,{width:room.size*2,height:room.size*2,subdivisions:room.size},scene);
  mesh.position.set(world(room.x,profile)+room.size-1,.35,world(room.z,profile)+room.size-1);
  mesh.material=material;mesh.metadata={terrain:true,room:room.id};mesh.receiveShadows=true;return mesh;
}
export function isOriginalBuilding(x:number,z:number,profile:WorldProfile) {
  const base=originalWorld(profile);
  return isLand(world(x,profile),world(z,profile),0,base);
}
export { roomPortal };
