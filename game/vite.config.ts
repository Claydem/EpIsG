import tailwindcss from '@tailwindcss/postcss';
import vinext from 'vinext';
import { defineConfig } from 'vite';
import hostingConfig from './.openai/hosting.json' with { type: 'json' };

const SITE_CREATOR_PLACEHOLDER_DATABASE_ID =
  '00000000-0000-4000-8000-000000000000';

const { d1, r2 } = hostingConfig;

// Polling avoids Windows EBUSY watcher failures and Seatbelt FSEvents limits.
const usePolling =
  process.platform === 'win32' || process.env.CODEX_SANDBOX === 'seatbelt';

const localBindingConfig = {
  main: 'vinext/server/fetch-handler',
  compatibility_flags: ['nodejs_compat'],
  d1_databases: d1
    ? [
        {
          binding: d1,
          database_name: 'site-creator-d1',
          database_id: SITE_CREATOR_PLACEHOLDER_DATABASE_ID,
        },
      ]
    : [],
  r2_buckets: r2
    ? [
        {
          binding: r2,
          bucket_name: 'site-creator-r2',
        },
      ]
    : [],
};

export default defineConfig(async ({ command, mode }) => {
  // This game has no server data bindings. Local play does not need a Workers emulator.
  // Production deployment and explicit cloud development retain the hosting plugins.
  const cloud = command === 'build' || mode === 'cloud' || process.env.npm_lifecycle_event === 'dev:cloud' || process.env.ISLAND_CLOUD_DEV === '1';
  // Keep Wrangler and Miniflare state project-local. These are non-secret tool
  // settings; application environment belongs in ignored `.env*` files.
  process.env.WRANGLER_WRITE_LOGS ??= 'false';
  process.env.WRANGLER_LOG_PATH ??= '.wrangler/logs';
  process.env.MINIFLARE_REGISTRY_PATH ??= '.wrangler/registry';

  // Wrangler snapshots its log path while the Cloudflare plugin is imported.
  const hosting = cloud ? await Promise.all([import('@openai/sites-vite-plugin'), import('@cloudflare/vite-plugin')]) : null;

  return {
    resolve: { dedupe: ['react', 'react-dom'] },
    optimizeDeps: { include: [
      '@babylonjs/core/Cameras/arcRotateCamera.js',
      '@babylonjs/core/Cameras/camera.js',
      '@babylonjs/core/Maths/math.color.js',
      '@babylonjs/core/Maths/math.vector.js',
      '@babylonjs/core/Maths/math.plane.js',
      '@babylonjs/core/Engines/engine.js',
      '@babylonjs/core/Engines/constants.js',
      '@babylonjs/core/scene.js',
      '@babylonjs/core/Lights/directionalLight.js',
      '@babylonjs/core/Lights/hemisphericLight.js',
      '@babylonjs/core/Lights/pointLight.js',
      '@babylonjs/core/Lights/Shadows/shadowGenerator.js',
      '@babylonjs/core/Lights/Shadows/cascadedShadowGenerator.js',
      '@babylonjs/core/Layers/glowLayer.js',
      '@babylonjs/core/PostProcesses/fxaaPostProcess.js',
      '@babylonjs/core/PostProcesses/RenderPipeline/Pipelines/ssao2RenderingPipeline.js',
      '@babylonjs/core/PostProcesses/RenderPipeline/Pipelines/defaultRenderingPipeline.js',
      '@babylonjs/core/Rendering/prePassRendererSceneComponent.js',
      '@babylonjs/core/Rendering/geometryBufferRendererSceneComponent.js',
      '@babylonjs/core/Rendering/depthRendererSceneComponent.js',
      '@babylonjs/core/Meshes/mesh.js',
      '@babylonjs/core/Meshes/meshBuilder.js',
      '@babylonjs/core/Meshes/transformNode.js',
      '@babylonjs/core/Meshes/mesh.vertexData.js',
      '@babylonjs/core/Buffers/buffer.js',
      '@babylonjs/core/Materials/standardMaterial.js',
      '@babylonjs/core/Materials/PBR/pbrMaterial.js',
      '@babylonjs/core/Materials/shaderMaterial.js',
      '@babylonjs/core/Materials/materialPluginBase.js',
      '@babylonjs/core/Materials/imageProcessingConfiguration.js',
      '@babylonjs/core/Materials/colorCurves.js',
      '@babylonjs/core/Materials/fresnelParameters.js',
      '@babylonjs/core/Materials/Textures/texture.js',
      '@babylonjs/core/Materials/Textures/rawTexture.js',
      '@babylonjs/core/Materials/Textures/rawCubeTexture.js',
      '@babylonjs/core/Materials/Textures/cubeTexture.js',
      '@babylonjs/core/Materials/Textures/hdrCubeTexture.js',
      '@babylonjs/core/Materials/Textures/mirrorTexture.js',
      '@babylonjs/core/Loading/sceneLoader.js',
      '@babylonjs/core/Instrumentation/sceneInstrumentation.js',
      '@babylonjs/core/Meshes/instancedMesh.js',
      '@babylonjs/core/assetContainer.js',
      '@babylonjs/core/Meshes/abstractMesh.js',
      '@babylonjs/core/Materials/material.js',
      '@babylonjs/core/Culling/ray.js',
      '@babylonjs/core/Layers/effectLayerSceneComponent.js',
      '@babylonjs/core/Loading/Plugins/babylonFileLoader.js',
      'lucide-react/dist/esm/icons/arrow-down.mjs',
      'lucide-react/dist/esm/icons/arrow-left.mjs',
      'lucide-react/dist/esm/icons/arrow-right.mjs',
      'lucide-react/dist/esm/icons/briefcase.mjs',
      'lucide-react/dist/esm/icons/check.mjs',
      'lucide-react/dist/esm/icons/chevron-down.mjs',
      'lucide-react/dist/esm/icons/chevron-left.mjs',
      'lucide-react/dist/esm/icons/chevron-right.mjs',
      'lucide-react/dist/esm/icons/chevron-up.mjs',
      'lucide-react/dist/esm/icons/circle-check.mjs',
      'lucide-react/dist/esm/icons/circle-question-mark.mjs',
      'lucide-react/dist/esm/icons/compass.mjs',
      'lucide-react/dist/esm/icons/download.mjs',
      'lucide-react/dist/esm/icons/earth.mjs',
      'lucide-react/dist/esm/icons/ellipsis.mjs',
      'lucide-react/dist/esm/icons/eye.mjs',
      'lucide-react/dist/esm/icons/file-text.mjs',
      'lucide-react/dist/esm/icons/hand.mjs',
      'lucide-react/dist/esm/icons/info.mjs',
      'lucide-react/dist/esm/icons/landmark.mjs',
      'lucide-react/dist/esm/icons/layers.mjs',
      'lucide-react/dist/esm/icons/leaf.mjs',
      'lucide-react/dist/esm/icons/loader-circle.mjs',
      'lucide-react/dist/esm/icons/lock-keyhole.mjs',
      'lucide-react/dist/esm/icons/map.mjs',
      'lucide-react/dist/esm/icons/megaphone.mjs',
      'lucide-react/dist/esm/icons/minus.mjs',
      'lucide-react/dist/esm/icons/octagon-x.mjs',
      'lucide-react/dist/esm/icons/panel-left.mjs',
      'lucide-react/dist/esm/icons/pause.mjs',
      'lucide-react/dist/esm/icons/play.mjs',
      'lucide-react/dist/esm/icons/plus.mjs',
      'lucide-react/dist/esm/icons/rotate-ccw.mjs',
      'lucide-react/dist/esm/icons/save.mjs',
      'lucide-react/dist/esm/icons/search.mjs',
      'lucide-react/dist/esm/icons/shield-check.mjs',
      'lucide-react/dist/esm/icons/sparkles.mjs',
      'lucide-react/dist/esm/icons/star.mjs',
      'lucide-react/dist/esm/icons/sun.mjs',
      'lucide-react/dist/esm/icons/trash-2.mjs',
      'lucide-react/dist/esm/icons/trees.mjs',
      'lucide-react/dist/esm/icons/triangle-alert.mjs',
      'lucide-react/dist/esm/icons/upload.mjs',
      'lucide-react/dist/esm/icons/users.mjs',
      'lucide-react/dist/esm/icons/wallet.mjs',
      'lucide-react/dist/esm/icons/x.mjs',
      'lucide-react/dist/esm/icons/zap.mjs',
    ] },
    css: { postcss: { plugins: [tailwindcss()] } },
    server: usePolling
      ? {
          watch: {
            useFsEvents: false,
            usePolling: true,
            interval: 500,
            ignored: ['**/docs/**', '**/outputs/**'],
          },
        }
      : undefined,
    plugins: [
      vinext(),
      ...(hosting ? [hosting[0].sites(), hosting[1].cloudflare({
        viteEnvironment: { name: 'rsc', childEnvironments: ['ssr'] },
        config: localBindingConfig,
      })] : []),
    ],
  };
});
