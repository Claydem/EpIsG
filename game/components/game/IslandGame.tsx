'use client';
import {actionSound} from '@/lib/game/action-sound';
import { SoundSettings } from './SoundSettings';
import { useSoundscape } from './useSoundscape';
import { PracticeSelector } from './PracticeSelector';
import { RitualPuzzle } from './RitualPuzzle';
/* eslint-disable react/react-compiler -- This game HUD samples the external mutable Simulation at 5 Hz. Do not memoize it until converted to immutable snapshots/useSyncExternalStore. */

import { useEffect, useRef, useState, type ChangeEvent } from 'react';
import {
  ArrowDown,
  ArrowRight,
  Briefcase,
  Check,
  ChevronRight,
  Compass,
  Download,
  Eye,
  Hand,
  Landmark,
  Layers,
  Leaf,
  Map,
  Megaphone,
  Minus,
  Pause,
  Play,
  Plus,
  RotateCcw,
  Save,
  ShieldCheck,
  Sparkles,
  Star,
  Sun,
  Moon,
  Settings,
  Trash2,
  Trees,
  Upload,
  Users,
  Wallet,
  X,
  Zap,
  CircleHelp,
  LockKeyhole,
} from '@/lib/icons';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Progress } from '@/components/ui/progress';
import {
  CATALOG,
  CATEGORY_NAMES,
  type BuildingKind,
  type Category,
  type Layer,
} from '@/lib/game/content';
import {
  Simulation,
  MISSIONS,
  DAY_SECONDS,
  parseSave,
  type GameState,
  type MiniGame,
} from '@/lib/game/simulation';
import {
  loadGame,
  saveGame,
  listSaveSlots,
  snapshotGame,
  readSaveSlot,
  deleteSaveSlot,
  acquireSaveSession,
  releaseSaveSession,
  ownsSaveSession,
  SaveSessionError,
  type SaveSlot,
} from '@/lib/game/storage';
import {
  createCampaignState,
  prepareCampaignResume,
  campaignMissions,
  campaignObjectives,
  nextNightPractice,
  readNightPractice,
  campaignBriefings,
  isCampaign,
  rebirth,
  L,
  LAST_MISSION,
} from '@/lib/game/campaign';
import { archivePeak } from '@/lib/game/storage';
import { DistrictProjects } from './DistrictProjects';
import { DistrictsPanel } from './DistrictsPanel';
import { ChallengeDesk } from './ChallengeDesk';
import { BuildingChallenge } from './BuildingChallenge';
import { BuildingDirectory } from './BuildingDirectory';
import { OrderCommunity } from './OrderCommunity';
import { TerritoryPanel } from './TerritoryPanel';
import { MainMenu } from './MainMenu';
import { GraphicsSettings } from './GraphicsSettings';
import { DEFAULT_GRAPHICS, loadGraphics, saveGraphics, normalizeGraphics, type GraphicsSettings as Graphics } from '@/lib/game/graphics';
import { CollapseSequence } from './CollapseSequence';
import { resortOffer, admissionValue } from '@/lib/game/guest-experience';
import { RecoveryPanel } from './RecoveryPanel';
import { localize } from './localize';
import {
  t,
  setLanguage,
  storedLanguage,
  getLocale,
  type Language,
} from '@/lib/game/i18n';
import { DIFFICULTIES, type Difficulty } from '@/lib/game/difficulty';
import { STATUE_CAPACITY, VIP_PROFILES } from '@/lib/game/order';
import { buildingLimit } from '@/lib/game/limits';
import { MENTOR_NAME } from '@/lib/game/mentor';
import {
  BUILDING_STAGE,
  FEATURE_STAGE,
  briefingPending,
  buildingUnlocked,
  featureUnlocked,
  lockedReason,
  nextGuide,
  suggestedCell,
  type Feature,
} from '@/lib/game/progression';
import { MentorDialogue, MentorPortrait } from './MentorDialogue';
import { registerIslandTools } from '@/lib/game/webmcp';
import type { IslandRenderer } from '@/lib/game/renderer';
import type { WorldProfile } from '@/lib/game/world';
import { nextPaint } from '@/lib/game/loading';
import { BuildingArt } from './BuildingArt';
import { RitualSeal } from './RitualSeal';
import { daylightAt, isParkDaytime, isRitualNight } from '@/lib/game/daylight';
import { reclamationPrice, reclamationPlan, RECLAMATION_SIZES, roomContains } from '@/lib/game/expansion';
import { FLIGHT_LANDING, BOAT_LANDING } from '@/lib/game/transport';
import {
  DISTRICT_IDS,
  DISTRICTS,
  MAX_DISTRICT_LEVEL,
  buildingDistrict,
  districtLevel,
  type DistrictId,
} from '@/lib/game/districts';

const money = (n: number) =>
  '$ ' + Math.round(n).toLocaleString(getLocale());
type WindowName =
  | 'budget'
  | 'club'
  | 'vip'
  | 'territory'
  | 'save'
  | 'graphics'
  | 'sound'
  | 'buildings'
  | 'districts'
  | 'community'
  | 'news'
  | 'help'
  | null;

export default function IslandGame() {
  // The deterministic simulation is external mutable state, sampled at 5 Hz.
  'use no memo';
  const [initialSimulation] = useState(() => new Simulation());
  const initializeRenderer = useRef<((profile: WorldProfile) => Promise<IslandRenderer>) | null>(null);
  const [menuReady, setMenuReady] = useState(false);
  const [loadingPhase, setLoadingPhase] = useState('');
  const canvas = useRef<HTMLCanvasElement>(null),
    renderer = useRef<IslandRenderer | null>(null),
    sim = useRef(initialSimulation);
  const menuRef = useRef(true);
  const [deskOpen, setDeskOpen] = useState(false);
  const [deskSection, setDeskSection] = useState('daily');
  const [menuOpen, setMenuOpen] = useState(true);
  const [language, setUILanguage] = useState<Language>('ru');
  const [graphics, setGraphics] = useState<Graphics>({...DEFAULT_GRAPHICS});
  const [graphicsStorageError, setGraphicsStorageError] = useState(false);
  const graphicsRef = useRef<Graphics>({...DEFAULT_GRAPHICS});
  const changeGraphics = (value: Graphics) => {
    const next = normalizeGraphics(value);
    setGraphics(next);
    graphicsRef.current = next;
    renderer.current?.setGraphics(next);
    setGraphicsStorageError(!saveGraphics(next));
  };
  const [slots, setSlots] = useState<SaveSlot[]>([]);
  const [historyLoading, setHistoryLoading] = useState(true);
  const [historyError, setHistoryError] = useState('');
  const [storageBusy, setStorageBusy] = useState(false);
  const changingIsland = useRef(false);
  const pendingSave = useRef<Promise<void> | null>(null);
  const [currentSave, setCurrentSave] = useState<GameState | null>(null);
  const statueGod=useRef<'cthulhu'|'moloch'|'dagon'>('cthulhu');
  const [selectedVIP, setSelectedVIP] = useState<'singer' | 'chef' | null>(
    null,
  );
  const [orderName, setOrderName] = useState('');
  const [focusedFollower,setFocusedFollower] = useState<number|null>(null);
  const [focusedDistrict, setFocusedDistrict] = useState<DistrictId>('commerce');
  const [shopMode, setShopMode] = useState<'category' | 'district'>('category');
  const [shopDistrict, setShopDistrict] = useState<DistrictId>('commerce');
  const speed = useRef(0),
    reviewing = useRef(false),
    previousSpeed = useRef(1),
    rotation = useRef(0),
    importInput = useRef<HTMLInputElement>(null);
  const [ready, setReady] = useState(false),
    [error, setError] = useState(''),
    [, redraw] = useState(0);
  const [shop, setShop] = useState(false),
    [category, setCategory] = useState<Category>('paths'),
    [tool, setTool] = useState<BuildingKind | null>(null),
    [layer, setLayer] = useState<Layer>('surface');
  const [reclaiming,setReclaiming]=useState(false);
  const [reclaimSize,setReclaimSize]=useState(2),[reclaimHover,setReclaimHover]=useState<[number,number]|null>(null);
  const [selected, setSelected] = useState<number | null>(null),
    [windowName, setWindow] = useState<WindowName>(null),
    [toast, setToast] = useState<{ text: string; bad?: boolean } | null>(
      null,
    ),
    [saved, setSaved] = useState(''),
    [saving, setSaving] = useState(false),
    [backupFailed, setBackupFailed] = useState(false),
    [targetIndex, setTargetIndex] = useState(0),
    [miniMode, setMiniMode] = useState<MiniGame['mode']>('ceremony'),
    [reviewPage, setReviewPage] = useState<number | null>(null);
  const cinematic = useRef<string | null>(null);
  const [collapseArchive, setCollapseArchive] = useState<string | null>(null);
  const refresh = () => redraw((v) => v + 1);
  const notify = (text: string, bad = false) => setToast({ text, bad });
  const act = (fn: () => unknown) => {
    const result = fn();
    if (typeof result === 'string') notify(result, true);
    else if (result === false)
      notify(
        'Сейчас это действие недоступно. Проверьте условия и бюджет.',
        true,
      );
    if (renderer.current && renderer.current.profile !== sim.current.worldProfile) {
      renderer.current.setWorld(sim.current.worldProfile);
      renderer.current.setLayer(layer,sim.current.state.buildings);
    }
    renderer.current?.setDistrictLevels(
      sim.current.state.challenge.districtLevels,
      sim.current.state.buildings,
    );
    renderer.current?.sync(sim.current.state.buildings);
    refresh();
  };
  useEffect(() => {
    if (!toast) return;
    const t = setTimeout(() => setToast(null), 6500);
    return () => clearTimeout(t);
  }, [toast]);
  const save = async (quiet = false) => {
    if (menuRef.current || changingIsland.current) return;
    if (pendingSave.current) return pendingSave.current;
    const task = (async () => {
    setSaving(true);
    try {
      const state = structuredClone(sim.current.state);
      await saveGame(state);
      let historySaved = true;
      try {
        await snapshotGame(
          state,
          quiet ? 'Автосохранение' : 'Ручное сохранение',
          quiet,
        );
      } catch {
        historySaved = false;
      }
      setBackupFailed(!historySaved);
      if (!historySaved && !quiet)
        notify(
          L(
            'Текущий остров сохранён, но для дополнительной копии нет места. Экспортируйте сохранение.',
            'The current island was saved, but there is no space for another snapshot. Export a save file.',
          ),
          true,
        );
      setSaved(
        new Date().toLocaleTimeString(getLocale(), {
          hour: '2-digit',
          minute: '2-digit',
        }),
      );
      if (!quiet && historySaved)
        notify('Остров сохранён на этом устройстве.');
    } catch (error) {
      notify(
        error instanceof SaveSessionError ? t(error.message) : 'Не удалось сохранить остров. Экспортируйте файл сохранения.',
        true,
      );
    } finally {
      setSaving(false);
    }
    })();
    pendingSave.current = task;
    try { await task; } finally { pendingSave.current = null; }
  };
  const persistOnExit = () => {
    if (menuRef.current || changingIsland.current || !sim.current.state.started) return;
    // saveGame writes the local copy synchronously, even while an older snapshot is pending.
    void saveGame(sim.current.state).catch(() => {});
  };
  useEffect(() => {
    let live = true,
      timer: ReturnType<typeof setInterval> | undefined,
      auto: ReturnType<typeof setInterval> | undefined,
      disposeAudit: (() => void) | undefined,
      disposeTools: (() => void) | undefined,
      ownedRenderer: IslandRenderer | null = null;
    const releaseRenderer = () => {
      disposeTools?.(); disposeTools = undefined;
      disposeAudit?.(); disposeAudit = undefined;
      if (timer) clearInterval(timer);
      if (auto) clearInterval(auto);
      document.removeEventListener('visibilitychange', hidden);
      window.removeEventListener('pagehide', persistOnExit);
      window.removeEventListener('beforeunload', persistOnExit);
      window.removeEventListener('keydown', keys);
      ownedRenderer?.dispose();
      if (renderer.current === ownedRenderer) renderer.current = null;
      ownedRenderer = null;
    };
    const preferences = loadGraphics();
    setGraphics(preferences);
    graphicsRef.current = preferences;
    const lang = storedLanguage();
    setLanguage(lang);
    setUILanguage(lang);
    void listSaveSlots().then(value => {if(live){setSlots(value);setHistoryError('');}}).catch(() => {
      if(live)setHistoryError(L('История сохранений недоступна. Текущий остров можно загрузить отдельно.', 'Save history is unavailable. You can still load the current island.'));
    }).finally(() => {if(live)setHistoryLoading(false);});
    const hidden = () => {
      if (document.hidden) {
        persistOnExit();
        previousSpeed.current = speed.current || 1;
        speed.current = 0;
        void save(true);
        refresh();
      }
    };
    const keys = (e: KeyboardEvent) => {
      if (cinematic.current) return;
      if (
        menuRef.current ||
        briefingPending(sim.current.state) ||
        reviewing.current
      )
        return;
      if (
        (e.target as HTMLElement)?.closest(
          'input,textarea,select,[contenteditable="true"],[role="dialog"]',
        )
      )
        return;
      if ((e.target as HTMLElement)?.closest('button') && !['escape', 'r'].includes(e.key.toLowerCase())) return;
      if (e.code === 'Space') {
        e.preventDefault();
        speed.current = speed.current ? 0 : 1;
        refresh();
      }
      if (e.key === 'Escape') {
        setReclaiming(false);
        renderer.current?.setTool(null);
        setTool(null);
        setShop(false);
        setSelected(null);
        setSelectedVIP(null);
      }
      if (e.key.toLowerCase() === 'r') {
        if (renderer.current?.tool) {
          rotation.current = (rotation.current + 1) % 4;
          renderer.current.setPlacementRotation(rotation.current);
          refresh();
        }
      }
      if (['1', '2', '4'].includes(e.key)) {
        speed.current = Number(e.key);
        refresh();
      }
    };
    // The menu needs save metadata, not a WebGL scene. The world is created on play.
    void loadGame().then(savedState => {
      if (live) setCurrentSave(savedState);
    }).catch(() => {
      if (live) setError(L('Не удалось прочитать сохранение. Можно начать новый остров или импортировать резервную копию. Исходная запись не перезаписана.', 'Could not read the save. You can start a new island or import a backup. The original record has not been overwritten.'));
    }).finally(() => { if (live) { setMenuReady(true); performance.mark('island:menu-ready'); } });
    let loadingPromise: Promise<IslandRenderer> | null = null;
    initializeRenderer.current = (profile) => {
      if (renderer.current) return Promise.resolve(renderer.current);
      if (loadingPromise) return loadingPromise;
      loadingPromise = (async () => {
        setError('');
        setLoadingPhase(L('Загружаем графику…', 'Loading graphics…'));
        performance.mark('island:graphics-start');
        const rendererModule = await import('@/lib/game/renderer');
        if (!live || !canvas.current) throw new Error('Island view closed');
        performance.measure('island:graphics-download', 'island:graphics-start');
        setLoadingPhase(L('Создаём остров…', 'Creating the island…'));
        await nextPaint();
        if (!live || !canvas.current) throw new Error('Island view closed');
        performance.mark('island:scene-start');
        const r = new rendererModule.IslandRenderer(
          canvas.current,
          profile,
          graphicsRef.current,
        );
        ownedRenderer = r;
        renderer.current = r;
        const auditParams = new URLSearchParams(location.search);
        if (process.env.NODE_ENV !== 'production' && auditParams.get('qa') === '1' && auditParams.get('metrics') === '1') {
          void import('@/lib/game/audit-metrics').then(({ attachAuditMetrics }) => {
            if (live && renderer.current === r) disposeAudit = attachAuditMetrics(r.scene);
          });
        }
        r.onSelect = (id) => {
          if (menuRef.current) return;
          setSelectedVIP(null);
          setSelected(id);
          setShop(false);
          setTool(null);
          r.setTool(null);
          r.select(sim.current.state.buildings.find((b) => b.id === id));
        };
        r.onOrderFollower = (id) => {
          if (menuRef.current) return;
          setSelected(null);setSelectedVIP(null);setShop(false);setTool(null);r.setTool(null);r.select();
          setFocusedFollower(id);setWindow('community');
        };
        r.onOrderVIP = (id) => {
          if (menuRef.current) return;
          setSelected(null);
          setSelectedVIP(id);
          setOrderName(
            sim.current.state.vip.find((v) => v.id === id)?.orderName ?? '',
          );
          setShop(false);
          setTool(null);
          r.setTool(null);
          r.select();
        };
        r.canPlace = (kind, x, z) =>
          (r.movingId === null ? sim.current.validate(kind, x, z, r.layer) : sim.current.validateRelocation(r.movingId, x, z)) === null;
        r.isOperating = (building) => sim.current.status(building) === 'Работает';
        r.canReclaim=(x,z)=>reclamationPlan(sim.current,x,z,r.reclaimSize).issue===null;
        r.onReclaimPreview=setReclaimHover;
        r.onReclaim=(x,z)=>{
          if(menuRef.current)return;
          const result=sim.current.reclaimArea(x,z,r.reclaimSize);
          if(typeof result==='string')notify(result,true);
          else {r.setWorld(sim.current.worldProfile);r.sync(sim.current.state.buildings);}
          refresh();
        };
        r.onCell = (x, z) => {
          if (menuRef.current) return;
          if (!r.tool) return;
          if (r.movingId !== null) {
            const id=r.movingId, error=sim.current.relocate(id,x,z,rotation.current);
            if(error)notify(error,true);
            else {
              r.setTool(null);setTool(null);r.sync(sim.current.state.buildings);
              setSelected(id);r.select(sim.current.state.buildings.find(b=>b.id===id));
              notify(L('Постройка перенесена.', 'Building moved.'));
              void save(true);
            }
            refresh();return;
          }
          const previousGuide=nextGuide(sim.current);
          const result = sim.current.build(
            r.tool,
            x,
            z,
            r.layer,
            rotation.current,
          );
          if (!result.ok) {
            if (
              result.error !== 'Место уже занято' ||
              (r.tool !== 'path')
            )
              notify(result.error ?? 'Не удалось построить', true);
          } else {
            actionSound('build');
            if(r.tool==='statue' && result.id)sim.current.setStatueGod(result.id,statueGod.current);
            r.sync(sim.current.state.buildings);
            if (r.tool !== 'path') {
              notify(`${CATALOG[r.tool].name}: построено`);
              const placed = sim.current.state.buildings.at(-1);
              setTool(null);
              r.setTool(null);
              if (placed) {
                const guideAdvanced = sim.current.state.challenge.campaign.phase === 'prologue'
                  && previousGuide?.kind === placed.kind
                  && nextGuide(sim.current)?.kind !== placed.kind
                  && sim.current.status(placed) === 'Работает';
                setSelected(guideAdvanced ? null : placed.id);
                r.select(guideAdvanced ? undefined : placed);
              }
            } else {
              if(sim.current.state.challenge.campaign.phase==='prologue' && previousGuide?.kind===r.tool && nextGuide(sim.current)?.kind!==r.tool) {
                setTool(null);r.setTool(null);setSelected(null);r.select();
                notify(L('Достаточно. Переходим к следующему шагу поручения.','That is enough. Continue with the next assignment step.'));
              } else r.setGuideCell(suggestedCell(sim.current, r.tool), r.tool);
            }
          }
          refresh();
        };
        disposeTools = registerIslandTools(
          () => sim.current,
          () => {
            r.sync(sim.current.state.buildings);
            refresh();
          },
        );
        let last = performance.now(),
          acc = 0,
          count = 0;
        timer = setInterval(() => {
          const now = performance.now(),
            elapsed = Math.min(0.3, (now - last) / 1000);
          last = now;
          r.active = !menuRef.current && !document.hidden;
          if (!r.active) { r.paused = true; acc = 0; return; }
          if (cinematic.current) { r.paused = true; acc = 0; return; }
          r.paused =
            menuRef.current ||
            !speed.current ||
            !!sim.current.state.mini ||
            document.hidden ||
            briefingPending(sim.current.state) ||
            reviewing.current;
          r.setProgress(
            sim.current.state.tutorial.briefed,
            sim.current.state.buildings,
          );
          const previousRevision = sim.current.state.revision;
          if (!r.paused && speed.current) {
            acc += elapsed * speed.current;
            let steps = 0;
            while (acc >= 0.1 && steps < 20) {
              sim.current.step();
              acc -= 0.1;
              steps++;
            }
          } else acc = 0;
          // Contractor stages change terrain outside direct UI actions. Preserve the active tool and camera.
          if (r.profile !== sim.current.worldProfile) r.setWorld(sim.current.worldProfile);
          if (previousRevision !== sim.current.state.revision) r.sync(sim.current.state.buildings);
          r.syncWeather(sim.current.state);
          r.syncGuests(sim.current.state.guests);
          r.syncOrder(sim.current.state);
          r.syncTransport(
            sim.current.state.transport,
            sim.current.state.buildings,
          );
          if (++count % 2 === 0) refresh();
        }, 100);
        auto = setInterval(() => {
          if (sim.current.state.started) void save(true);
        }, 20000);
        document.addEventListener('visibilitychange', hidden);
        window.addEventListener('pagehide', persistOnExit);
        window.addEventListener('beforeunload', persistOnExit);
        window.addEventListener('keydown', keys);
        performance.measure('island:scene-create', 'island:scene-start');
        setReady(true);
        refresh();
        return r;
      })().catch((e) => {
        releaseRenderer();
        loadingPromise = null;
        if (live) {
          console.error(e);
          setReady(false);
          setError(L('Не удалось загрузить 3D-остров. Обновите страницу; если ошибка повторяется, проверьте соединение и аппаратное ускорение браузера.', 'Could not load the 3D island. Reload the page; if this persists, check your connection and browser hardware acceleration.'));
        }
        throw e;
      });
      return loadingPromise;
    };
    return () => {
      persistOnExit();
      live = false;
      initializeRenderer.current = null;
      releaseRenderer();
      void releaseSaveSession();
    };
  }, []);
  const parkStatus = sim.current.admissionsStatus();
  const s = sim.current.state,
    b = s.buildings.find((v) => v.id === selected),
    mission = isCampaign(s)
      ? campaignMissions()[s.mission]
      : MISSIONS[s.mission],
    day = sim.current.day;
  const sound = useSoundscape(menuOpen ? 'surface' : layer, !menuOpen && isRitualNight(s.tick), menuOpen || briefingPending(s) || reviewPage !== null);
  const programGuests = s.guests
    .filter((g) => g.status !== 'leaving' && g.age >= 18)
    .sort((a, b) => Number(!!b.nightGuest) - Number(!!a.nightGuest));
  const eveningGuestCount = programGuests.filter((g) => g.nightGuest).length;
  const latest = s.messages[0];
  const unlocked = (feature: Feature) => featureUnlocked(s, feature);
  const expansionFeature: Feature = layer === 'underground' ? 'underground' : 'territory';
  const canExpand = unlocked(expansionFeature);
  const guide = nextGuide(sim.current, !!tool);
  const objectives = isCampaign(s) ? campaignObjectives(sim.current) : [];
  const nightLesson = windowName === 'club' ? nextNightPractice(sim.current) : null;
  const missionComplete = sim.current.missionDone();
  const buildingCard = useRef<HTMLElement>(null);
  const rewardButton = useRef<HTMLButtonElement>(null);
  const rewardedFocus = useRef<{ state: GameState; mission: number } | null>(null);
  const comment = s.challenge.campaign.ghostComment;
  useEffect(() => {
    if(menuOpen || !comment || briefingPending(s)) return;
    const timeout = setTimeout(() => {
      if(sim.current.state.challenge.campaign.ghostComment===comment){
        delete sim.current.state.challenge.campaign.ghostComment;
        redraw(v=>v+1);
      }
    }, 14000);
    return () => clearTimeout(timeout);
  }, [menuOpen, comment, s]);
  useEffect(() => {
    // Let the player finish reading the issue before returning focus to the reward.
    if (!ready || menuOpen || deskOpen || !s.started || briefingPending(s) || !missionComplete) return;
    if (rewardedFocus.current?.state === s && rewardedFocus.current.mission === s.mission) return;
    rewardedFocus.current = { state: s, mission: s.mission };
    setSelected(null); setSelectedVIP(null); setShop(false); setTool(null);
    setWindow(null); setDeskOpen(false); setReviewPage(null);
    renderer.current?.setTool(null); renderer.current?.select();
    const frame = requestAnimationFrame(() => {
      rewardButton.current?.focus({ preventScroll: true });
      rewardButton.current?.scrollIntoView({block: 'nearest'});
    });
    return () => cancelAnimationFrame(frame);
  }, [ready, menuOpen, deskOpen, s, s.mission, missionComplete]);
  const incomingBoat = s.transport.boats.find(
    (boat) => !boat.cancelled && boat.elapsed < BOAT_LANDING,
  );
  const airport = s.buildings.find(
    (building) => building.kind === 'airport',
  );
  const airportNeedsPower =
    airport && sim.current.status(airport) === 'Не хватает мощности';
  let guideTarget = guide?.target ?? '';
  if (guideTarget === 'build' && guide?.kind)
    guideTarget =
      tool === guide.kind ? 'map' : shop ? `item-${guide.kind}` : 'shop';
  else if (guideTarget === 'mission' && b) guideTarget = 'close-card';
  else if (guideTarget === 'hire')
    guideTarget = windowName === 'budget' ? 'hire' : 'budget';
  else if (
    ['program', 'incident', 'festival', 'night-practices'].includes(guideTarget) &&
    windowName !== 'club'
  )
    guideTarget = 'club';
  else if (guideTarget === 'vip' && windowName === 'vip')
    guideTarget = 'invite-singer';
  const guided = (target: string, className = '') =>
    `${className} ${target && guideTarget === target ? 'tutorial-focus' : ''}`;
  const closeReview = () => {
    reviewing.current = false;
    setReviewPage(null);
  };
  useEffect(() => {
    const item = document.querySelector('.catalog-item.tutorial-focus');
    item?.scrollIntoView({ block: 'nearest', inline: 'center' });
  }, [guideTarget]);
  useEffect(() => {
    if (latest) setToast({ text: latest.text, bad: latest.kind === 'bad' });
  }, [latest]);
  const chooseTool = (kind: BuildingKind) => {
    setReclaiming(false);
    setSelectedVIP(null);
    if (!buildingUnlocked(s, kind)) {
      notify(lockedReason(BUILDING_STAGE[kind]), true);
      return;
    }
    const d = CATALOG[kind],
      next = d.layer ?? 'surface';
    if (
      next === 'underground' &&
      !s.buildings.some((v) =>
        ['entrance', 'sealedEntrance'].includes(v.kind),
      )
    ) {
      notify('Сначала постройте подземный вход на поверхности.', true);
      return;
    }
    if (next !== layer) {
      renderer.current?.setLayer(next, s.buildings);
      renderer.current?.syncDungeon(s.challenge.dungeon, s.buildings);
      setLayer(next);
    }
    setSelected(null);
    renderer.current?.select();
    setWindow(null);
    setTool(kind);
    setShop(false);
    setCategory(d.category);
    renderer.current?.setTool(kind);
    const cell = suggestedCell(sim.current, kind);
    renderer.current?.setGuideCell(cell, kind);
    if (cell && s.mission < 9)
      renderer.current?.focus(
        cell[0] + (d.size - 1) / 2,
        cell[1] + (d.size - 1) / 2,
      );
  };
  const changeLayer = (next: Layer) => {
    setReclaiming(false);
    setSelectedVIP(null);
    if (next === 'underground' && !unlocked('underground')) {
      notify(lockedReason(5), true);
      return;
    }
    if (
      next === 'underground' &&
      !s.buildings.some((v) =>
        ['entrance', 'sealedEntrance'].includes(v.kind),
      )
    ) {
      setCategory('cult');
      setShop(true);
      notify('Выберите подземный вход и постройте его на поверхности.');
      return;
    }
    setLayer(next);
    setCategory(next === 'underground' ? 'cult' : 'services');
    setShop(false);
    setTool(null);
    setSelected(null);
    renderer.current?.setLayer(next, s.buildings);
  };
  const openWindow = (name: WindowName) => {
    const practice = name === 'club' && nextNightPractice(sim.current);
    if (practice) setMiniMode(practice);
    const feature =
      name === 'budget' ||
      name === 'club' ||
      name === 'vip' ||
      name === 'districts' ||
      name === 'territory'
        ? name === 'territory' ? expansionFeature : name
        : null;
    if (feature && !unlocked(feature)) {
      notify(lockedReason(FEATURE_STAGE[feature]), true);
      return;
    }
    setWindow(name);
    setShop(false);
    setTool(null);
    renderer.current?.setTool(null);
  };
  const downloadSave = (state: GameState, filename: string) => {
    const blob = new Blob([JSON.stringify(state, null, 2)], {
        type: 'application/json',
      }),
      url = URL.createObjectURL(blob),
      a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  };
  const exportSave = () => downloadSave(s, `immaculate-island-day-${day}.json`);
  const replaceState = (state: GameState) => {
    setReclaiming(false);
    renderer.current?.finishCollapse();
    cinematic.current = null;
    setCollapseArchive(null);
    setSelectedVIP(null);
    sim.current = new Simulation(prepareCampaignResume(state));
    setDeskOpen(false);
    renderer.current?.setWorld(sim.current.worldProfile);
    renderer.current?.setDistrictLevels(state.challenge.districtLevels);
    renderer.current?.sync(state.buildings, false);
    renderer.current?.syncGuests(state.guests);
    renderer.current?.setLayer('surface', state.buildings);
    renderer.current?.resetView();
    setLayer('surface');
    setSelected(null);
    setTool(null);
    speed.current = 0;
    setWindow(state.mini ? 'club' : null);
    closeReview();
    refresh();
  };
  const activateIsland = async (read: () => GameState | Promise<GameState>, backupName = 'Перед загрузкой острова') => {
    if(changingIsland.current) return;
    changingIsland.current=true;setStorageBusy(true);
    const oldSpeed=speed.current;speed.current=0;
    const hadOwnership=ownsSaveSession();
    let loaded=false, graphicsFailed=false;
    try {
      await acquireSaveSession();
      const state=structuredClone(await read());
      await pendingSave.current;
      // A menu in another tab may have an older preview. Back up the actual saved island
      // after acquiring ownership, rather than overwriting history with that preview.
      const previous=hadOwnership && sim.current.state.started ? sim.current.state : await loadGame();
      if(previous?.started)await snapshotGame(previous,backupName);
      const target = new Simulation(prepareCampaignResume(state));
      if (!initializeRenderer.current) throw new Error('View is not ready');
      await initializeRenderer.current(target.worldProfile).catch(error => { graphicsFailed=true; throw error; });
      replaceState(target.state);
      renderer.current!.active = true;
      renderer.current!.syncWeather(sim.current.state);
      renderer.current!.syncOrder(sim.current.state);
      await nextPaint();
      menuRef.current=false;setMenuOpen(false);
      speed.current=state.started?1:0;
      loaded=true;
    } catch (error) {
      speed.current=oldSpeed;
      if (!graphicsFailed) notify(error instanceof SaveSessionError ? t(error.message) : L('Остров не заменён: не удалось прочитать запись или сохранить предыдущий остров. Экспортируйте текущую игру и повторите.', 'The island was not replaced: the save could not be read or the previous island backed up. Export the current game and retry.'),true);
    } finally {
      if(!loaded&&!hadOwnership)await releaseSaveSession();
      changingIsland.current=false;setStorageBusy(false);setLoadingPhase('');
    }
    if(loaded)await save(true);
  };
  const importSave = async (e: ChangeEvent<HTMLInputElement>) => {
    const input=e.target,file=input.files?.[0];
    if(!file)return;
    try {
      if(file.size>8_000_000)throw new Error('Файл слишком большой');
      const loaded=parseSave(await file.text());
      await activateIsland(()=>loaded);
      speed.current=0;
    } catch(error) {notify(error instanceof Error?error.message:'Не удалось прочитать файл',true);}
    input.value='';
  };
  const startOperation = () => {
    const target = programGuests[targetIndex % programGuests.length];
    const result = sim.current.startMini(miniMode, target?.id);
    if (result) {
      notify(result, true);
      return;
    }
    previousSpeed.current = speed.current;
    speed.current = 0;
    refresh();
  };
  const finishOperation = (abort = false) => {
    sim.current.finishMini(abort);
    speed.current = previousSpeed.current;
    renderer.current?.syncGuests(s.guests);
    refresh();
  };
  const average = s.guests.length
    ? Math.round(
        s.guests.reduce((n, g) => n + g.happiness, 0) / s.guests.length,
      )
    : Math.round(s.trust);
  const power = sim.current.power(),
    progress = Math.round(
      (s.mission / (isCampaign(s) ? LAST_MISSION : 9)) * 100,
    );

  const refreshHistory = async () => {
    setHistoryLoading(true);
    try {setSlots(await listSaveSlots());setHistoryError('');}
    catch {setHistoryError(L('История сохранений недоступна. Текущий остров можно загрузить отдельно.', 'Save history is unavailable. You can still load the current island.'));}
    finally {setHistoryLoading(false);}
  };
  const showMenu = async () => {
    if(changingIsland.current)return;
    speed.current=0;
    await pendingSave.current;
    await save(true);
    menuRef.current=true;setMenuOpen(true);
    if (renderer.current) renderer.current.active = false;
    setCurrentSave(structuredClone(sim.current.state));
    void refreshHistory();
    setWindow(null);setShop(false);setTool(null);
    renderer.current?.setTool(null);closeReview();
  };
  const loadSelected = () => activateIsland(async()=>{
    const latest=await loadGame();
    if(!latest)throw new Error('No current save');
    return latest;
  });
  const startNew = (difficulty: Difficulty) => activateIsland(()=>createCampaignState(difficulty),'Перед новым островом');
  const exportSlot = async (id: string) => {
    if(changingIsland.current)return;
    changingIsland.current=true;setStorageBusy(true);
    try {downloadSave(await readSaveSlot(id),`immaculate-island-${id}.json`);}
    catch {notify(L('Не удалось экспортировать запись.', 'Could not export this save.'),true);}
    finally {changingIsland.current=false;setStorageBusy(false);}
  };
  const deleteSlot = async (id: string) => {
    if(changingIsland.current)return;
    changingIsland.current=true;setStorageBusy(true);
    try {await acquireSaveSession();await deleteSaveSlot(id);await refreshHistory();}
    catch (error) {notify(error instanceof SaveSessionError ? t(error.message) : L('Не удалось удалить запись.', 'Could not delete this save.'),true);}
    finally {changingIsland.current=false;setStorageBusy(false);}
  };
  const member = s.vip.find(
    (v) => v.id === selectedVIP && v.status === 'member',
  );
  const focusBuilding = (id:number) => {
    const target=sim.current.state.buildings.find(item=>item.id===id);
    if(!target)return;
    if(target.layer==='underground') {
      const room=s.challenge.dungeon.rooms.find(r=>roomContains(r,target.x,target.z));
      sim.current.switchRoom(room?.id??0);
    }
    changeLayer(target.layer);
    renderer.current?.syncDungeon(s.challenge.dungeon,s.buildings);
    setWindow(null);setShop(false);setTool(null);setSelectedVIP(null);
    renderer.current?.setTool(null);setSelected(id);renderer.current?.select(target);
    const half=(CATALOG[target.kind].size-1)/2;
    renderer.current?.focus(target.x+half,target.z+half);
    requestAnimationFrame(()=>buildingCard.current?.focus({preventScroll:true}));
  };
  const showGuideSite = () => {
    const kind=tool??guide?.kind;
    if(!kind)return;
    chooseTool(kind);
    const cell=suggestedCell(sim.current,kind);
    if(cell){const half=(CATALOG[kind].size-1)/2;renderer.current?.focus(cell[0]+half,cell[1]+half);}
    else notify(L('Свободная площадка не найдена. Освободите место или расширьте остров.', 'No suitable site found. Clear some space or expand the island.'),true);
  };
  const chooseRoom=(id:number)=>{
    if(!sim.current.switchRoom(id))return;
    changeLayer('underground');setWindow(null);renderer.current?.syncDungeon(s.challenge.dungeon,s.buildings);refresh();
  };
  const startReclamation=(size=2)=>{
    changeLayer('surface');setWindow(null);setSelected(null);setTool(null);setReclaimSize(size);setReclaimHover(null);setReclaiming(true);renderer.current?.setReclamation(true,size);
  };
  const reclaimQuote=reclaiming&&reclaimHover?reclamationPlan(sim.current,...reclaimHover,reclaimSize):null;
  return localize(
    <main
      className={`island-game ${layer === 'underground' ? 'underworld' : ''} ${tool ? 'placing' : ''}`}
    >
      {collapseArchive && <CollapseSequence difficulty={s.difficulty} onSkip={()=>renderer.current?.skipCollapse()} onFinish={()=>{
        const next=rebirth(sim.current,collapseArchive);
        if(next){replaceState(next);speed.current=1;void save(true);}
      }}/>}
      <input
        ref={importInput}
        type="file"
        accept="application/json,.json"
        onChange={importSave}
        hidden
      />
      {menuOpen && (
        <MainMenu
          ready={menuReady}
          loadingPhase={loadingPhase}
          error={error}
          notice={toast?.bad ? t(toast.text) : undefined}
          language={language}
          graphics={graphics}
          onGraphics={changeGraphics}
          graphicsStorageError={graphicsStorageError}
          sound={sound}
          current={currentSave}
          slots={slots}
          busy={storageBusy}
          historyLoading={historyLoading}
          historyError={historyError}
          onSlot={id => void activateIsland(() => readSaveSlot(id))}
          onExportSlot={id => void exportSlot(id)}
          onDeleteSlot={id => void deleteSlot(id)}
          onLanguage={(lang) => {
            setLanguage(lang);
            setUILanguage(lang);
          }}
          onNew={startNew}
          onLoad={loadSelected}
          onImport={() => importInput.current?.click()}
        />
      )}
      <div className="game-session" inert={menuOpen || storageBusy}>
        {!menuOpen && <time className="island-clock">{daylightAt(s.tick).clock}</time>}
        {s.started && !menuOpen && (
          <button
            className={guided('daily', 'daily-launch')}
            onClick={() => {
              setDeskSection('daily');
              setDeskOpen(true);
              setShop(false);
              setWindow(null);
            }}
          >
            Island Daily{' '}
            {s.challenge.reports.some(
              (r) => r.day > s.challenge.lastReadDay,
            ) && <b>{L('НОВЫЙ ВЫПУСК', 'NEW ISSUE')}</b>}
            {s.challenge.investigations.some((i) =>
              ['research', 'warning'].includes(i.stage),
            ) && (
              <b>
                {
                  s.challenge.investigations.filter((i) =>
                    ['research', 'warning'].includes(i.stage),
                  ).length
                }{' '}
                {L('ТЕМЫ', 'STORIES')}
              </b>
            )}
          </button>
        )}
        <ChallengeDesk
          sim={sim.current}
          open={deskOpen && !menuOpen}
          onClose={() => setDeskOpen(false)}
          initialTab={deskSection}
          act={act}
          onFastForward={() => {
            speed.current = 4;
            setDeskOpen(false);
            refresh();
          }}
        />
        {!menuOpen && !briefingPending(s) && s.ghost && s.challenge.campaign.ghostComment && <aside className="ghost-comment"><MentorPortrait ghost/><p>{s.challenge.campaign.ghostComment[language]}</p><button aria-label={L('Закрыть комментарий','Dismiss comment')} onClick={()=>act(()=>{delete s.challenge.campaign.ghostComment;})}>×</button><button className="text-button" onClick={()=>act(()=>{s.challenge.campaign.commentsMuted=true;delete s.challenge.campaign.ghostComment;})}>{L('Без комментариев','Mute comments')}</button></aside>}
        <MentorDialogue
          open={
            !menuOpen &&
            ready &&
            (briefingPending(s) || reviewPage !== null)
          }
          capital={DIFFICULTIES[s.difficulty].cash}
          mission={s.mission}
          script={isCampaign(s) ? campaignBriefings(s) : undefined}
          page={reviewPage ?? s.tutorial.page}
          ghost={s.ghost}
          review={reviewPage !== null}
          onBack={() => {
            if (reviewPage !== null)
              setReviewPage(Math.max(0, reviewPage - 1));
            else {
              sim.current.previousBriefingPage();
              refresh();
            }
          }}
          onClose={closeReview}
          onNext={() => {
            if (reviewPage !== null) {
              if (reviewPage >= campaignBriefings(s).length - 1)
                closeReview();
              else setReviewPage(reviewPage + 1);
              return;
            }
            const completed = sim.current.advanceBriefing();
            if (completed) {
              setCategory(
                s.mission === 0
                  ? 'paths'
                  : s.mission === 1
                    ? 'services'
                    : s.mission === 2
                      ? 'leisure'
                      : s.mission === 5
                        ? 'cult'
                        : 'services',
              );
              setSelected(null);
              setShop(false);
              setWindow(null);
              if (s.mission === 0) {
                speed.current = 1;
                const shore = suggestedCell(sim.current, 'pier');
                if (shore) renderer.current?.focus(...shore);
                else renderer.current?.resetView();
              }
              if (!isCampaign(s) && s.mission === 7)
                sim.current.claimMission();
            }
            refresh();
            void save(true);
          }}
        />
        {!menuOpen && ready && guide && (
          <aside className="tutorial-hint" aria-live="polite">
            <span className="tutorial-step">
              {String(s.mission + 1).padStart(2, '0')}
            </span>
            <p>
              {guideTarget === 'map'
                ? 'Поставьте объект на подсвеченную площадку или другое подходящее место.'
                : guideTarget === 'close-card'
                  ? 'Закройте карточку здания, чтобы получить награду за поручение.'
                  : guide.text}
            </p>
            {guideTarget === 'map' && <button className="guide-refocus" onClick={showGuideSite}>{L('Показать место','Show site')}</button>}
          </aside>
        )}
        <canvas
          ref={canvas}
          className="island-canvas"
          aria-label="Трёхмерный остров. Выберите постройку и нажмите на свободную клетку. Правая кнопка — камера."
        />
        {!menuOpen && !collapseArchive && !briefingPending(s) && <div className="expansion-controls">
          <button className={guided('territory')} disabled={!canExpand} onClick={()=>openWindow('territory')}><Map size={16}/>{layer==='surface'?L('Расширить остров','Expand island'):L('Купить комнату','Buy chamber')}</button>
          <button className={guided('districts')} disabled={!unlocked('districts')} title={!unlocked('districts') ? t(lockedReason(FEATURE_STAGE.districts)) : undefined} onClick={()=>openWindow('districts')}><Layers size={16}/>{L('Районы','Districts')}{unlocked('districts') ? ` · ${DISTRICT_IDS.reduce((n,id)=>n+districtLevel(s,id),0)}/${DISTRICT_IDS.length*MAX_DISTRICT_LEVEL}` : ''}</button>
          <button disabled={!s.started} onClick={()=>openWindow('buildings')}><Briefcase size={16}/>{L('Постройки острова','Island buildings')}</button>
          {unlocked('underground') && <button onClick={()=>{setFocusedFollower(null);openWindow('community');}}><Users size={16}/>{L('Община ордена','Order community')}</button>}
          {unlocked('budget') && (s.cash<0 || s.bankruptDays>0) && <button className="finance-warning" onClick={()=>openWindow('budget')}><Wallet size={16}/>{s.bankruptDays>=3?L('Работа остановлена: нехватка средств','Operations halted: cash shortage'):L('Касса в минусе — открыть финансы','Cash is negative — open Finance')}</button>}
          {layer==='underground' && <select aria-label={L('Выбрать подземную комнату','Choose underground chamber')} value={s.challenge.dungeon.active} onChange={e=>chooseRoom(Number(e.target.value))}><option value={0}>{L('Главное подземелье','Main dungeon')}</option>{s.challenge.dungeon.rooms.map(r=><option key={r.id} value={r.id}>{L('Комната','Chamber')} {r.id}</option>)}</select>}
          {reclaiming && <div className="reclamation-help">{L('Клик — купить участок. Зажмите ЛКМ для перемещения. Старая суша бесплатна.','Click to buy a plot. Hold the left button to pan. Existing land is free.')}<div className="reclaim-sizes">{RECLAMATION_SIZES.map(n=><button key={n} aria-pressed={reclaimSize===n} onClick={()=>{setReclaimSize(n);renderer.current?.setReclamation(true,n);}}>{n} × {n}</button>)}</div><b>{reclaimQuote?(reclaimQuote.issue??`${reclaimQuote.cells.length} ${L('клеток','cells')} · $${reclaimQuote.cost.toLocaleString()}`):`${L('Наведите на берег','Point to the coast')} · $${reclamationPrice(sim.current)} / ${L('клетка','cell')}`}</b><button onClick={()=>{setReclaiming(false);renderer.current?.setReclamation(false);}}>{L('Готово','Done')}</button></div>}
        </div>}
        <header className="topbar">
          <button
            className="header-save"
            aria-label="Главное меню"
            onClick={showMenu}
          >
            <Trees size={18} />
          </button>
          <div className="brand">
            <div>
              <strong>IMMACULATE</strong>
              <small>ISLAND</small>
            </div>
          </div>
          <button
            className="stat stat-button"
            onClick={() => openWindow('budget')}
            title={
              unlocked('budget')
                ? 'Открыть финансовый отчёт'
                : lockedReason(3)
            }
            disabled={!unlocked('budget')}
          >
            <Wallet />
            <div>
              <small>Бюджет</small>
              <strong className={s.cash < 0 ? 'negative' : ''}>
                {money(s.cash)}
              </strong>
            </div>
          </button>
          <div className="stat">
            <Users />
            <div>
              <small>
                {incomingBoat
                  ? `Катер · ${Math.ceil(BOAT_LANDING - incomingBoat.elapsed)} сек.`
                  : 'На острове'}
              </small>
              <strong>
                {s.guests.length} <em>гостей</em>
              </strong>
            </div>
          </div>
          <button
            className="stat stat-button occult-stat"
            hidden={!unlocked('club')}
            disabled={!unlocked('club')}
            onClick={() => openWindow('club')}
          >
            <Sparkles />
            <div>
              <small>Адренохром</small>
              <strong>{s.essence}</strong>
            </div>
          </button>
          <div className="day">
            {daylightAt(s.tick).daylight > .5 ? <Sun size={21} aria-label={L('День', 'Daytime')}/> : <Moon size={21} aria-label={L('Ночь', 'Night')}/>}
            <div>
              <strong>День {String(day).padStart(2, '0')}</strong>
              <small>
                {s.ghost ? 'Новая репутация' : 'Сезон открытий'}
              </small>
            </div>
          </div>
          <button
            className="header-save"
            aria-label="Сохранения и настройки"
            title={L('Настройки и сохранения', 'Settings and saves')}
            onClick={() => openWindow('save')}
          >
            <Settings size={19} />
          </button>
        </header>
        <h1 className="sr-only">IMMACULATE ISLAND</h1>
        <nav className="tool-rail" aria-label="Управление островом">
          <button
            className={guided('shop', shop ? 'active' : '')}
            aria-label="Магазин построек"
            title="Строительство"
            onClick={() => {
              setShop(!shop);
              setSelected(null);
              setTool(null);
              renderer.current?.setTool(null);
              if (!shop && guide?.kind)
                setCategory(CATALOG[guide.kind].category);
            }}
          >
            <Plus />
          </button>
          <button
            title={
              unlocked('budget') ? 'Финансовый отчёт' : lockedReason(3)
            }
            aria-label="Финансовый отчёт"
            className={guided('budget')}
            disabled={!unlocked('budget')}
            onClick={() => openWindow('budget')}
          >
            <Wallet />
          </button>
          <button
            title={unlocked('vip') ? 'Знаменитости' : lockedReason(6)}
            aria-label="Знаменитости"
            className={guided('vip')}
            disabled={!unlocked('vip')}
            onClick={() => openWindow('vip')}
          >
            <Star />
          </button>
          <button
            title={unlocked('club') ? 'Тайный клуб' : lockedReason(4)}
            aria-label="Тайный клуб"
            className={guided('club')}
            disabled={!unlocked('club')}
            onClick={() => openWindow('club')}
          >
            <Landmark />
          </button>
          <button
            title={
              canExpand
                ? 'Расширить территорию'
                : lockedReason(FEATURE_STAGE[expansionFeature])
            }
            aria-label="Расширить территорию"
            className={guided('territory')}
            disabled={!canExpand}
            onClick={() => openWindow('territory')}
          >
            <Map />
          </button>
          <span />
          <button
            title="Управление и правила"
            aria-label="Управление и правила"
            onClick={() => openWindow('help')}
          >
            <CircleHelp />
          </button>
        </nav>
        {!b && !member && (!s.ghost || briefingPending(s)) && (
          <aside className="task-panel">
            <div className="panel-kicker">
              <span className="dot" />
              {s.ghost ? 'ГЛАВА II · НОВЫЙ БРЕНД' : 'ГЛАВА I · НАСЛЕДИЕ'}
            </div>
            <h2>
              {s.started
                ? mission.title
                : 'Добро пожаловать\nв управление.'}
            </h2>
            {!s.started && <p className="mentor-quote">
              «
              {s.started
                ? mission.quote
                : 'Я предлагаю вам остров, стартовый капитал и полную свободу управления. Некоторые вопросы мы обсудим после открытия.'}
              »
            </p>}
            <div className={`mentor-sign ${s.ghost ? 'ghost-mentor' : ''}`}>
              <span className="mentor-portrait">
                {!menuOpen && <MentorPortrait ghost={s.ghost} />}
              </span>
              <div>
                <strong>{MENTOR_NAME}</strong>
                <small>
                  {s.ghost
                    ? 'На связи с той стороны'
                    : 'Лично заинтересован в успехе'}
                </small>
              </div>
            </div>
            {s.started ? (
              <>
                <div className="task-row">
                  <span>
                    {sim.current.missionDone() ? (
                      <Check size={16} />
                    ) : (
                      String(s.mission + 1).padStart(2, '0')
                    )}
                  </span>
                  <div>
                    <strong>{objectives.length ? L('Условия поручения', 'Assignment checklist') : mission.goal}</strong>
                    {mission.reward > 0 && (
                      <small>Вознаграждение: {money(mission.reward)}</small>
                    )}
                  </div>
                </div>
                {objectives.length > 0 && <ul className="mission-checklist" aria-live="polite">
                  {objectives.map(o => <li key={o.id} className={o.done ? 'complete' : ''}><span aria-hidden="true">{o.done ? '✓' : '○'}</span>{o.label}</li>)}
                </ul>}
                <Progress className="mission-progress" value={objectives.length ? objectives.filter(o=>o.done).length / objectives.length * 100 : progress} />
                {isCampaign(s) && s.mission === 9 && !briefingPending(s) && <DistrictProjects sim={sim.current} act={act} />}
                <div className="mission-action">
                  {sim.current.missionDone() ? (
                    <button
                      ref={rewardButton}
                      className={guided('mission', 'primary')}
                      disabled={storageBusy}
                      onClick={async () => {
                        if (changingIsland.current) return;
                        if (!isCampaign(s) && s.mission === 7) {
                          openWindow('news');
                          return;
                        }
                        if (isCampaign(s) && s.mission === 10) {
                          changingIsland.current=true;setStorageBusy(true);speed.current=0;
                          try {
                            await pendingSave.current;
                            const id = await archivePeak(structuredClone(s));
                            cinematic.current = id;
                            speed.current = 0;
                            setShop(false);setDeskOpen(false);setWindow(null);setSelected(null);setSelectedVIP(null);setTool(null);
                            renderer.current?.startCollapse(s.buildings);
                            setCollapseArchive(id);
                          } catch {
                            cinematic.current = null;
                            setCollapseArchive(null);
                            renderer.current?.finishCollapse();
                            notify(
                              L(
                                'Архив не записан. Переход отменён; ваш остров сохранён в текущем состоянии. Освободите место или экспортируйте игру.',
                                'Archive write failed. Transition cancelled; your island remains intact. Free storage or export your game.',
                              ),
                              true,
                            );
                          } finally {changingIsland.current=false;setStorageBusy(false);}
                          return;
                        }
                        act(() => sim.current.claimMission());
                        notify(
                          s.mission >= (isCampaign(s) ? LAST_MISSION : 9)
                            ? 'Кампания завершена. Остров открыт для свободного развития.'
                            : 'Задание выполнено. Открылось следующее поручение.',
                        );
                      }}
                    >
                      {isCampaign(s) && s.mission === 10
                        ? L(
                            'Сохранить архив и открыть спецвыпуск',
                            'Archive the island and open the special edition',
                          )
                        : !isCampaign(s) && s.mission === 7
                          ? 'Прочитать новость'
                          : !isCampaign(s) && s.mission === 8
                            ? 'Завершить историю'
                            : 'Получить награду и задание'}
                      <ArrowRight size={16} />
                    </button>
                  ) : (
                    <button
                      className="secondary"
                      onClick={() => {
                        if (isCampaign(s) && guide?.kind) {
                          chooseTool(guide.kind);
                          return;
                        }
                        if (guide?.target === 'night-practices') { openWindow('club'); return; }
                        if (guide?.target === 'districts') { openWindow('districts'); return; }
                        if (guide?.target === 'hire') { openWindow('budget'); return; }
                        if (guide?.target === 'vip') { openWindow('vip'); return; }
                        if (guide?.target === 'speed') {
                          speed.current = speed.current ? 4 : 1;
                          refresh();
                          return;
                        }
                        if (guide?.target === 'upgrade') {
                          const target = s.buildings.find(
                            (b) => b.kind === 'cafe',
                          );
                          if (target) {
                            if(layer!=='surface')changeLayer('surface');
                            setSelected(target.id);
                            renderer.current?.select(target);
                            renderer.current?.focus(target.x, target.z);
                          }
                          return;
                        }
                        if (
                          s.mission === 5 &&
                          s.buildings.some((v) =>
                            ['entrance', 'sealedEntrance'].includes(v.kind),
                          )
                        ) {
                          changeLayer('underground');
                          setCategory('cult');
                          setShop(true);
                          notify(
                            L('Выберите свободное место для зала под землёй.', 'Choose an open site for the underground hall.'),
                          );
                        } else if (s.mission === 6 && guide?.kind)
                          chooseTool(guide.kind);
                        else if (
                          s.mission === 6 &&
                          s.buildings.some((v) => v.kind === 'bungalow')
                        )
                          openWindow('vip');
                        else if (
                          isCampaign(s) &&
                          [3, 7, 8, 9, 12, 13, 14].includes(s.mission)
                        ) {
                          setDeskSection(s.mission === 7 ? 'weather' : s.mission === 8 ? 'press' : 'daily');
                          setDeskOpen(true);
                        }
                        else if (mission.tool) chooseTool(mission.tool);
                        else if (s.mission === 4 || s.mission === 8)
                          openWindow('club');
                        else if (s.mission === 6) openWindow('vip');
                        else openWindow('budget');
                      }}
                    >
                      {guide?.target === 'night-practices'
                        ? L('Осмотреть ночные практики', 'Inspect the night practices')
                        : guide?.target === 'districts'
                        ? L('Открыть районы', 'Open districts')
                        : guide?.target === 'speed'
                        ? (speed.current ? L('Ускорить время · 4×', 'Speed up · 4×') : L('Продолжить время', 'Resume time'))
                        : guide?.target === 'hire'
                        ? L('Нанять сотрудника', 'Hire staff')
                        : guide?.target === 'upgrade'
                        ? L(
                            'Улучшить существующее кафе',
                            'Upgrade the existing café',
                          )
                        : guide?.target === 'vip' || s.mission === 6 &&
                            !guide?.kind &&
                            s.buildings.some((v) => v.kind === 'bungalow')
                          ? 'Открыть контракты VIP'
                          : guide?.kind || (mission.tool && (!isCampaign(s)||![7,8,9,12,13,14].includes(s.mission)))
                            ? 'Перейти к строительству'
                            : 'Открыть управление'}
                      <ChevronRight size={16} />
                    </button>
                  )}
                </div>
              </>
            ) : (
              <button
                className="primary start-island"
                onClick={() => {
                  s.started = true;
                  speed.current = 1;
                  refresh();
                  chooseTool('pier');
                }}
              >
                Принять остров <ArrowRight size={17} />
              </button>
            )}
            {s.started && (
              <button
                className="text-button replay-briefing"
                onClick={() => {
                  reviewing.current = true;
                  setReviewPage(0);
                }}
              >
                Повторить объяснение
              </button>
            )}
          </aside>
        )}
        {member && (
          <aside
            key={`vip-${member.id}`}
            className="task-panel detail-panel order-card"
          >
            <button
              className="panel-close"
              aria-label="Закрыть карточку"
              onClick={() => setSelectedVIP(null)}
            >
              <X size={18} />
            </button>
            <div className="panel-kicker">СОВЕТ ОРДЕНА</div>
            <h2 data-localize={member.orderName ? 'off' : undefined}>
              {member.orderName || VIP_PROFILES[member.id].name}
            </h2>
            <dl>
              <dt>Мирское имя</dt>
              <dd>{VIP_PROFILES[member.id].name}</dd>
              <dt>Сфера деятельности</dt>
              <dd>{VIP_PROFILES[member.id].profession}</dd>
              <dt>Постоянный бонус</dt>
              <dd>{VIP_PROFILES[member.id].buff}</dd>
            </dl>
            <label>
              Имя в ордене
              <input
                aria-label="Имя в ордене"
                value={orderName}
                maxLength={32}
                placeholder="Дайте участнику новое имя"
                onChange={(e) => setOrderName(e.target.value)}
              />
            </label>
            <button
              className="primary full"
              disabled={!orderName.trim()}
              onClick={() =>
                act(() => sim.current.renameVIP(member.id, orderName))
              }
            >
              Сохранить имя
            </button>
          </aside>
        )}
        {b && (
          <aside
            key={`building-${b.id}`}
            className="task-panel detail-panel"
            ref={buildingCard} tabIndex={-1}
          >
            <button
              className={guided('close-card', 'panel-close')}
              aria-label="Закрыть карточку"
              onClick={() => {
                setSelected(null);
                renderer.current?.select();
              }}
            >
              <X size={18} />
            </button>
            <div className="panel-kicker">ОБЪЕКТ ОСТРОВА</div>
            <div className="building-card-picture"><BuildingArt kind={b.kind} god={b.god} level={b.level}/></div>
            <h2>{CATALOG[b.kind].name}</h2>
            <div
              className={`building-status ${sim.current.status(b) === 'Работает' ? 'good' : 'warning'}`}
            >
              <span className="dot" />
              {sim.current.status(b)}
            </div>
            {unlocked('districts') && (() => {
              const dId = buildingDistrict(b.kind);
              const dSpec = DISTRICTS[dId];
              const dLv = districtLevel(s, dId);
              return (
                <button
                  type="button"
                  className="building-district-strip"
                  onClick={() => {
                    setFocusedDistrict(dId);
                    openWindow('districts');
                  }}
                >
                  <div>
                    <small>{L(`Сектор ${dSpec.code}`, `Sector ${dSpec.code}`)}</small>
                    <strong>
                      {L(dSpec.name.ru, dSpec.name.en)} · {L('Ур.', 'Lv.')} {dLv}/{MAX_DISTRICT_LEVEL}
                    </strong>
                  </div>
                  <ChevronRight size={15} />
                </button>
              );
            })()}
            <details className="building-details"><summary>{L('Об объекте','About this building')}</summary><p>{CATALOG[b.kind].description}</p></details>
            {b.kind==='pump' && <p className="fine-print">{L('Откачивает воду в пределах 6 клеток. Зона отмечена голубой линией; требуется питание.','Drains water within 6 cells. The blue line shows its reach; power is required.')}</p>}
            {b.kind==='seawall' && <p className="fine-print">{L('Защищает берег. Разрывы между секциями пропускают воду.','Protects the coast. Gaps between sections let water through.')}</p>}

            {['statue','quarters','library','hall'].includes(b.kind) && <button className="secondary full" onClick={()=>{setFocusedFollower(null);openWindow('community');}}>{L('Управлять общиной','Manage community')}</button>}
            {b.kind === 'statue' && (
              <div className="statue-capacity">
                <small>Последователи у статуи</small>
                <strong>
                  {sim.current.statueFollowers(b.id).length}/
                  {STATUE_CAPACITY}
                </strong>
                <p>{L('Прогноз за полную ночь служения', 'Full-night worship forecast')}: {sim.current.statueYield(b.id)}</p>
                {sim.current.statueFollowers(b.id).length >=
                  STATUE_CAPACITY && (
                  <>
                    <p>
                      Все места заняты. Для новых последователей нужна ещё
                      одна статуя.
                    </p>
                    <button
                      className="secondary full"
                      onClick={() => chooseTool('statue')}
                    >
                      Построить статую
                    </button>
                  </>
                )}
              </div>
            )}
            {sim.current.status(b) === 'Нужен сотрудник' && (
              <button
                className="secondary full"
                disabled={!unlocked('management') || s.cash < 250 || s.staff >= (sim.current.worldProfile === 'legacy' ? 20 : 80)}
                title={!unlocked('management') ? t(lockedReason(FEATURE_STAGE.management)) : undefined}
                onClick={() => act(() => sim.current.hire())}
              >
                Нанять сотрудника · $250
              </button>
            )}
            {sim.current.status(b) === 'Не хватает мощности' && (
              <button
                className="secondary full"
                onClick={() => chooseTool('generator')}
              >
                Построить энергостанцию
              </button>
            )}
            {sim.current.status(b) === 'Нет свободного прохода к причалу' && <p className="fine-print">{L('Освободите проход по суше от причала к зданию.','Clear a walking route from the pier to the building.')}</p>}
            <div className="detail-grid">
              {CATALOG[b.kind].need && <>
                <div><small>{L('Сейчас внутри','Currently inside')}</small><strong>{sim.current.occupancy(b).inside} / {sim.current.occupancy(b).capacity}</strong></div>
                <div><small>{L('В очереди','Waiting in line')}</small><strong>{sim.current.occupancy(b).queue}</strong></div>
                <div><small>{L('Идут к зданию','On the way')}</small><strong>{sim.current.occupancy(b).arriving}</strong></div>
                <div><small>{L('Дольше всего ждёт','Longest wait')}</small><strong>{Math.floor(sim.current.occupancy(b).longestWait)} {L('с','s')}</strong></div>
              </>}
            </div>
            <details className="building-details"><summary>{L('Финансы и уровень','Finances and level')}</summary><div className="detail-grid">
              <div>
                <small>Выручка с учётом запасов</small>
                <strong>{money(b.earned)}</strong>
              </div>
              <div>
                <small>Обслужено</small>
                <strong>{b.served}</strong>
              </div>
              <div>
                <small>Содержание / день</small>
                <strong>
                  {money(
                    CATALOG[b.kind].upkeep * sim.current.settings.upkeep,
                  )}
                </strong>
              </div>
              <div>
                <small>Уровень</small>
                <strong>{b.level} / 3</strong>
              </div>
            </div></details>
            {CATALOG[b.kind].need && unlocked('management') && (
              <>
                <div className="number-control">
                  <span>Цена услуги</span>
                  <button
                    aria-label="Уменьшить цену"
                    onClick={() =>
                      act(() =>
                        sim.current.setPrice(
                          b.id,
                          Math.max(0, b.price - 1),
                        ),
                      )
                    }
                  >
                    <Minus size={15} />
                  </button>
                  <strong>{money(b.price)}</strong>
                  <button
                    aria-label="Увеличить цену"
                    onClick={() =>
                      act(() =>
                        sim.current.setPrice(
                          b.id,
                          Math.min(100, b.price + 1),
                        ),
                      )
                    }
                  >
                    <Plus size={15} />
                  </button>
                </div>
              </>
            )}
            <div className="building-edit-actions">
              <button className="secondary" onClick={() => {
                const issue=sim.current.relocationIssue(b.id);if(issue){notify(issue,true);return;}
                rotation.current=b.rotation;
                renderer.current?.beginRelocation(b);setTool(b.kind);setSelected(null);setShop(false);
                setReclaiming(false);setWindow(null);
              }}><Hand size={16}/>{L('Перенести', 'Move')}</button>
              <button className="secondary" onClick={() => act(() => {
                const error=sim.current.relocate(b.id,b.x,b.z,(b.rotation+1)%4);
                if(!error) {renderer.current?.sync(s.buildings);renderer.current?.select(b);}
                return error;
              })}><RotateCcw size={16}/>{L('Повернуть', 'Rotate')} 90°</button>
            </div>
            <BuildingChallenge
              sim={sim.current}
              b={b}
              act={act}
              highlight={guide?.target === 'upgrade'}
            />
            {!['house', 'chapel', 'pier'].includes(b.kind) && (
              <button
                className="text-button danger"
                onClick={() => {
                  const err = sim.current.remove(b.id);
                  if (err) notify(err, true);
                  else {
                    renderer.current?.sync(s.buildings);
                    renderer.current?.select();
                    setSelected(null);
                    notify('Объект продан за половину стоимости.');
                  }
                  refresh();
                }}
              >
                <Trash2 size={15} />
                Продать за{' '}
                {money(
                  Math.floor(
                    (b.purchaseCost ?? CATALOG[b.kind].cost) * 0.5,
                  ),
                )}
              </button>
            )}
          </aside>
        )}
        <div className="park-indicators">
          <div>
            <span>Доверие</span>
            <strong>
              {Math.round(s.trust)}
              <small>/100</small>
            </strong>
            <div className="meter">
              <i style={{ width: `${s.trust}%` }} />
            </div>
          </div>
          <div>
            <span>Престиж</span>
            <strong>
              {Math.round(sim.current.prestige())}
              <small>/100</small>
            </strong>
            <div className="meter blue">
              <i style={{ width: `${sim.current.prestige()}%` }} />
            </div>
          </div>
          <button
            disabled={!unlocked('club')}
            onClick={() => openWindow('club')}
          >
            <span>Внимание</span>
            <strong className={s.heat > 50 ? 'negative' : ''}>
              {Math.round(s.heat)}
              <small>/100</small>
            </strong>
            <div className="meter amber">
              <i style={{ width: `${s.heat}%` }} />
            </div>
          </button>
        </div>
        {toast && !menuOpen && (
          <output className={`game-toast ${toast.bad ? 'bad' : ''}`}>
            {toast.bad ? <Eye size={17} /> : <Check size={17} />}
            <span>{toast.text}</span>
            <button
              aria-label="Скрыть уведомление"
              onClick={() => setToast(null)}
            >
              <X size={15} />
            </button>
          </output>
        )}
        {tool && (
          <div className="placement-note">
            <span className="dot" />
            <strong>{CATALOG[tool].name}</strong>
            <span>
              {renderer.current?.movingId !== null && renderer.current?.movingId !== undefined ? L('Перенос без оплаты', 'Move at no cost') : money(sim.current.buildCost(tool))} · {CATALOG[tool].size}×
              {CATALOG[tool].size}
            </span>
            <button onClick={() => {rotation.current=(rotation.current+1)%4;renderer.current?.setPlacementRotation(rotation.current);refresh();}}>
              <RotateCcw size={16}/> {rotation.current*90}° <kbd>R</kbd>
            </button>
            <button
              className="choose-another"
              onClick={() => {
                setShop(true);
                setTool(null);
                renderer.current?.setTool(null);
              }}
            >
              Выбрать другое
            </button>
            {guide?.target === 'cancel-tool' && <button className={guided('cancel-tool', 'secondary')} onClick={()=>{
              setTool(null);setShop(false);setSelected(null);
              renderer.current?.setTool(null);renderer.current?.select();
              requestAnimationFrame(()=>rewardButton.current?.focus({preventScroll:true}));
            }}>{L('Вернуться к заданию', 'Return to assignment')}</button>}
            <button
              aria-label="Отменить строительство"
              onClick={() => {
                setTool(null);
                renderer.current?.setTool(null);
              }}
            >
              <X size={17} />
            </button>
          </div>
        )}
        {shop && (
          <section className="build-shop" aria-label="Магазин построек">
            <div className="shop-top">
              {shopMode === 'category' || !unlocked('districts') ? (
                <Tabs
                  value={category}
                  onValueChange={(v) => setCategory(v as Category)}
                >
                  <TabsList className="category-tabs">
                    {(Object.keys(CATEGORY_NAMES) as Category[]).map((c) => (
                      <TabsTrigger
                        key={c}
                        value={c}
                        disabled={
                          !Object.values(CATALOG).some(
                            (d) =>
                              d.category === c &&
                              d.cost > 0 &&
                              buildingUnlocked(s, d.id),
                          )
                        }
                      >
                        {CATEGORY_NAMES[c]}
                      </TabsTrigger>
                    ))}
                  </TabsList>
                </Tabs>
              ) : (
                <Tabs
                  value={shopDistrict}
                  onValueChange={(v) => setShopDistrict(v as DistrictId)}
                >
                  <TabsList className="category-tabs">
                    {DISTRICT_IDS.map((id) => {
                      const d = DISTRICTS[id];
                      const lv = districtLevel(s, id);
                      return (
                        <TabsTrigger
                          key={id}
                          value={id}
                          disabled={
                            !d.kinds.some(
                              (k) =>
                                CATALOG[k].cost > 0 &&
                                k !== 'path' &&
                                k !== 'corridor' &&
                                buildingUnlocked(s, k),
                            )
                          }
                        >
                          {d.code}. {L(d.shortTag.ru, d.shortTag.en)} · {lv}
                        </TabsTrigger>
                      );
                    })}
                  </TabsList>
                </Tabs>
              )}
              {unlocked('districts') && (
                <button
                  type="button"
                  className="shop-mode-toggle"
                  onClick={() =>
                    setShopMode((m) => (m === 'category' ? 'district' : 'category'))
                  }
                >
                  {shopMode === 'category'
                    ? L('По районам', 'By district')
                    : L('По категориям', 'By category')}
                </button>
              )}
              <button
                className="shop-close"
                aria-label="Закрыть магазин"
                onClick={() => {
                  setShop(false);
                  setTool(null);
                  renderer.current?.setTool(null);
                }}
              >
                <X size={17} />
              </button>
            </div>
            {s.buildings.length >= buildingLimit(sim.current.worldProfile) && <output className="build-limit-note">{L('Достигнут предел построек. Продайте ненужный объект, чтобы освободить место.', 'Building limit reached. Sell an unused structure to make room.')}</output>}
            <div className="catalog-scroll">
              {Object.values(CATALOG)
                .filter((d) =>
                  d.cost > 0 &&
                  d.id !== 'path' &&
                  d.id !== 'corridor' &&
                  (shopMode === 'category' || !unlocked('districts')
                    ? d.category === category
                    : buildingDistrict(d.id) === shopDistrict),
                )
                .flatMap(d=>(d.id==='statue'?(['cthulhu','moloch','dagon'] as const):[undefined]).map(god=>({...d,god})))
                .map((d) => {
                  const dist = DISTRICTS[buildingDistrict(d.id)];
                  return (
                    <button
                      key={d.id+(d.god??'')}
                      className={guided(
                        `item-${d.id}`,
                        `catalog-item ${tool === d.id ? 'chosen' : ''}`,
                      )}
                      disabled={!buildingUnlocked(s, d.id) || s.buildings.length >= buildingLimit(sim.current.worldProfile)}
                      onClick={() => {if(d.god)statueGod.current=d.god;chooseTool(d.id);}}
                      title={
                        buildingUnlocked(s, d.id)
                          ? `${d.description} Содержание: ${money(d.upkeep)} в день.`
                          : lockedReason(BUILDING_STAGE[d.id])
                      }
                    >
                      <span
                        className="catalog-visual"
                        style={
                          {
                            '--asset-color': d.color,
                          } as React.CSSProperties
                        }
                      >
                        <BuildingArt kind={d.id} god={d.god} />
                        {!buildingUnlocked(s, d.id) && (
                          <LockKeyhole className="catalog-lock" size={22} />
                        )}
                        {d.layer === 'underground' && (
                          <ArrowDown
                            className="underground-badge"
                            size={13}
                          />
                        )}
                        {unlocked('districts') && (
                          <span className="catalog-district-tag">
                            {L(dist.shortTag.ru, dist.shortTag.en)}
                          </span>
                        )}
                      </span>
                      <strong>{d.god ? L({cthulhu:'Ктулху',moloch:'Молох',dagon:'Дагон'}[d.god],{cthulhu:'Cthulhu',moloch:'Moloch',dagon:'Dagon'}[d.god]) : d.name}</strong>
                      <small>
                        {buildingUnlocked(s, d.id)
                          ? `${money(sim.current.buildCost(d.id))}${d.essenceCost ? ` · ${d.essenceCost} ◇` : ''}`
                          : `Задание ${BUILDING_STAGE[d.id] + 1}`}
                      </small>
                    </button>
                  );
                })}
            </div>
            <div className="shop-hint">
              <Hand size={13} />
              {tool === 'path'
                ? L('Shift + ЛКМ — рисовать дорожку; ЛКМ — перемещать камеру.', 'Shift + left drag paints paths; left drag pans the camera.')
                : 'Выберите объект, затем свободную клетку острова.'}
              <span>Зелёный — можно строить</span>
            </div>
          </section>
        )}
        <div className="camera-tools">
          <button
            title="Приблизить"
            aria-label="Приблизить"
            onClick={() => {
              if (renderer.current)
                renderer.current.camera.radius = Math.max(
                  24,
                  renderer.current.camera.radius * 0.82,
                );
            }}
          >
            <Plus />
          </button>
          <button
            title="Отдалить"
            aria-label="Отдалить"
            onClick={() => {
              if (renderer.current)
                renderer.current.camera.radius = Math.min(
                  125,
                  renderer.current.camera.radius * 1.2,
                );
            }}
          >
            <Minus />
          </button>
          <button
            title="Повернуть остров"
            aria-label="Повернуть остров"
            onClick={() => {
              if (renderer.current)
                renderer.current.camera.alpha += Math.PI / 4;
            }}
          >
            <RotateCcw />
          </button>
          <button
            title="Общий вид"
            aria-label="Общий вид"
            onClick={() => {
              renderer.current?.resetView();
            }}
          >
            <Compass />
          </button>
        </div>
        <footer className="bottom-hud">
          <Tabs
            value={layer}
            onValueChange={(v) => changeLayer(v as Layer)}
          >
            <TabsList className="layer-tabs">
              <TabsTrigger value="surface">
                <Leaf size={16} />
                Поверхность
              </TabsTrigger>
              <TabsTrigger
                value="underground"
                disabled={!unlocked('underground')}
                title={
                  !unlocked('underground') ? lockedReason(5) : undefined
                }
              >
                <Layers size={16} />
                Подземелье
              </TabsTrigger>
            </TabsList>
          </Tabs>
          <div
            className={`open-park ${parkStatus === 'open' ? 'is-open' : ''}`}
            aria-label={L('Приём гостей', 'Guest admissions')}
            title={L('Автоматический режим: 08:00–20:00. Нужен работающий причал; во время эвакуации приём приостановлен.', 'Automatic schedule: 08:00–20:00. Requires an operating pier; admissions pause during evacuation.')}
          >
            <span className="dot" />
            {parkStatus === 'open' ? L('Парк открыт · до 20:00', 'Park open · until 20:00')
              : parkStatus === 'night' ? L('Ночь · откроемся в 08:00', 'Night · opens at 08:00')
              : parkStatus === 'evacuating' ? L('Эвакуация · приём остановлен', 'Evacuation · admissions paused')
              : parkStatus === 'pier' ? L('Нужен работающий причал', 'Operating pier required')
              : L('Подготовка к открытию', 'Preparing to open')}
          </div>
          <div className="time-controls">
            <button
              className={!speed.current ? 'active' : ''}
              aria-label="Пауза"
              onClick={() => {
                speed.current = 0;
                refresh();
              }}
            >
              <Pause size={15} />
            </button>
            {[1, 2, 4].map((v) => (
              <button
                key={v}
                className={guided(
                  v === 4 ? 'speed' : '',
                  speed.current === v ? 'active' : '',
                )}
                aria-label={`Скорость ${v}`}
                onClick={() => {
                  speed.current = v;
                  refresh();
                }}
              >
                {v === 1 ? <Play size={15} /> : <>{v}×</>}
              </button>
            ))}
          </div>
          <div
            className="day-progress"
            title={L("Сутки: 5 минут при скорости ×1. Парк: 08:00–20:00.","Full day: 5 minutes at ×1. Park: 08:00–20:00.")}
          >
            <i
              style={{
                width: `${(((s.tick / 10) % DAY_SECONDS) / DAY_SECONDS) * 100}%`,
              }}
            />
          </div>
          <span className="save-status">
            {saving
              ? 'Сохраняем…'
              : backupFailed
                ? L('Остров сохранён · резервная копия не создана', 'Island saved · backup failed')
                : saved
                ? `Сохранено ${saved}`
                : 'ПРОТОТИП 0.1'}
          </span>
        </footer>
        <Dialog
          open={!!windowName}
          onOpenChange={(open) => {
            if(!open){if(s.mini)finishOperation(true);setWindow(null);}
          }}
        >
          <DialogContent
            data-practice={windowName === 'club' ? s.mini?.mode ?? miniMode : undefined}
            className={`game-dialog ${['club','community','districts'].includes(windowName??'') ? 'wide-dialog' : ''} ${windowName==='territory'&&layer==='surface'?'territory-dialog':''}`}
          >
            <DialogHeader>
              <DialogTitle>
                {
                  (
                    {
                      budget: 'Экономика острова',
                      club: 'По ту сторону фасада',
                      vip: 'Гости особого значения',
                      territory: 'Больше места для амбиций',
                      save: 'Ваш остров',
                      graphics: L('Настройки графики', 'Graphics settings'),
                      sound: L('Звук', 'Sound'),
                      buildings: L('Постройки острова', 'Island buildings'),
                      districts: L('Специализация районов', 'Specialized districts'),
                      community: L('Община ордена', 'Order community'),
                      news: 'Важное сообщение от фонда',
                      help: 'Как управлять островом',
                    } as Record<string, string>
                  )[windowName ?? '']
                }
              </DialogTitle>
              <DialogDescription>
                {windowName === 'districts'
                  ? L(
                      'Пять секторов курорта. Повышение уровня усиливает все объекты выбранного направления.',
                      'Five resort sectors. Raising a level strengthens every facility in that sector.',
                    )
                  : windowName === 'sound' ? L('Музыка и звуки вашего острова.', 'Music and sounds of your island.') : windowName === 'community' ? L('Распорядок, роли и знания вашей общины.', 'The schedule, roles and knowledge of your community.') : windowName === 'buildings' ? L('Очереди, простой и повреждения — с переходом к нужному объекту.', 'Queues, closures and damage, with a shortcut to each building.') : windowName === 'graphics'
                  ? L('Настройте изображение под свой компьютер.', 'Adjust the picture for your computer.')
                  : windowName === 'club'
                  ? 'Тайные программы, внимание прессы и открытые дела.'
                  : windowName === 'budget'
                    ? 'Каждый доход и расход связан с действиями на острове.'
                    : windowName === 'vip'
                      ? 'Подготовьте отдых, выполните контракт и получите поддержку.'
                      : windowName === 'territory'
                        ? 'Новые участки открывают пространство для строительства.'
                        : windowName === 'save'
                          ? 'Сохранения хранятся на этом устройстве. Файл можно перенести на другой компьютер.'
                          : windowName === 'news'
                            ? 'Глава II. Управление островом переходит к вам.'
                            : windowName === 'help'
                              ? 'Короткие правила первого прототипа.'
                              : ''}
              </DialogDescription>
            </DialogHeader>
            {windowName === 'community' && <OrderCommunity key={focusedFollower??'all'} sim={sim.current} act={act} focusId={focusedFollower} onBuild={kind=>{changeLayer('underground');chooseTool(kind);setWindow(null);}} onLocate={focusBuilding}/>}
            {windowName === 'districts' && <DistrictsPanel key={focusedDistrict} sim={sim.current} act={act} initialDistrict={focusedDistrict} onLocate={focusBuilding} onBuild={kind=>{chooseTool(kind);}}/>}
            {windowName === 'buildings' && <BuildingDirectory sim={sim.current} onSelect={focusBuilding}/>}
            {windowName === 'graphics' && <GraphicsSettings value={graphics} onChange={changeGraphics} storageError={graphicsStorageError}/>}
            {windowName === 'sound' && <SoundSettings {...sound}/>}
            {windowName === 'budget' && (
              <>
                {(s.cash<0 || s.bankruptDays>0) && <div className="finance-warning-detail" aria-live="polite"><strong>{L('Кассовый разрыв','Cash shortfall')}</strong><p>{L('Если три дня подряд заканчиваются с кассой ниже −$3 000, работа острова останавливается. Унаследованный долг считается отдельно.', 'Operations stop if cash closes below −$3,000 for three consecutive days. Inherited debt is counted separately.')}</p><p>{L('Дней ниже порога','Days below the threshold')}: {s.bankruptDays}/3. {s.bailout?L('Поддержка уже использована. Можно загрузить более раннее сохранение через главное меню.', 'Emergency support has already been used. You can load an earlier save from the main menu.'):L('Ниже доступна однократная поддержка. Перед дальнейшим строительством проверьте расходы и простаивающие заведения.', 'One-time emergency support is available below. Check expenses and idle facilities before building further.')}</p></div>}
                <RecoveryPanel sim={sim.current} act={act}/>
                <div className="report-summary">
                  <div>
                    <small>Всего выручки</small>
                    <strong>{money(s.revenue)}</strong>
                  </div>
                  <div>
                    <small>Операционные расходы</small>
                    <strong>{money(s.operatingCosts)}</strong>
                  </div>
                  <div>
                    <small>Результат операций</small>
                    <strong
                      className={
                        s.revenue - s.operatingCosts >= 0
                          ? 'positive'
                          : 'negative'
                      }
                    >
                      {money(s.revenue - s.operatingCosts)}
                    </strong>
                  </div>
                </div>
                <div className="number-control">
                  <span>Входной билет</span>
                  <button
                    aria-label="Уменьшить цену билета"
                    onClick={() => {
                      s.ticket = Math.max(0, s.ticket - 1);
                      refresh();
                    }}
                  >
                    <Minus size={15} />
                  </button>
                  <strong>{money(s.ticket)}</strong>
                  <button
                    aria-label="Увеличить цену билета"
                    onClick={() => {
                      s.ticket = Math.min(60, s.ticket + 1);
                      refresh();
                    }}
                  >
                    <Plus size={15} />
                  </button>
                </div>
                {s.challenge.campaign.phase !== 'prologue' && <p className="fine-print" data-testid="admission-value">
                  {L('Работает видов досуга', 'Working activity types')}: {resortOffer(sim.current).variety}.{' '}
                  {L('Ориентир для входного билета', 'Admission price guide')}: {money(resortOffer(sim.current).fairTicket)}.{' '}
                  {L('Спрос с учётом цены', 'Demand adjusted for price')}: ×{admissionValue(sim.current).toFixed(2)}.{' '}
                  {L('Завышенная цена сокращает поток. Кафе и удобства поддерживают отдых; для хороших отзывов нужны разные развлечения, которые гость действительно посетил.', 'Overpricing reduces arrivals. Food and amenities support a visit; good reviews require varied activities the guest actually tried.')}
                </p>}
                <div className="utility-row">
                  <span>
                    <Zap size={16} />
                    {power.used} / {power.capacity} мощности
                  </span>
                  <span>
                    <Users size={16} />
                    {s.staff} сотрудников
                  </span>
                  <button
                    className={guided('hire', 'secondary')}
                    disabled={!unlocked('management') || s.cash < 250 || s.staff >= (sim.current.worldProfile === 'legacy' ? 20 : 80)}
                    onClick={() => act(() => sim.current.hire())}
                  >
                    Нанять · $250
                  </button>
                </div>
                <p className="fine-print">
                  Ожидаемые ежедневные выплаты:{' '}
                  {money(
                    (s.buildings.reduce(
                      (n, v) => n + CATALOG[v.kind].upkeep,
                      0,
                    ) +
                      s.staff *
                        (sim.current.operational('staff') ? 30 : 40)) *
                      sim.current.settings.upkeep,
                  )}
                  . Настроение гостей: {average}/100.
                </p>
                <div className="ledger-list">
                  {s.ledger.length ? (
                    s.ledger.slice(0, 18).map((l, i) => (
                      <div key={i}>
                        <span>{l.label}</span>
                        <strong className={l.amount >= 0 ? 'positive' : ''}>
                          {l.amount > 0 ? '+' : ''}
                          {money(l.amount)}
                        </strong>
                      </div>
                    ))
                  ) : (
                    <p>Здесь появятся первые покупки, билеты и расходы.</p>
                  )}
                </div>
                {s.cash < 1000 && !s.bailout && (
                  <button
                    className="secondary"
                    onClick={() => act(() => sim.current.rescue())}
                    disabled={['rebuild','endless'].includes(s.challenge.campaign.phase) && s.cash >= 0}
                  >
                    {['rebuild','endless'].includes(s.challenge.campaign.phase)
                      ? L('Экстренный заём · $6 000 к кассе и долгу · внимание +15 · доступен при кассе ниже нуля', 'Emergency loan · adds $6,000 to cash and debt · attention +15 · available when cash is below zero')
                      : 'Заём покровителя · $6 000 · внимание +15'}
                  </button>
                )}
              </>
            )}
            {windowName === 'vip' && (
              <>
                <div className="influence-line">
                  <Star size={17} />
                  Влияние: {s.influence} · Мест в совете: 2
                </div>
                <div className="airport-requirement">
                  <strong>
                    {sim.current.operational('airport')
                      ? 'Аэропорт готов к приёму VIP'
                      : 'Для приглашений нужен работающий аэропорт'}
                  </strong>
                  <p>
                    Площадка 3×3 · $4 200 · свободный проход и 4 единицы мощности.
                    Самолёт прибывает за 16 секунд, затем начинается визит
                    на 45 секунд.
                  </p>
                  {!sim.current.operational('airport') && (
                    <button
                      className="secondary"
                      onClick={() =>
                        chooseTool(
                          !airport
                            ? 'airport'
                            : airportNeedsPower
                              ? 'generator'
                              : 'airport',
                        )
                      }
                    >
                      {!airport
                        ? 'Построить аэропорт'
                        : airportNeedsPower
                          ? 'Добавить энергостанцию'
                          : L('Проверить площадку аэропорта','Check airport site')}
                    </button>
                  )}
                </div>
                {(
                  [
                    {
                      id: 'singer',
                      name: 'Лана Вейл',
                      role: 'Поп-звезда',
                      text: 'Аэропорт, бунгало, действующая карусель и доверие не ниже 50.',
                      bonus: 'Бонус: +12 престижа, больше спроса.',
                    },
                    {
                      id: 'chef',
                      name: 'Марк Соль',
                      role: 'Шеф-повар',
                      text: 'Аэропорт, бунгало, действующее кафе, вода и доверие не ниже 50.',
                      bonus:
                        'Бонус: +12 престижа и лучшее настроение гостей.',
                    },
                  ] as const
                ).map((v) => {
                  const state = s.vip.find((x) => x.id === v.id);
                  const issue = sim.current.vipIssue(v.id);
                  const flight = s.transport.flights.find(
                    (f) => f.vipId === v.id && !f.landed,
                  );
                  return (
                    <article key={v.id} className="vip-card">
                      <div className="vip-initials">
                        {t(v.name)
                          .split(' ')
                          .map((x) => x[0])
                          .join('')}
                      </div>
                      <div>
                        <small>{v.role}</small>
                        <h3
                          data-localize={
                            state?.orderName ? 'off' : undefined
                          }
                        >
                          {state?.orderName || v.name}
                        </h3>
                        {state?.status === 'member' && (
                          <button
                            className="text-button"
                            onClick={() => {
                              setWindow(null);
                              changeLayer('underground');
                              setSelectedVIP(v.id);
                              setOrderName(state.orderName ?? '');
                              const hall = s.buildings.find(
                                (b) => b.kind === 'hall',
                              );
                              if (hall)
                                renderer.current?.focus(
                                  hall.x + 1,
                                  hall.z + 1,
                                );
                            }}
                          >
                            Участник ордена
                          </button>
                        )}
                        <p>{v.text}</p>
                        <p className="positive">{v.bonus}</p>
                        {state?.status === 'member' ? (
                          <span className="member-label">
                            <Check size={15} />В совете клуба
                          </span>
                        ) : state?.status === 'flying' ? (
                          <span className="fine-print">
                            Самолёт в пути · до прибытия{' '}
                            {Math.max(
                              0,
                              Math.ceil(
                                FLIGHT_LANDING - (flight?.elapsed ?? 0),
                              ),
                            )}{' '}
                            сек.
                          </span>
                        ) : state?.status === 'invited' ? (
                          <span className="fine-print">
                            Оценка визита через {Math.ceil(state.remaining)}{' '}
                            сек.
                          </span>
                        ) : (
                          <button
                            className={guided(
                              `invite-${v.id}`,
                              'secondary',
                            )}
                            disabled={!!issue}
                            title={issue ?? undefined}
                            onClick={() =>
                              act(() => sim.current.invite(v.id))
                            }
                          >
                            Пригласить · $900 + 5 влияния
                          </button>
                        )}
                        {issue && (!state || state.status === 'failed') && (
                          <p className="fine-print">{issue}</p>
                        )}
                      </div>
                    </article>
                  );
                })}
              </>
            )}
            {windowName==='help' && <button className="secondary" onClick={()=>setWindow('sound')}>{L('Настройки звука','Sound settings')}</button>}
            {windowName==='help' && s.ghost && <button className="secondary" onClick={()=>act(()=>{s.challenge.campaign.commentsMuted=!s.challenge.campaign.commentsMuted;})}>{s.challenge.campaign.commentsMuted?L('Включить комментарии привида','Enable ghost comments'):L('Отключить комментарии привида','Mute ghost comments')}</button>}
            {windowName === 'territory' && <TerritoryPanel sim={sim.current} act={act} layer={layer} onMap={startReclamation} onRoom={chooseRoom} />}
            {windowName === 'club' && s.mini?.puzzle && <RitualPuzzle mode={s.mini.mode} p={s.mini.puzzle} onMove={i=>act(()=>{const moved=sim.current.rotateRune(i);if(moved)actionSound('stone');return moved;})} onFinish={()=>finishOperation()} onCancel={()=>finishOperation(true)}/> }
            {windowName === 'club' && s.mini && !s.mini.puzzle && (
              <div className="mini-game">
                <div className="mini-top">
                  <span>{s.mini.targetName}</span>
                  <strong>Ходов: {s.mini.moves}</strong>
                </div>
                <p>
                  Нажимайте на нижние символы, чтобы повторить образец. Для
                  успеха нужны хотя бы три совпадения и нестабильность ниже
                  60.
                </p>
                <div className="rune-targets">
                  {s.mini.pattern.map((n, i) => (
                    <span key={i}><RitualSeal index={n} /></span>
                  ))}
                </div>
                <div className="rune-buttons">
                  {s.mini.symbols.map((n, i) => (
                    <button
                      aria-label={`Изменить символ ${i + 1}`}
                      className={n === s.mini!.pattern[i] ? 'matched' : ''}
                      disabled={s.mini!.moves === 0}
                      key={i}
                      onClick={() => act(() => sim.current.rotateRune(i))}
                    >
                      <RitualSeal index={n} />
                    </button>
                  ))}
                </div>
                <div className="instability">
                  <span>Нестабильность</span>
                  <strong>{s.mini.instability}/60</strong>
                </div>
                <Progress
                  value={Math.min(100, (s.mini.instability / 60) * 100)}
                  className="risk-progress"
                />
                <div className="mini-actions">
                  <button
                    className="secondary"
                    disabled={s.mini.boosted || !s.mini.moves}
                    onClick={() => act(() => sim.current.boost())}
                  >
                    Усилить: +40% ресурса · риск +30 · 1 ход
                  </button>
                  <button
                    className="primary"
                    onClick={() => finishOperation()}
                  >
                    Завершить программу
                  </button>
                </div>
                <button
                  className="text-button"
                  onClick={() => finishOperation(true)}
                >
                  Прервать · подготовка не возвращается
                </button>
              </div>
            )}
            {windowName === 'club' && !s.mini && (
              <>
                <div className="club-resources">
                  <div>
                    <Sparkles />
                    <small>Адренохром</small>
                    <strong>{s.essence}</strong>
                  </div>
                  <div>
                    <Eye />
                    <small>Внимание</small>
                    <strong>{Math.round(s.heat)}/100</strong>
                  </div>
                  <div>
                    <Briefcase />
                    <small>Открытые дела</small>
                    <strong>{s.incidents.length}</strong>
                  </div>
                </div>
                <PracticeSelector
                  mode={miniMode}
                  onSelect={setMiniMode}
                  lesson={nightLesson}
                  onRead={mode => {
                    if (!readNightPractice(sim.current, mode)) return;
                    if (mode === 'portal') setMiniMode('mirror');
                    else setWindow(null);
                    refresh();
                  }}
                  hasHall={unlocked('underground') && sim.current.operational('hall')}
                />
                {!nightLesson && <>
                {miniMode !== 'ceremony' && isParkDaytime(s.tick) && <div className="night-program-note">
                  <strong>{L('Ночные практики: 20:00–08:00','Night practices: 20:00–08:00')}</strong>
                  <p>{L('После 20:00 до трёх гостей останутся у молельни автоматически. При желании выберите конкретных посетителей заранее днём (до шести) или вызовите гостя в клуб ночью.', 'After 20:00, up to three guests stay by the chapel automatically. You can also invite specific visitors in advance during the day (up to six), or summon a guest in the club at night.')}</p>
                  <button className="secondary" onClick={()=>{speed.current=4;setWindow(null);refresh();}}>{L('Вернуться на остров · скорость ×4','Return to island · speed ×4')}</button>
                </div>}
                {miniMode !== 'ceremony' && (
                  <div className="adult-target">
                    <Users size={18} />
                    <span>
                      {programGuests.length
                        ? `${programGuests[targetIndex % programGuests.length].name}, ${programGuests[targetIndex % programGuests.length].age} лет`
                        : isRitualNight(s.tick)
                          ? L('У молельни пока никого нет', 'No evening guests at the chapel yet')
                          : 'На острове нет посетителей'}
                    </span>
                    {programGuests.length > 1 && (
                      <button
                        className="text-button"
                        onClick={() => setTargetIndex((v) => v + 1)}
                      >
                        Следующий <ArrowRight size={14} />
                      </button>
                    )}
                  </div>
                )}
                {miniMode!=='ceremony' && isParkDaytime(s.tick) && programGuests.length>0 && <div className="night-invitation">
                  <span>
                    {programGuests[targetIndex%programGuests.length].nightGuest
                      ? L(`Гость приглашён на вечер (${eveningGuestCount}/6)`, `Guest invited for the evening (${eveningGuestCount}/6)`)
                      : L(`Обычный дневной посетитель · приглашено ${eveningGuestCount}/6`, `Regular day visitor · invited ${eveningGuestCount}/6`)}
                  </span>
                  <button className="secondary" disabled={!isParkDaytime(s.tick)} onClick={()=>act(()=>sim.current.reserveNightGuest(programGuests[targetIndex%programGuests.length].id))}>
                    {programGuests[targetIndex%programGuests.length].nightGuest?L('Отменить приглашение','Cancel invitation'):L('Пригласить на вечер','Invite for the evening')}
                  </button>
                </div>}
                {miniMode!=='ceremony' && isRitualNight(s.tick) && sim.current.operational('hall') && eveningGuestCount < 6 && <div className="night-invitation">
                  <span>
                    {eveningGuestCount > 0
                      ? L(`Гостей на вечерней программе: ${eveningGuestCount}/6`, `Evening programme guests: ${eveningGuestCount}/6`)
                      : L('Вызовите гостя на закрытый вечерний приём', 'Invite a guest to the private evening reception')}
                  </span>
                  <button
                    className="secondary"
                    disabled={s.challenge.evacuating || !sim.current.operational('pier')}
                    onClick={() => act(() => sim.current.summonNightGuest())}
                  >
                    {L('Пригласить гостя в клуб', 'Invite guest to club')}
                  </button>
                </div>}
                <button
                  className={guided('program', 'primary full')}
                  disabled={
                    day === s.lastOperationDay ||
                    s.cash < 120 ||
                    !sim.current.operational('chapel') ||
                    (miniMode!=='ceremony' && (!isRitualNight(s.tick)||!programGuests.length)) ||
                    (miniMode !== 'ceremony' &&
                      !sim.current.availableStatue())
                  }
                  onClick={startOperation}
                >
                  {day === s.lastOperationDay
                    ? 'Следующая программа — завтра'
                    : 'Подготовить программу · $120'}
                </button>
                {day === s.lastOperationDay ? (
                  <p className="fine-print">
                    {L('Служителям нужен отдых. Следующая программа откроется в 08:00.', 'The attendants need rest. The next programme opens at 08:00.')}
                  </p>
                ) : s.cash < 120 ? (
                  <p className="fine-print">{L('Для подготовки нужно $120.', '$120 is required for preparation.')}</p>
                ) : !sim.current.operational('chapel') ? (
                  <p className="fine-print">{L('Обеспечьте свободный проход к молельне.', 'Ensure clear access to the chapel.')}</p>
                ) : miniMode !== 'ceremony' && isRitualNight(s.tick) && !programGuests.length ? (
                  <p className="fine-print">{L('Пригласите гостя в клуб кнопкой выше, чтобы начать практику.', 'Invite a guest to the club above to begin the practice.')}</p>
                ) : null}
                {unlocked('underground') && (
                  <div className="statue-capacity">
                    <small>Последователи ордена</small>
                    <strong>
                      {s.order.followers.length}/
                      {s.buildings.filter((b) => b.kind === 'statue')
                        .length * STATUE_CAPACITY}
                    </strong>
                    <p>
                      {L('Прогноз за полную ночь служения', 'Full-night worship forecast')}:{' '}
                      {s.buildings
                        .filter((b) => b.kind === 'statue')
                        .reduce(
                          (n, b) => n + sim.current.statueYield(b.id),
                          0,
                        )}
                    </p>
                    {s.order.freeStatues > 0 && (
                      <p>Первая статуя — бесплатно.</p>
                    )}
                    {!sim.current.availableStatue() && (
                      <button
                        className="secondary full"
                        onClick={() => chooseTool('statue')}
                      >
                        Построить статую
                      </button>
                    )}
                  </div>
                )}
                <p className="fine-print">
                  {L('Повороты и сдвиги чередуются. Число ходов зависит от перемешивания; запас ошибок — от сложности.','Rotation and sliding alternate. The move budget follows the scramble; difficulty sets the allowance for mistakes.')}
                  {' '}{s.challenge.campaign.phase==='prologue'
                    ? L('Учебную попытку можно отменить и повторить без расходов.','Practice attempts can be cancelled and retried at no cost.')
                    : L('При отмене $120 за подготовку не возвращаются, следующая попытка — завтра.','Cancelling spends the $120 preparation fee; the next attempt is tomorrow.')}
                </p>
                <div className="cases-heading">
                  <h3>Открытые дела</h3>
                  <button
                    className={guided('festival', 'text-button')}
                    disabled={
                      !unlocked('festival') || s.lastFestivalDay === day
                    }
                    onClick={() => act(() => sim.current.festival())}
                  >
                    <Megaphone size={15} />
                    Открытый день · $450 · доверие +8
                  </button>
                </div>
                {s.incidents.length ? (
                  s.incidents.map((c) => (
                    <article className="case-card" key={c.id}>
                      <div>
                        <strong>{c.title}</strong>
                        <small>
                          День {c.day} · жетонов улик: {c.evidence}
                        </small>
                      </div>
                      <div className="case-actions">
                        <button
                          className={guided('incident', 'secondary')}
                          onClick={() =>
                            act(() =>
                              sim.current.resolveIncident(c.id, 'audit'),
                            )
                          }
                        >
                          Урегулировать · $700
                        </button>
                        <button
                          className="secondary"
                          title="Артефакт поглощает улики. Внимание +5."
                          disabled={!unlocked('archive')}
                          onClick={() =>
                            act(() =>
                              sim.current.resolveIncident(c.id, 'archive'),
                            )
                          }
                        >
                          Архив забвения · 20 ◇
                        </button>
                        <button
                          className="secondary"
                          title="Сделка с таблоидом: 65% успеха; иначе внимание +15 и дело остаётся."
                          disabled={!unlocked('bribe')}
                          onClick={() =>
                            act(() =>
                              sim.current.resolveIncident(c.id, 'bribe'),
                            )
                          }
                        >
                          Подкуп таблоида · $900
                        </button>
                      </div>
                    </article>
                  ))
                ) : (
                  <div className="empty-cases">
                    <ShieldCheck size={24} />
                    <span>
                      Открытых дел нет. Пока всё выглядит безупречно.
                    </span>
                  </div>
                )}
                </>}
              </>
            )}
            {windowName === 'news' && (
              <div className="news-letter">
                <span className="eyebrow">ВНЕОЧЕРЕДНОЕ ПИСЬМО</span>
                <h3>
                  Владелец умер.
                  <br />
                  Рабочие вопросы остаются.
                </h3>
                <p>
                  После смерти миллиардера история острова попала в газеты.
                  Фонд передаёт вам управление и требует восстановить
                  доверие: теперь здесь должен быть курорт для всей семьи.
                </p>
                <p>
                  Внизу письма появляется знакомая подпись: «Не торопитесь с
                  новым кабинетом. Я продолжу давать поручения».
                </p>
                <div className="news-consequences">
                  <span>Доверие −24</span>
                  <span>Внимание +25</span>
                  <span>Новое дело</span>
                </div>
                <button
                  className="primary full"
                  onClick={() => {
                    sim.current.claimMission();
                    setWindow(null);
                    refresh();
                  }}
                >
                  Принять управление
                </button>
              </div>
            )}
            {windowName === 'save' && (
              <>
                <button className="secondary" onClick={() => setWindow('graphics')}>{L('Настройки графики', 'Graphics settings')}</button>
                <button className="secondary" onClick={() => setWindow('sound')}>{L('Звук', 'Sound')}</button>
                <div className="save-actions">
                  <button
                    className="primary"
                    onClick={() => void save()}
                    disabled={saving}
                  >
                    <Save size={18} />
                    Сохранить остров
                  </button>
                  <button className="secondary" onClick={exportSave}>
                    <Download size={18} />
                    Экспорт файла
                  </button>
                  <button
                    className="secondary"
                    onClick={() => importInput.current?.click()}
                  >
                    <Upload size={18} />
                    Импорт файла
                  </button>
                </div>
                <p className="fine-print">
                  {L('Игра сохраняется каждые 20 секунд, при выходе в меню, обновлении и закрытии вкладки. При сворачивании ставится на паузу.', 'The game saves every 20 seconds, when returning to the menu, reloading and closing the tab. Switching away pauses play.')}
                </p>
                <p>Сложность острова: {DIFFICULTIES[s.difficulty].name}</p>
                <button className="secondary full" onClick={showMenu}>
                  Главное меню и сохранения
                </button>
              </>
            )}
            {windowName === 'help' && (
              <div className="help-content">
                <p>{L('Перетягивайте остров левой кнопкой мыши. Короткий клик выбирает или строит. Правая кнопка вращает камеру на 360°, средняя тоже перемещает, колесо меняет масштаб.', 'Drag with the left mouse button to pan. A short click selects or builds. Right drag orbits through 360°, middle drag also pans, and the wheel zooms.')}</p>
                <p>
                  <strong>Начало.</strong> {L('Поставьте причал у берега. Гости свободно идут по суше к заведениям: оставляйте проходы между зданиями. Дороги не требуются.','Place a pier on the coast. Guests walk freely over land to facilities: leave gaps between buildings. Roads are not required.')}
                </p>
                <p>
                  <strong>{L('Проходы.','Access.')}</strong> {L('Гости обходят постройки, ограждённый вход и затопленную землю. Под землёй помещениям нужен действующий вход.','Guests walk around buildings, the fenced entrance and flooded land. Underground facilities need an operating entrance.')}
                </p>
                <p>{L('Чтобы изменить планировку, выберите постройку и нажмите «Перенести». Клик по новому месту подтверждает перенос, Esc отменяет. Кнопка поворота в карточке разворачивает здание на месте.', 'To change the layout, select a building and choose Move. Click a new location to confirm, or press Esc to cancel. The rotation button on its card turns the building in place.')}</p>
                <p>
                  <strong>Камера.</strong> {L('Левая или средняя кнопка — перемещение, правая — вращение, колесо — масштаб. R поворачивает постройку, Esc отменяет инструмент, пробел ставит паузу.', 'Left or middle drag pans, right drag orbits, and the wheel zooms. R rotates buildings, Esc cancels the tool, and Space pauses.')}
                </p>
                <p>
                  <strong>Экономика.</strong> Выберите здание, чтобы увидеть
                  причину простоя и изменить цену. Кнопка бюджета показывает
                  персонал, мощность и журнал платежей.
                </p>
                <p>
                  <strong>Подземелье.</strong> {L('Постройте укрытый вход и спуститесь. Выберите свободную площадку для зала и статуи. В отдельных комнатах оставляйте свободным подъёмник.', 'Build a hidden entrance and go underground. Choose open sites for a hall and a statue. Leave the lift clear in each additional chamber.')}
                </p>
                <p>
                  <strong>Прототип.</strong> Полные сутки — пять минут; парк открыт с 08:00 до 20:00. Все
                  индивидуальные посетители взрослые. После последнего
                  задания можно свободно продолжать развитие.
                </p>
              </div>
            )}
          </DialogContent>
        </Dialog>
        {!menuOpen && !ready && (
          <div className="loading-screen">
            <Trees size={36} />
            <strong>{error || 'Открываем остров…'}</strong>
            {error && (
              <button className="primary" onClick={() => location.reload()}>
                Попробовать снова
              </button>
            )}
          </div>
        )}
      </div>
    </main>,
  );
}
