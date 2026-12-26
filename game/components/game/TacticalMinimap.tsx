'use client';
import { useEffect, useRef } from 'react';
import { Compass, Minus, Plus, RotateCcw } from 'lucide-react';
import { L } from '@/lib/game/campaign';
import { CATALOG } from '@/lib/game/content';
import { buildingDistrict } from '@/lib/game/districts';
import type { Simulation } from '@/lib/game/simulation';
import { elevation, isLand, world, worldSize } from '@/lib/game/world';

const DISTRICT_DOT: Record<string, string> = {
  commerce: '#dcb66e',
  prestige: '#90c7d6',
  wonder: '#d68989',
  bastion: '#7ec29d',
  sanctum: '#b78ce8',
};

export function TacticalMinimap({
  sim,
  layer,
  onFocusCell,
  onZoomIn,
  onZoomOut,
  onRotate,
  onResetView,
}: {
  sim: Simulation;
  layer: 'surface' | 'underground';
  onFocusCell: (gx: number, gz: number) => void;
  onZoomIn: () => void;
  onZoomOut: () => void;
  onRotate: () => void;
  onResetView: () => void;
}) {
  'use no memo';
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const s = sim.state;
  const profile = sim.worldProfile;
  const revision = s.revision;
  const buildingCount = s.buildings.length;
  const activeRoom = s.challenge.dungeon.active;

  useEffect(() => {
    const cv = canvasRef.current;
    if (!cv) return;
    const ctx = cv.getContext('2d');
    if (!ctx) return;
    const w = cv.width;
    const h = cv.height;
    const size = worldSize(profile);

    // Background bathymetry or underground cavern void
    const bg = ctx.createRadialGradient(w * 0.5, h * 0.5, 10, w * 0.5, h * 0.5, w * 0.72);
    if (layer === 'underground') {
      bg.addColorStop(0, '#1b1729');
      bg.addColorStop(1, '#0d0b15');
    } else {
      bg.addColorStop(0, '#1e4e61');
      bg.addColorStop(0.65, '#123140');
      bg.addColorStop(1, '#0b1e29');
    }
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, w, h);

    // Subtle tactical grid
    ctx.strokeStyle = layer === 'underground' ? 'rgba(167, 139, 250, 0.08)' : 'rgba(173, 212, 224, 0.08)';
    ctx.lineWidth = 1;
    for (let x = 24; x < w; x += 24) {
      ctx.beginPath();
      ctx.moveTo(x + 0.5, 0);
      ctx.lineTo(x + 0.5, h);
      ctx.stroke();
    }
    for (let y = 24; y < h; y += 24) {
      ctx.beginPath();
      ctx.moveTo(0, y + 0.5);
      ctx.lineTo(w, y + 0.5);
      ctx.stroke();
    }

    const scale = Math.min((w - 14) / size, (h - 14) / size);
    const ox = (w - size * scale) * 0.5;
    const oy = (h - size * scale) * 0.5;

    if (layer === 'surface') {
      const step = size > 48 ? 2 : 1;
      for (let gx = 0; gx < size; gx += step) {
        for (let gz = 0; gz < size; gz += step) {
          const wx = world(gx, profile);
          const wz = world(gz, profile);
          if (!isLand(wx, wz, 0, profile)) continue;
          const elev = elevation(wx, wz, profile);
          const nearShore = !isLand(wx, wz, 3.2, profile);
          if (nearShore) {
            ctx.fillStyle = '#c4b48a';
          } else if (elev > 2.2) {
            ctx.fillStyle = '#4c6b53';
          } else if (elev > 1.2) {
            ctx.fillStyle = '#3c5e47';
          } else {
            ctx.fillStyle = '#2f503c';
          }
          ctx.fillRect(
            ox + gx * scale,
            oy + gz * scale,
            Math.ceil(step * scale) + 0.4,
            Math.ceil(step * scale) + 0.4,
          );
        }
      }

      // Faint radial sector dividers over island center
      ctx.save();
      ctx.strokeStyle = 'rgba(215, 198, 152, 0.22)';
      ctx.setLineDash([3, 3]);
      ctx.lineWidth = 1;
      const cx = w * 0.5;
      const cy = h * 0.5;
      for (let i = 0; i < 5; i++) {
        const a = (i * Math.PI * 2) / 5 - Math.PI / 2;
        ctx.beginPath();
        ctx.moveTo(cx, cy);
        ctx.lineTo(cx + Math.cos(a) * (h * 0.42), cy + Math.sin(a) * (h * 0.42));
        ctx.stroke();
      }
      ctx.restore();
    } else {
      // Main cavern + purchased rooms
      const half = size / 2;
      ctx.fillStyle = '#252136';
      ctx.strokeStyle = '#6f5c94';
      ctx.lineWidth = 1;
      const mainX = ox + (half - 8) * scale;
      const mainY = oy + (half - 8) * scale;
      ctx.fillRect(mainX, mainY, 16 * scale, 16 * scale);
      ctx.strokeRect(mainX, mainY, 16 * scale, 16 * scale);
      for (const r of s.challenge.dungeon.rooms) {
        ctx.fillStyle = r.id === activeRoom ? '#362d52' : '#262138';
        ctx.strokeStyle = r.id === activeRoom ? '#c9b07d' : '#655785';
        ctx.fillRect(ox + r.x * scale, oy + r.z * scale, r.size * scale, r.size * scale);
        ctx.strokeRect(ox + r.x * scale, oy + r.z * scale, r.size * scale, r.size * scale);
      }
    }

    // Flooded cells overlay
    if (layer === 'surface' && s.challenge.flooded.length > 0) {
      ctx.fillStyle = 'rgba(78, 179, 214, 0.55)';
      for (const f of s.challenge.flooded) {
        ctx.fillRect(ox + f.x * scale, oy + f.z * scale, Math.max(2, scale), Math.max(2, scale));
      }
    }

    // Building footprints
    for (const b of s.buildings) {
      if (b.layer !== layer || b.kind === 'path' || b.kind === 'corridor') continue;
      const bSize = Math.max(1, CATALOG[b.kind]?.size ?? 1);
      const dist = buildingDistrict(b.kind);
      ctx.fillStyle = DISTRICT_DOT[dist] ?? '#e6d7b0';
      const px = ox + b.x * scale;
      const py = oy + b.z * scale;
      const ps = Math.max(3, bSize * scale);
      ctx.fillRect(px, py, ps, ps);
      ctx.strokeStyle = '#0c151c';
      ctx.lineWidth = 0.7;
      ctx.strokeRect(px, py, ps, ps);
    }
  }, [profile, layer, revision, buildingCount, activeRoom, s.buildings, s.challenge.dungeon.rooms, s.challenge.flooded]);

  const handleClick = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const cv = canvasRef.current;
    if (!cv) return;
    const rect = cv.getBoundingClientRect();
    const cx = ((e.clientX - rect.left) / rect.width) * cv.width;
    const cy = ((e.clientY - rect.top) / rect.height) * cv.height;
    const size = worldSize(profile);
    const scale = Math.min((cv.width - 14) / size, (cv.height - 14) / size);
    const ox = (cv.width - size * scale) * 0.5;
    const oy = (cv.height - size * scale) * 0.5;
    const gx = Math.max(0, Math.min(size - 1, Math.round((cx - ox) / scale)));
    const gz = Math.max(0, Math.min(size - 1, Math.round((cy - oy) / scale)));
    onFocusCell(gx, gz);
  };

  return (
    <section className="cmd-minimap" aria-label={L('Тактическая карта', 'Tactical minimap')}>
      <div className="cmd-minimap-canvas-wrap">
        <canvas
          ref={canvasRef}
          width={186}
          height={146}
          className="cmd-minimap-canvas"
          onClick={handleClick}
          title={L('Нажмите, чтобы переместить камеру', 'Click to pan camera')}
        />
        <span className="cmd-minimap-badge">
          {layer === 'surface' ? L('ПОВЕРХНОСТЬ', 'SURFACE') : L('ПОДЗЕМЕЛЬЕ', 'UNDERGROUND')}
        </span>
      </div>
      <div className="cmd-minimap-tools">
        <button type="button" title="Приблизить" aria-label="Приблизить" onClick={onZoomIn}>
          <Plus size={14} />
        </button>
        <button type="button" title="Отдалить" aria-label="Отдалить" onClick={onZoomOut}>
          <Minus size={14} />
        </button>
        <button type="button" title="Повернуть остров" aria-label="Повернуть остров" onClick={onRotate}>
          <RotateCcw size={13} />
        </button>
        <button type="button" title="Общий вид" aria-label="Общий вид" onClick={onResetView}>
          <Compass size={14} />
        </button>
      </div>
    </section>
  );
}
