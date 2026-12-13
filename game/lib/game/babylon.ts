/** Explicit game rendering dependencies; do not replace with the Babylon root barrel. */
export { ArcRotateCamera } from '@babylonjs/core/Cameras/arcRotateCamera.js';
export { Camera } from '@babylonjs/core/Cameras/camera.js';
export { Color3, Color4 } from '@babylonjs/core/Maths/math.color.js';
export { Vector3, Vector4 } from '@babylonjs/core/Maths/math.vector.js';
export { Engine } from '@babylonjs/core/Engines/engine.js';
export { Constants } from '@babylonjs/core/Engines/constants.js';
export { Scene } from '@babylonjs/core/scene.js';
export { DirectionalLight } from '@babylonjs/core/Lights/directionalLight.js';
export { HemisphericLight } from '@babylonjs/core/Lights/hemisphericLight.js';
export { PointLight } from '@babylonjs/core/Lights/pointLight.js';
export { ShadowGenerator } from '@babylonjs/core/Lights/Shadows/shadowGenerator.js';
export { GlowLayer } from '@babylonjs/core/Layers/glowLayer.js';
export { FxaaPostProcess } from '@babylonjs/core/PostProcesses/fxaaPostProcess.js';
export { Mesh } from '@babylonjs/core/Meshes/mesh.js';
export { MeshBuilder } from '@babylonjs/core/Meshes/meshBuilder.js';
export { TransformNode } from '@babylonjs/core/Meshes/transformNode.js';
export { VertexData } from '@babylonjs/core/Meshes/mesh.vertexData.js';
export { VertexBuffer } from '@babylonjs/core/Buffers/buffer.js';
export { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial.js';
export { ShaderMaterial } from '@babylonjs/core/Materials/shaderMaterial.js';
export { FresnelParameters } from '@babylonjs/core/Materials/fresnelParameters.js';
export { Texture } from '@babylonjs/core/Materials/Textures/texture.js';
export { RawTexture } from '@babylonjs/core/Materials/Textures/rawTexture.js';
export { LoadAssetContainerAsync } from '@babylonjs/core/Loading/sceneLoader.js';
export { LoadAssetContainer } from '@babylonjs/core/Loading/Plugins/babylonFileLoader.js';
export { SceneInstrumentation } from '@babylonjs/core/Instrumentation/sceneInstrumentation.js';
export type { InstancedMesh } from '@babylonjs/core/Meshes/instancedMesh.js';
export type { AssetContainer } from '@babylonjs/core/assetContainer.js';
export type { AbstractMesh } from '@babylonjs/core/Meshes/abstractMesh.js';
export type { Material } from '@babylonjs/core/Materials/material.js';
// Type-only exports do not run Babylon's mesh-instance registration.
import '@babylonjs/core/Meshes/instancedMesh.js';
import '@babylonjs/core/Culling/ray.js';
import '@babylonjs/core/Layers/effectLayerSceneComponent.js';
import '@babylonjs/core/Loading/Plugins/babylonFileLoader.js';
// Serialized StandardMaterial.imageProcessingConfiguration uses ColorCurves.Parse.
// Without this registration the synchronous .babylon parser fails before creating meshes.
import '@babylonjs/core/Materials/colorCurves.js';
