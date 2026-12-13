# Графіка та контракт ресурсів

Оновлено 14 вересня 2026. Рушій Babylon.js збережено; поверхня — перспективна 3D-сцена, підземелля — ортографічний розріз 2.5D тієї ж сцени з окремим виглядом і збереженням позиції камери між шарами.

Новий `order-models.ts` додає VIP у темних фіолетових/зелених балахонах, із об’ємними совиними масками та медальйонами. Послідовники — менші об’ємні фігури навколішки, 3×3 перед власною статуєю; поклони залежать від tick і зупиняються з паузою. Новий `statue` у dungeon-props — окрема модель з місцями; старі статуї кімнат залишаються декором. `public/art/statue-v1.png` — нова прозора іконка built-in ImageGen; опис і шлях оригіналу в [UPDATE_2026-09-14.md](UPDATE_2026-09-14.md).

Меню малюється поверх сцени Babylon: назва та текстові дії на темній підкладці, без рекламного заголовка/колонок. Окреме зображення для меню не генерувалося. `picking.ts` відкидає невидимі/вимкнені меші при виборі, включно з прихованим батьком іншого шару.

## Файли ресурсів

| Файл | Вміст і використання |
|---|---|
| `public/art/visitors-v1.png` | Старий RGBA-атлас 1254×1254, 4×2. Збережений для історії; гості тепер об’ємні. |
| `public/art/visitors-v2.png` | Перенесений без змін з EpIslG; три активні звичайні 3D-образи, четвертий меш виключений на прохання користувача. |
| `public/art/visitors-dwarfs.png` | Перенесений без змін з EpIslG; референс чотирьох низькорослих дорослих і тимчасовий портрет у новелі. |
| `public/art/mentor/` | Авторські PNG/WebP: neutral, thinking, explaining, pleased, serious, необов’язкові ghost-варіанти. Контракт у README цієї папки. |
| `public/art/buildings-v1.png` | RGBA-атлас 1254×1254, 5 стовпців × 4 рядки, 20 іконок. Вікна обрізання задані в `BuildingArt.tsx`, clipping обов’язковий. |
| `public/art/cavern-v1.png` | Нове мальоване кам’яне тло. `environment.ts` накладає його за світовими координатами на підземну площину; сітка й межа острова малюються шейдером. |
| `public/art/airport-v1.png` | Окрема прозора іконка 1280×1280, built-in ImageGen. Власна копія в проєкті; точний prompt та оригінальний шлях — у TRANSPORT.md. |
| `docs/art-prompts.json` | Початкові точні prompts двох атласів, built-in ImageGen. Prompt печери наведений нижче. |

Три початкові PNG (visitors-v1, buildings-v1, cavern-v1) створені **вбудованим image_gen**; нові visitors-v2 і visitors-dwarfs надав користувач у EpIslG. Під час перенесення растри не редагувалися. Художник може замінювати іконки, зберігаючи контракт атласу, або одночасно змінити UV-вікна. Будинок використовує іконку бунгало.

Порядок іконок: pier, path, cafe, toilet, gift / carousel, bungalow, bench, bin, lamp / garden, generator, water, warehouse, staff / entrance, corridor, hall, library, chapel. Через нерівні проміжки в генерації SVG viewBox не достатньо: потрібен clipPath по комірці.

## Моделі

`visitor-models.ts` створює сім активних процедурних об’ємних дорослих образів: три звичайні та чотири низькорослі багатії за наданими атласами. Аксесуари: костюми, капелюхи, сумка, сигара, коктейль із парасолькою, борода/вуса, монокль і тростина. Відкинутий style 3 не створюється; у старих saves він відображається іншим звичайним образом. На гостя припадає шість інстансованих мешів зі спільною геометрією та vertex colors, плюс контактна тінь. Кінцівки рухаються відносно суглобів; поворот плавний. Це справжня 3D-геометрія, але ще не художні skinned glTF-моделі. Зріст лише візуальний. При висадці `arrivalY` тримає ноги на трапі, у паузі хода зупиняється; гості всередині сервісу й під землею приховані.

`transport-models.ts` створює об’ємні катери з пасажирами/слідом, дерев’яні трапи й літаки з пропелером. Їхній рух визначає збережений час рейсу з `transport.ts`, а не власний таймер renderer. Аеропорт у `building-models.ts` має смугу, термінал і вежу в палітрі нової іконки. Докладно: [TRANSPORT.md](TRANSPORT.md).

`dungeon-props.ts` додає кайдани з окремими ланками, дві статуї божеств у залі, меншу статую в бібліотеці, постаменти й рельєфи. Деталі відразу створюються в локальних координатах root і потрапляють у наявний batching/dispose. Кайдани — вбудоване оздоблення залу/коридору. Параметри й ручна перевірка: [DUNGEON_DECOR.md](DUNGEON_DECOR.md).

З EpIslG перенесено яскравішу тропічну палітру, берегові меблі, печерні кристали та деталі залу/бібліотеки. Пляжний декор відкривається з фінансовим етапом і приховується там, де гравець поставив споруду. Яхту з помилковою позицією, центральні колони/клітки й туман, що закривали будівельне поле, відкинуто.

`building-models.ts` створює моделі за силуетами й палітрою атласу. Це об’ємні процедурні моделі, не автоматичне перетворення PNG на 3D. Деталі: черепиця/віконниці/навіс/веранди, столики, сувеніри, конячки й смугастий намет, канати причалу, кований декор, цистерна, вантажні ящики, кам’яні арки, підземні полиці та вівтар.

`renderer.ts` відповідає за позицію, поворот, вибір, зв’язок mesh ↔ ID будівлі, тіні, шар і видалення. Після створення статичні direct children об’єднуються за матеріалом. Частини каруселі під `carousel-spin` залишаються анімованими; полум’я та кристали виключені з об’єднання, щоб працював GlowLayer. При зміні geometry не змінювати footprint/колізії без відповідного рішення геймдизайну.

Дороги й коридори будуються окремо в renderer: дорога повторює висоту поверхні. Один осередок — 2 світові одиниці. `root` стоїть у центрі footprint; внутрішні координати геометрії локальні. Перед MergeMeshes меші тимчасово від’єднуються від root, інакше можна двічі застосувати світове зміщення.

## Вода та підземний вигляд

Вода — аналітичний GLSL-шейдер, без дорогих reflection render targets: хвилі нормалі, відблиски, каустика, прибій, піна й градієнт кольору. Формула берегового радіуса у shader має збігатися з `content.ts:islandRadius`. Це художня апроксимація глибини, не фізична симуляція води.

Підземелля приховує океан, поверхню, рослини й відвідувачів. Окрема ортографічна камера та фіолетово-бурштинове світло показують кімнати у розрізі. Фон масштабується на 76 світових одиниць і затемнюється до країв; на ньому видима сітка. Glow активний тільки під землею, щоб білі матеріали спрайтів людей не світилися на поверхні.

## Prompt нового тла (built-in ImageGen)

> Use case: stylized-concept. Asset type: square ground backdrop for an isometric underground building game. Create a carefully hand-painted dark limestone cavern floor viewed EXACTLY vertically from above, orthographic, no perspective horizon. The central 70 percent is open quiet gently mottled charcoal slate rock floor, low contrast with a few natural fine cracks, no objects or constructed rooms there so player-created architecture stays legible. Around the outermost 15 percent edges: layered rough cave walls, larger weathered stone outcrops, sparse deep violet mineral veins, tiny amber reflected torch glints tucked into crevices, deep soft shadow at the very corners. Sophisticated illustrated strategy game art, visible painterly material detail with restrained lighting, muted slate blue, dusty mauve and dark warm limestone. Edges fade into very dark blue charcoal. Match handcrafted Mediterranean resort/cult strategy sprite art, atmospheric mysterious rather than horror. Opaque square image, no people, no skeletons, no skulls, no blood, no text, no UI, no grid, no occult symbols, no buildings, no isometric diamond border. Full-bleed floor texture ready for a flat game ground mesh.

## Межі

Гості мають просту шарнірну анімацію без skeletal rig, facial animation і LOD. Сім силуетів не означають сім економічних класів туристів. Тимчасовий портрет покровителя взятий із атласу: в наданому PNG деякі світлі деталі прозорі; його варто замінити авторськими позами. Немає нічного циклу й налаштувань графіки. Масштаб 200 гостей/500 об’єктів ще потребує GPU-профілювання; Node benchmark не є FPS гри.
