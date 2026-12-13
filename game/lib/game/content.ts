import type { UpgradeRoll } from './challenge-types.ts';
export { world, grid, islandRadius, isLand, elevation } from './world.ts';
export type Layer = 'surface' | 'underground';
export type Category = 'paths' | 'services' | 'leisure' | 'nature' | 'cult' | 'megaprojects';
export type BuildingKind =
  | 'lemonade' | 'ringToss' | 'miniGolf' | 'lookout'
  | 'neverland' | 'atlantis' | 'eden' | 'casino'
  | 'house'
  | 'chapel'
  | 'pier'
  | 'airport'
  | 'path'
  | 'cafe'
  | 'toilet'
  | 'gift'
  | 'carousel'
  | 'bungalow'
  | 'bench'
  | 'bin'
  | 'lamp'
  | 'garden'
  | 'generator'
  | 'water'
  | 'warehouse'
  | 'staff'
  | 'entrance'
  | 'corridor'
  | 'hall'
  | 'statue'
  | 'library'
  | 'quarters'
  | 'seawall' | 'pump' | 'weatherStation' | 'pressCenter' | 'newsOffice'
  | 'beach' | 'stage' | 'museum' | 'sealedEntrance';
export interface BuildingDef {
  id: BuildingKind;
  name: string;
  description: string;
  category: Category;
  cost: number;
  upkeep: number;
  size: number;
  color: string;
  icon: string;
  price?: number;
  need?: 'hunger' | 'fun' | 'comfort';
  duration?: number;
  capacity?: number;
  power?: number;
  essenceCost?: number;
  layer?: Layer;
}
export const CATALOG: Record<BuildingKind, BuildingDef> = {
  quarters: {id:'quarters', name:'Покои последователей', description:'Шесть мест для дневного отдыха. Снимают усталость и укрепляют лояльность. Улучшайте вместимость и качество отдыха.', category:'cult', cost:750, upkeep:10, size:2, color:'#796e91', icon:'BedDouble', layer:'underground'},
  lemonade: {id:'lemonade',name:'Лимонадная',description:'Свежие напитки без электросети. Недорогой первый доход; улучшайте качество рецептов и скорость обслуживания.',category:'services',cost:450,upkeep:12,size:1,price:5,need:'hunger',duration:5,capacity:3,color:'#e8c663',icon:'CupSoda'},
  ringToss: {id:'ringToss',name:'Кольцеброс',description:'Игры на меткость с маленькими призами. Улучшения увеличивают число игроков и доход; новый вид досуга против скуки.',category:'leisure',cost:600,upkeep:14,size:2,price:6,need:'fun',duration:8,capacity:4,color:'#bc715d',icon:'Target'},
  miniGolf: {id:'miniGolf',name:'Мини-гольф',description:'Спортивный отдых на зелёной площадке. Улучшайте пропускную способность и качество трассы; работает без электричества.',category:'leisure',cost:850,upkeep:18,size:2,price:8,need:'fun',duration:12,capacity:5,color:'#739b65',icon:'Flag'},
  lookout: {id:'lookout',name:'Смотровая площадка',description:'Панорама острова и подзорная труба. Восстанавливает комфорт; улучшения приносят больше выручки и мест для гостей.',category:'leisure',cost:550,upkeep:10,size:2,price:4,need:'comfort',duration:9,capacity:5,color:'#a78762',icon:'Telescope'},
  neverland: { id:'neverland', name:'Неверленд', description:'Замок, американские горки и колесо обозрения. 36 гостей одновременно, +35 престижа при работе. После краха: доверие 55 и 48 намытых клеток. Один на остров.', category:'megaprojects', cost:95000, essenceCost:220, upkeep:420, size:7, color:'#bd8e53', icon:'Castle', price:30, need:'fun', duration:18, capacity:36, power:16 },
  atlantis: { id:'atlantis', name:'Лагуна Атлантиды', description:'Водный дворец с бассейнами и спиральными горками. 30 гостей, +24 престижа при работе. После краха: доверие 55 и 48 намытых клеток. Один на остров.', category:'megaprojects', cost:68000, essenceCost:160, upkeep:280, size:6, color:'#459dba', icon:'Waves', price:24, need:'fun', duration:16, capacity:30, power:12 },
  eden: { id:'eden', name:'Биосфера «Эдем»', description:'Тропические сады под стеклянными куполами. 24 гостя, +18 престижа при работе; отдельный вид отдыха против скуки. После краха: доверие 55 и 48 намытых клеток. Один на остров.', category:'megaprojects', cost:74000, essenceCost:180, upkeep:240, size:6, color:'#69a987', icon:'Trees', price:22, need:'comfort', duration:20, capacity:24, power:10 },
  seawall:{id:'seawall',name:'Береговая дамба',description:'Перекрывает воде путь через занятые клетки. Разрыв в цепи дамб пропускает паводок. Не требует дороги.',category:'paths',cost:380,upkeep:4,size:1,color:'#9baca8',icon:'ShieldCheck'},
  pump:{id:'pump',name:'Насосная станция',description:'Осушает защищённую низину в радиусе шести клеток. Требует свободный проход и электричество.',category:'services',cost:1900,upkeep:40,size:2,power:3,color:'#5d969a',icon:'Droplets'},
  weatherStation:{id:'weatherStation',name:'Метеостанция',description:'Даёт точный прогноз за два дня и показывает опасные районы.',category:'services',cost:1600,upkeep:25,size:2,power:1,color:'#90b4c5',icon:'CloudSun'},
  pressCenter:{id:'pressCenter',name:'Пресс-центр',description:'Позволяет провести брифинг, объяснить исправления и сдержать расследование.',category:'services',cost:2400,upkeep:45,size:2,power:1,color:'#89a4b8',icon:'Newspaper'},
  newsOffice:{id:'newsOffice',name:'Редакционный корпус',description:'Позволяет приобретать газеты. Island Daily работает бесплатно и без этого здания.',category:'services',cost:3200,upkeep:30,size:2,power:1,color:'#a6afb3',icon:'Newspaper'},
  beach:{id:'beach',name:'Пляжная зона',description:'Новый вид отдыха: море, лежаки и зонтики. Во время шторма закрывается.',category:'leisure',cost:1100,upkeep:22,size:2,price:8,need:'fun',duration:14,capacity:8,color:'#d7c298',icon:'Umbrella'},
  stage:{id:'stage',name:'Открытая сцена',description:'Живая программа и культурный отдых. Разнообразие удерживает гостей.',category:'leisure',cost:2100,upkeep:38,size:2,price:12,need:'fun',duration:16,capacity:9,power:2,color:'#658caa',icon:'Music'},
  museum:{id:'museum',name:'Островной музей',description:'Культурный отдых под крышей, полезный во время непогоды.',category:'leisure',cost:2700,upkeep:35,size:2,price:13,need:'fun',duration:17,capacity:7,power:1,color:'#d3c6ad',icon:'Landmark'},
  casino: {id: 'casino', name: 'Казино «Золотой прилив»', description: 'Игровой салон на 12 гостей: $24 за посещение, отдельный вид досуга против скуки. Нужны сотрудник и 5 единиц мощности. Содержание — $140 в день; улучшайте доход, вместимость или эффективность.', category: 'leisure', cost: 12500, upkeep: 140, size: 3, color: '#284f4b', icon: 'Landmark', price: 24, need: 'fun', duration: 22, capacity: 12, power: 5},
  sealedEntrance:{id:'sealedEntrance',name:'Герметичный вход',description:'Дополнительный вход с защитой от паводка. Соединяет поверхность с подземной сетью.',category:'cult',cost:2800,upkeep:20,size:1,color:'#5d6874',icon:'DoorClosed'},
  statue: {
    id: 'statue',
    name: 'Статуя древнего бога',
    description:
      'Девять мест в ордене. Полная ночь служения приносит базовые 2 адренохрома. Доход зависит от роли, лояльности и отдыха. Первая статуя бесплатна.',
    category: 'cult',
    cost: 1800,
    upkeep: 20,
    size: 2,
    color: '#8b9a91',
    icon: 'Landmark',
    layer: 'underground',
  },
  house: {
    id: 'house',
    name: 'Дом управляющего',
    description: 'Ваш кабинет и начало большой истории.',
    category: 'services',
    cost: 0,
    upkeep: 8,
    size: 2,
    color: '#74bcd3',
    icon: 'House',
  },
  chapel: {
    id: 'chapel',
    name: 'Сине-белая молельня',
    description:
      'Днём — достопримечательность. Вечером здесь начинается другая жизнь острова.',
    category: 'cult',
    cost: 0,
    upkeep: 12,
    size: 2,
    color: '#8ea6e4',
    icon: 'Landmark',
  },
  pier: {
    id: 'pier',
    name: 'Причал',
    description:
      'Принимает катера с 08:00 до 20:00. Постройте у берега и оставьте свободный выход на сушу.',
    category: 'paths',
    cost: 1800,
    upkeep: 30,
    size: 2,
    color: '#e8bb85',
    icon: 'Anchor',
  },
  path: {
    id: 'path',
    name: 'Дорожка',
    description:
      'Декоративное покрытие из старого проекта. Гости свободно ходят по суше.',
    category: 'paths',
    cost: 40,
    upkeep: 0,
    size: 1,
    color: '#dfd3b3',
    icon: 'Route',
  },
  airport: {
    id: 'airport',
    name: 'Островной аэропорт',
    description:
      'Принимает самолёты VIP. Нужны свободный проход к причалу и 4 единицы мощности. Постройте до приглашения знаменитости.',
    category: 'paths',
    cost: 4200,
    upkeep: 90,
    size: 3,
    color: '#81b6cf',
    icon: 'Plane',
    power: 4,
  },
  cafe: {
    id: 'cafe',
    name: 'Кафе «Прилив»',
    description:
      'Холодные напитки и обед. Требует электричество и свободный подход.',
    category: 'services',
    cost: 1200,
    upkeep: 45,
    size: 2,
    color: '#ed946f',
    icon: 'Coffee',
    price: 12,
    need: 'hunger',
    duration: 7,
    capacity: 5,
    power: 2,
  },
  toilet: {
    id: 'toilet',
    name: 'Туалеты',
    description: 'Маленькое здание с большим влиянием на впечатления гостей.',
    category: 'services',
    cost: 650,
    upkeep: 18,
    size: 1,
    color: '#a0d5df',
    icon: 'Accessibility',
    price: 0,
    need: 'comfort',
    duration: 4,
    capacity: 3,
  },
  gift: {
    id: 'gift',
    name: 'Сувенирная лавка',
    description: 'Каждому гостю — маленький кусочек рая за отдельную плату.',
    category: 'services',
    cost: 950,
    upkeep: 30,
    size: 1,
    color: '#83c8b4',
    icon: 'ShoppingBag',
    price: 18,
    need: 'fun',
    duration: 5,
    capacity: 3,
    power: 1,
  },
  carousel: {
    id: 'carousel',
    name: 'Карусель «Орбита»',
    description:
      'Первое большое развлечение. Приносит доход с каждого катания.',
    category: 'leisure',
    cost: 3800,
    upkeep: 65,
    size: 3,
    color: '#e8afbd',
    icon: 'FerrisWheel',
    price: 15,
    need: 'fun',
    duration: 10,
    capacity: 8,
    power: 4,
  },
  bungalow: {
    id: 'bungalow',
    name: 'Бунгало с видом',
    description: 'Тихий отдых и размещение первого знаменитого гостя.',
    category: 'leisure',
    cost: 2600,
    upkeep: 50,
    size: 2,
    color: '#7ebbd9',
    icon: 'BedDouble',
    price: 35,
    need: 'comfort',
    duration: 14,
    capacity: 4,
    power: 2,
  },
  bench: {
    id: 'bench',
    name: 'Скамья',
    description: 'Украшает прогулочную зону и повышает престиж.',
    category: 'nature',
    cost: 90,
    upkeep: 0,
    size: 1,
    color: '#d9b18b',
    icon: 'Armchair',
  },
  bin: {
    id: 'bin',
    name: 'Урна',
    description: 'Элемент благоустройства. Повышает престиж.',
    category: 'nature',
    cost: 60,
    upkeep: 1,
    size: 1,
    color: '#87ae9b',
    icon: 'Trash2',
  },
  lamp: {
    id: 'lamp',
    name: 'Парковый фонарь',
    description: 'Автономный фонарь. Включается в сумерках и освещает ближайшие дорожки.',
    category: 'nature',
    cost: 110,
    upkeep: 1,
    size: 1,
    color: '#f1d58f',
    icon: 'Lamp',
  },
  garden: {
    id: 'garden',
    name: 'Тропический сад',
    description:
      'Зелень повышает привлекательность. Повторные сады дают меньший эффект.',
    category: 'nature',
    cost: 220,
    upkeep: 3,
    size: 1,
    color: '#aaca7b',
    icon: 'Flower2',
  },
  generator: {
    id: 'generator',
    name: 'Энергостанция',
    description: 'Даёт 20 единиц мощности подключённым зданиям.',
    category: 'services',
    cost: 1500,
    upkeep: 45,
    size: 2,
    color: '#d9bd6d',
    icon: 'Zap',
  },
  water: {
    id: 'water',
    name: 'Водоснабжение',
    description: 'Поддерживает качество сервиса и доверие гостей.',
    category: 'services',
    cost: 800,
    upkeep: 20,
    size: 1,
    color: '#65bada',
    icon: 'Droplets',
  },
  warehouse: {
    id: 'warehouse',
    name: 'Склад',
    description: 'Снижает стоимость снабжения кафе и магазинов.',
    category: 'services',
    cost: 900,
    upkeep: 15,
    size: 2,
    color: '#a4b8c3',
    icon: 'Package',
  },
  staff: {
    id: 'staff',
    name: 'Бытовой корпус',
    description: 'Место отдыха сотрудников. Снижает расходы на персонал.',
    category: 'services',
    cost: 1200,
    upkeep: 20,
    size: 2,
    color: '#d8c4a1',
    icon: 'Users',
  },
  entrance: {
    id: 'entrance',
    name: 'Подземный вход',
    description: 'Открывает строительство на втором слое острова.',
    category: 'cult',
    cost: 1600,
    upkeep: 12,
    size: 1,
    color: '#9d8ad2',
    icon: 'DoorOpen',
  },
  corridor: {
    id: 'corridor',
    name: 'Коридор',
    description: 'Соединяет подземные помещения со входом.',
    category: 'cult',
    cost: 65,
    upkeep: 0,
    size: 1,
    color: '#7f7baf',
    icon: 'Route',
    layer: 'underground',
  },
  hall: {
    id: 'hall',
    name: 'Зал собраний',
    description: 'Открывает тайные программы и увеличивает вместимость клуба.',
    category: 'cult',
    cost: 1200,
    upkeep: 30,
    size: 3,
    color: '#ae8fe2',
    icon: 'Sparkles',
    layer: 'underground',
  },
  library: {
    id: 'library',
    name: 'Оккультный архив',
    description:
      'Два места для исследователей. Открывает знания ордена и повышает выход ресурса на 20% без суммирования одинаковых бонусов.',
    category: 'cult',
    cost: 900,
    upkeep: 20,
    size: 2,
    color: '#b3a3db',
    icon: 'BookOpen',
    layer: 'underground',
  },
};
export const CATEGORY_NAMES: Record<Category, string> = {
  megaprojects: 'Мегапроекты',
  paths: 'Транспорт и берег',
  services: 'Сервис',
  leisure: 'Отдых',
  nature: 'Декор',
  cult: 'Подземелье',
};
export const GRID = 32,
  CELL = 2;
export const key = (x: number, z: number) => `${x},${z}`;
export interface Building {
  damage?: number;
  upgrades?: UpgradeRoll[];
  repairUntil?: number;
  god?: 'cthulhu' | 'moloch' | 'dagon';
  purchaseCost?: number;
  id: number;
  kind: BuildingKind;
  x: number;
  z: number;
  rotation: number;
  layer: Layer;
  earned: number;
  served: number;
  price: number;
  level: number;
}
export const initialBuildings = (): Building[] => [
  {
    id: 1,
    kind: 'house',
    x: 14,
    z: 15,
    rotation: 0,
    layer: 'surface',
    earned: 0,
    served: 0,
    price: 0,
    level: 1,
  },
  {
    id: 2,
    kind: 'chapel',
    x: 8,
    z: 21,
    rotation: 0,
    layer: 'surface',
    earned: 0,
    served: 0,
    price: 0,
    level: 1,
  },
];
