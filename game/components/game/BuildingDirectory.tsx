'use client';
import { useState } from 'react';
import { MapPin, RefreshCw, Search } from 'lucide-react';
import type { Simulation } from '@/lib/game/simulation';
import { CATALOG } from '@/lib/game/content';
import { L } from '@/lib/game/campaign';
import { t } from '@/lib/game/i18n';
import { daylightAt } from '@/lib/game/daylight';
import { BuildingArt } from './BuildingArt';

type DirFilter = 'all' | 'problems' | 'surface' | 'underground';

function report(sim: Simulation) {
  return {
    clock: daylightAt(sim.state.tick).clock,
    rows: sim.state.buildings
      .filter((b) => !['path', 'corridor'].includes(b.kind))
      .map((b) => {
        const load = sim.occupancy(b);
        const status = sim.status(b);
        return {
          id: b.id,
          kind: b.kind,
          god: b.god,
          level: b.level,
          layer: b.layer,
          x: b.x,
          z: b.z,
          status,
          damage: Math.round(b.damage ?? 0),
          service: !!CATALOG[b.kind].need,
          ...load,
          problem: status !== 'Работает' || (b.damage ?? 0) > 0 || load.queue > 0,
        };
      }),
  };
}

export function BuildingDirectory({
  sim,
  onSelect,
}: {
  sim: Simulation;
  onSelect: (id: number) => void;
}) {
  const [snapshot, setSnapshot] = useState(() => report(sim));
  const problemCount = snapshot.rows.filter((r) => r.problem).length;
  const surfaceCount = snapshot.rows.filter((r) => r.layer === 'surface').length;
  const underCount = snapshot.rows.filter((r) => r.layer === 'underground').length;
  // Default to 'all' if zero problems exist so the directory is always rich and informative on open!
  const [filter, setFilter] = useState<DirFilter>(() =>
    problemCount > 0 ? 'problems' : 'all',
  );
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(0);

  const rows = snapshot.rows.filter((b) => {
    if (filter === 'problems' && !b.problem) return false;
    if (filter === 'surface' && b.layer !== 'surface') return false;
    if (filter === 'underground' && b.layer !== 'underground') return false;
    return `${t(CATALOG[b.kind].name)} ${b.id}`
      .toLocaleLowerCase()
      .includes(search.toLocaleLowerCase());
  });
  const max = Math.max(0, Math.ceil(rows.length / 18) - 1);
  const current = Math.min(page, max);

  const pills: { id: DirFilter; label: string; count: number; warn?: boolean }[] = [
    { id: 'all', label: L('Все', 'All'), count: snapshot.rows.length },
    { id: 'problems', label: L('Внимание', 'Attention'), count: problemCount, warn: problemCount > 0 },
    { id: 'surface', label: L('Поверхность', 'Surface'), count: surfaceCount },
    { id: 'underground', label: L('Подземелье', 'Underground'), count: underCount },
  ];

  return (
    <div className="building-directory building-directory-v2">
      {/* Concept 2 Bottom-Right: Pill Filter Bar + Search + Refresh */}
      <div className="dir-toolbar-v2">
        <div className="dir-pills" role="tablist" aria-label={L('Фильтр построек', 'Facility filter')}>
          {pills.map((p) => (
            <button
              key={p.id}
              type="button"
              role="tab"
              aria-selected={filter === p.id}
              className={`dir-pill ${filter === p.id ? 'active' : ''} ${p.warn ? 'warn' : ''}`}
              onClick={() => {
                setFilter(p.id);
                setPage(0);
              }}
            >
              <span>{p.label}</span>
              <b>{p.count}</b>
            </button>
          ))}
        </div>

        <div className="dir-search-wrap">
          <Search size={13} className="dir-search-ico" aria-hidden="true" />
          <input
            aria-label={L('Поиск по названию или номеру', 'Search by name or number')}
            value={search}
            placeholder={L('Поиск объекта…', 'Search facility…')}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(0);
            }}
          />
          <button
            type="button"
            className="dir-refresh-btn"
            aria-label={L('Обновить', 'Refresh')}
            title={L('Обновить сводку', 'Refresh report')}
            onClick={() => setSnapshot(report(sim))}
          >
            <RefreshCw size={13} />
          </button>
        </div>
      </div>

      <p className="dir-summary-line">
        {L('Сводка на', 'Report at')} {snapshot.clock} · {L('Найдено', 'Found')}: <b>{rows.length}</b>
      </p>

      {/* Rich Horizontal Facility Rows with 3D Thumbnails + Status Pills + Locate Pin */}
      <div className="dir-list-v2">
        {rows.slice(current * 18, current * 18 + 18).map((b) => (
          <button
            key={b.id}
            type="button"
            className={`dir-card-v2 ${b.problem ? 'is-problem' : ''}`}
            onClick={() => onSelect(b.id)}
          >
            <span className="dir-thumb-v2" aria-hidden="true">
              <BuildingArt kind={b.kind} god={b.god} level={b.level} />
            </span>

            <span className="dir-info-v2">
              <strong>
                {t(CATALOG[b.kind].name)} <em>№{b.id}</em>
              </strong>
              <small>
                {L('Ур.', 'Lv.')} {b.level}
                {b.service
                  ? ` · ${L('Загрузка', 'Load')} ${b.inside}/${b.capacity}${b.queue > 0 ? ` · ${L('Очередь', 'Queue')}: ${b.queue}` : ''}`
                  : ` · ${b.layer === 'surface' ? L('Поверхность', 'Surface') : L('Подземелье', 'Underground')}`}
              </small>
            </span>

            <span className={`dir-status-pill ${b.problem ? 'warn' : 'ok'}`}>
              <i className="dir-dot" />
              {t(b.status)}
              {b.damage > 0 ? ` · ${b.damage}%` : ''}
            </span>

            <span className="dir-locate-pill">
              <MapPin size={12} />
              {L('На карту', 'Locate')}
            </span>
          </button>
        ))}

        {!rows.length && (
          <div className="dir-empty-v2">
            {filter === 'problems'
              ? L('Все объекты работают без перебоев.', 'All facilities are operating smoothly.')
              : L('По выбранному фильтру объектов нет.', 'No buildings match this filter.')}
          </div>
        )}
      </div>

      {max > 0 && (
        <div className="directory-pages">
          <button type="button" disabled={current === 0} onClick={() => setPage(current - 1)}>
            {L('Назад', 'Previous')}
          </button>
          <span>
            {current + 1} / {max + 1}
          </span>
          <button type="button" disabled={current === max} onClick={() => setPage(current + 1)}>
            {L('Далее', 'Next')}
          </button>
        </div>
      )}
    </div>
  );
}
