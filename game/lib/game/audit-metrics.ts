import { SceneInstrumentation, type Scene } from './babylon.ts';
/** Opt-in local QA diagnostics; does not read or mutate game state. */
export function attachAuditMetrics(scene: Scene) {
  const engine = scene.getEngine();
  const instrument = new SceneInstrumentation(scene);
  instrument.captureFrameTime = true;
  const panel = document.createElement('details');
  panel.id = 'island-audit-metrics';
  panel.style.cssText = 'position:fixed;left:90px;top:82px;z-index:1000;background:#09121eee;color:#e2eee8;padding:8px;max-width:390px;max-height:50vh;overflow:auto;font:11px/1.4 monospace;';
  const summary = document.createElement('summary');
  summary.textContent = 'Audit: collecting frames';
  const pre = document.createElement('pre');
  pre.style.whiteSpace = 'pre-wrap';
  const reset = document.createElement('button');
  reset.textContent = 'Reset audit sample';
  panel.appendChild(summary); panel.appendChild(reset); panel.appendChild(pre); document.body.appendChild(panel);
  let samples: number[] = [], last = performance.now(), written = last;
  reset.onclick = () => { samples = []; last = performance.now(); };
  const observer = scene.onAfterRenderObservable.add(() => {
    const now = performance.now(), delta = now - last; last = now;
    if (document.hidden) { samples = []; written = now; return; }
    samples.push(delta); if (samples.length > 600) samples.shift();
    if (now - written < 2000) return; written = now;
    const sorted = [...samples].sort((a, b) => a - b);
    const percentile = (p: number) => Math.round((sorted[Math.min(sorted.length - 1, Math.floor(sorted.length * p))] ?? 0) * 100) / 100;
    const result = { samples: samples.length, fps: Math.round(10000 / (samples.reduce((sum, ms) => sum + ms, 0) / samples.length)) / 10,
      frameP50Ms: percentile(.5), frameP95Ms: percentile(.95), maxFrameMs: percentile(1),
      sceneFrameCpuMs: Math.round(instrument.frameTimeCounter.current * 100) / 100,
      drawCalls: instrument.drawCallsCounter.current, meshes: scene.meshes.length,
      activeMeshes: scene.getActiveMeshes().length, vertices: scene.getTotalVertices(),
      materials: scene.materials.length, textures: scene.textures.length,
      renderSize: [engine.getRenderWidth(), engine.getRenderHeight()],
      hardwareScaling: engine.getHardwareScalingLevel(), shadowsEnabled: scene.shadowsEnabled,
      postProcesses: scene.postProcesses.map(p => p.name),
      shadowMaps: scene.lights.map(l => l.getShadowGenerator?.()?.getShadowMap()?.getSize().width).filter(Boolean) };
    summary.textContent = `Audit: ${result.fps} FPS; p95 ${result.frameP95Ms} ms; ${result.drawCalls} draws`;
    pre.textContent = JSON.stringify(result, null, 2);
  });
  return () => { scene.onAfterRenderObservable.remove(observer); instrument.dispose(); panel.remove(); };
}
