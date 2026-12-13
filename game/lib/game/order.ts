export const STATUE_CAPACITY = 9;
export const FOLLOWER_DAILY_YIELD = 2;
export function validOrderName(name: unknown): name is string {
  if (typeof name !== 'string' || !name.trim() || name.length > 32)
    return false;
  for (let i = 0; i < name.length; i++) {
    const code = name.charCodeAt(i);
    if (code < 32 || code === 60 || code === 62) return false;
  }
  return true;
}
export type OrderRole = 'worship' | 'archive' | 'caretaker' | 'rest';
export type OrderTrait = 'devout' | 'scholar' | 'sociable' | 'quiet';
export type OrderActivity = 'praying' | 'researching' | 'caring' | 'resting' | 'waiting';
export type OrderStudy = 'routine' | 'liturgy' | 'hospitality';
export type OrderReason = 'beds' | 'noBeds' | 'tired' | 'calling' | 'care' | 'settling';
export interface FollowerLife {
  role: OrderRole;
  trait: OrderTrait;
  loyalty: number;
  fatigue: number;
  activity: OrderActivity;
  workplaceId: number | null;
  recovering: boolean;
  pendingYield: number;
  pendingCare: number;
  graceUntilDay: number;
  reasons: OrderReason[];
}
export interface OrderCommunity {
  version: 1;
  autoRest: boolean;
  study: OrderStudy | null;
  progress: Record<OrderStudy, number>;
  completed: OrderStudy[];
  lastYield: number;
  lastReportDay: number;
}
export const newCommunity = (): OrderCommunity => ({
  version: 1, autoRest: true, study: 'routine',
  progress: {routine: 0, liturgy: 0, hospitality: 0}, completed: [],
  lastYield: 0, lastReportDay: 0,
});
export interface Follower {
  appearance?: {color:number;isDwarf:boolean};
  id: number;
  name: string;
  statueId: number;
  joinedDay: number;
  life?: FollowerLife;
  customName?: boolean;
}
export interface OrderState {
  followers: Follower[];
  community?: OrderCommunity;
  freeStatues: number;
  starterGranted: boolean;
}
export const newOrder = (): OrderState => ({
  followers: [],
  community: newCommunity(),
  freeStatues: 0,
  starterGranted: false,
});
export const VIP_PROFILES = {
  singer: {
    name: 'Лана Вейл',
    profession: 'Музыка и шоу-бизнес',
    buff: '+12 престижа и повышенный спрос',
    robe: '#292235',
  },
  chef: {
    name: 'Марк Соль',
    profession: 'Рестораны и гастрономия',
    buff: '+12 престижа и улучшенное настроение гостей',
    robe: '#183832',
  },
} as const;
