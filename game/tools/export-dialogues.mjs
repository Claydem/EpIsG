import { exportEventCopy } from './dialogue-event-export.mjs';
import { mkdirSync, writeFileSync, readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { fileURLToPath } from 'node:url';
import { resolve } from 'node:path';
import { campaignDialogue } from '../lib/game/campaign-dialogue.ts';
import { campaignMissions, createCampaignState } from '../lib/game/campaign.ts';
import { BRIEFINGS } from '../lib/game/progression.ts';
import { MISSIONS } from '../lib/game/simulation.ts';
import { DIFFICULTIES } from '../lib/game/difficulty.ts';
import { EXPOSE } from '../lib/game/collapse-story.ts';
import { setLanguage } from '../lib/game/i18n.ts';
setLanguage('ru');
const root=fileURLToPath(new URL('../../',import.meta.url));
const out=resolve(root,'foto/Диалоги для правки 2026-10-13');
mkdirSync(out); // Never overwrite an existing editorial copy.
mkdirSync(resolve(out,'Архив — старый сценарий'));
const manifest={date:'2026-10-13',folder:out,sources:{},files:[],screens:[]};
for(const file of ['campaign-dialogue.ts','campaign.ts','progression.ts','simulation.ts','collapse-story.ts','difficulty.ts']) {
  const path='game/lib/game/'+file;
  manifest.sources[path]=createHash('sha256').update(readFileSync(resolve(root,path))).digest('hex');
}
for(const file of ['MentorDialogue.tsx','CollapseSequence.tsx']) {
  const path='game/components/game/'+file;
  manifest.sources[path]=createHash('sha256').update(readFileSync(resolve(root,path))).digest('hex');
}
function save(name,text) {
  const content='\ufeff'+text.trim().replace(/\r?\n/g,'\r\n')+'\r\n';
  writeFileSync(resolve(out,name),content,'utf8');
  manifest.files.push({name,sha256:createHash('sha256').update(content).digest('hex')});
}
const moods={neutral:'Спокойный',thinking:'Задумчивый',explaining:'Объясняет',pleased:'Довольный',serious:'Обеспокоенный',frustrated:'Держится за голову',news:'Читает газету','news-angry':'Злится из-за газеты','news-shocked':'Удивлён новостями',bashful:'Смущённая просьба','bashful-close':'Смущённый, крупный план'};
const num=n=>String(n).padStart(2,'0');
const missions=campaignMissions();
const variants=['relaxed','standard','challenging'];
const money=n=>'$'+n.toLocaleString('ru-RU');
const pagesFor=(mission,difficulty='standard')=>{
  const s=createCampaignState(difficulty);s.mission=mission;
  return campaignDialogue(s);
};
function speaker(page,mission,legacy=false,pageIndex=0) {
  const foundation=page.speaker==='foundation'||(legacy&&mission===7&&pageIndex===0);
  return foundation?'Письмо фонда':mission>=(legacy?8:11)?'Ваш покровитель — призрак':'Ваш покровитель';
}
function renderScreen(page,mission,index,pages,{legacy=false}={}) {
  const id=(legacy?'С':'')+num(mission+1)+'.'+num(index+1);
  const who=speaker(page,mission,legacy,index);
  const last=index===pages.length-1;
  const button=!last?'Далее':legacy&&mission===7?'Принять управление':mission===0?'Принять остров':'Приступить';
  const heading=who==='Письмо фонда'?'ПОЧТА ФОНДА':who.includes('призрак')?'СВЯЗЬ С ДРУГОЙ СТОРОНОЙ':'ЛИЧНОЕ ПОРУЧЕНИЕ';
  let str=`ЭКРАН ${id} — ${index+1} из ${pages.length}\n\nСцена: ${heading} · ${num(mission+1)}\nГоворит: ${who}\nПоза: ${moods[page.mood]}\n\nЗАГОЛОВОК:\n${page.title}\n\nРЕПЛИКА:\n`;
  const alternatives=variants.map(d=>({difficulty:d,text:legacy?page.text.replace(/\$25[ ,]000/,'$'+DIFFICULTIES[d].cash.toLocaleString('ru-RU')):pagesFor(mission,d)[index].text}));
  if(new Set(alternatives.map(v=>v.text)).size>1) {
    str+='Этот экран имеет три варианта. Игрок видит только вариант своей сложности.\n\n';
    for(const v of alternatives) str+=`Сложность «${DIFFICULTIES[v.difficulty].name}»:\n${v.text}\n\n`;
  } else str+=page.text+'\n\n';
  str+=`Кнопка вперёд: ${button}\n`;
  manifest.screens.push({id,source:legacy?'game/lib/game/progression.ts':'game/lib/game/campaign-dialogue.ts',mission,page:index,title:page.title,mood:page.mood,speaker:page.speaker??'mentor',text:page.text,variants:alternatives,button});
  return str;
}
function section(mission,legacy=false) {
  const m=legacy?MISSIONS[mission]:missions[mission],pages=legacy?BRIEFINGS[mission]:pagesFor(mission);
  let str=`${'='.repeat(60)}\n${legacy?'СТАРОЕ ':''}ЗАДАНИЕ ${num(mission+1)}. ${m.title}\n${'='.repeat(60)}\n\n`;
  str+=mission===0?'Когда появляется: при начале игры.\n\n':'Когда появляется: при переходе к этому заданию после предыдущего.\n\n';
  for(let i=0;i<pages.length;i++) str+=renderScreen(pages[i],mission,i,pages,{legacy})+'\n'+'—'.repeat(45)+'\n\n';
  str+=`ПАНЕЛЬ ЗАДАНИЯ ${legacy?'С':''}${num(mission+1)} — после закрытия диалога\n\nНАЗВАНИЕ:\n${m.title}\n\nЦЕЛЬ:\n${m.goal}\n\n`;
  if(legacy) str+=`КОРОТКАЯ ЦИТАТА ИЗ СТАРОГО СЦЕНАРИЯ:\n${m.quote}\n\n`;
  str+=`Справочно: награда ${money(m.reward)}. Это значение механики, а не реплика.\n\n`;
  manifest.screens.push({id:`${legacy?'С':''}${num(mission+1)}-задача`,source:legacy?'game/lib/game/simulation.ts':'game/lib/game/campaign.ts',mission,title:m.title,goal:m.goal,...(legacy?{quote:m.quote}:{}),reward:m.reward});
  return str;
}
const groups=[
 ['01 Первые гости — задания 01–04.txt',0,3,'ПЕРВЫЕ ГОСТИ'],
 ['02 Тайная сторона — задания 05–09.txt',4,8,'ТАЙНАЯ СТОРОНА ОСТРОВА'],
 ['03 Вершина и последнее письмо — задания 10–11.txt',9,10,'ВЕРШИНА И ПОСЛЕДНЕЕ ПИСЬМО'],
 ['05 После краха — задания 12–15.txt',11,14,'ПОСЛЕ КРАХА'],
];
for(const [name,start,end,title] of groups) {
 let text=title+'\n\nТексты текущей игры. Один блок «ЭКРАН» — одна страница диалога. Редактируйте заголовки и реплики прямо под соответствующими подписями. Номера экранов сохраните.\n\n';
 for(let m=start;m<=end;m++)text+=section(m);
 save(name,text);
}
const collapseSource=readFileSync(resolve(root,'game/components/game/CollapseSequence.tsx'),'utf8');
// Read exact Russian literals from the component; assert every manually arranged field is still present.
function exact(s){if(!collapseSource.includes(s))throw Error('Missing collapse copy: '+s);return s;}
const titleFrames=[['0–5,4 секунды','ИМПЕРИЯ РУШИТСЯ','Шторм разрушил насыпи. Море забирает новые районы.'],['5,4–9 секунд','ТАЙНОЕ СТАНОВИТСЯ ЯВНЫМ','Подземные помещения вскрыты. Архив попал в редакцию.'],['9–12 секунд','ОСТАЛОСЬ ТО, С ЧЕГО МЫ НАЧИНАЛИ','Намытая суша ушла под воду. Остался только старый берег.']];
let collapse='КРАХ И ЭКСТРЕННЫЙ ВЫПУСК\n\nПоявляется после последнего письма фонда, перед заданием 12. Титры идут поверх разрушения, затем открывается один прокручиваемый газетный экран.\n\n';
for(let i=0;i<titleFrames.length;i++){
 const [time,title,line]=titleFrames[i];
 collapse+=`ЭКРАН К.${num(i+1)} — титр поверх анимации, ${time}\n\nВЕРХНЯЯ ПОДПИСЬ:\n${exact('КОНЕЦ ПЕРВОЙ ГЛАВЫ')}\n\nЗАГОЛОВОК:\n${exact(title)}\n\nТЕКСТ:\n${exact(line)}\n\nКнопка пропуска: ${exact('Перейти к расследованию')}\n\n${'—'.repeat(45)}\n\n`;
 manifest.screens.push({id:`К.${num(i+1)}`,source:'game/components/game/CollapseSequence.tsx',title,text:line});
}
collapse+=`ЭКРАН К.04 — газета, единый экран с прокруткой\n\nИЗДАНИЕ:\nISLAND DAILY\n\nНАДПИСЬ НАД СТАТЬЁЙ:\n${exact('ЭКСТРЕННЫЙ ВЫПУСК • АРХИВ РАССЛЕДОВАНИЯ')}\n\nЗАГОЛОВОК:\n${EXPOSE.headline.ru}\n\nПОДЗАГОЛОВОК:\n${EXPOSE.deck.ru}\n\nТЕКСТ СТАТЬИ:\n${EXPOSE.paragraphs.map(p=>p.ru).join('\n\n')}\n\nБЛОК ПОД СТАТЬЁЙ — на том же экране\n\nЗАГОЛОВОК:\n${exact('Что осталось вам')}\n\nПОКАЗАТЕЛИ — игрок видит одну строку для своей сложности:\n`;
for(const d of variants) {const c=DIFFICULTIES[d];collapse+=`\n${c.name}:\nНаличные: ${money(c.rebuildCash)} · Унаследованный долг: ${money(c.legacyDebt)} · Доверие: ${c.rebuildTrust}/100 · Клеймо прошлого: −${c.stigma}\n`;}
const legacyLine=exact('Маленький исходный остров. Ни гостей, ни VIP, ни накопленного адренохрома. Знания и имена ордена сохранены. Развитый остров доступен отдельно в архиве сохранений.');
const graceLine=exact('дн. без процентов и обязательных выплат. После — доля прибыли, резерв $2 000 остаётся у вас.');
collapse+=`\nПОЯСНЕНИЕ:\n${legacyLine}\n\nУСЛОВИЯ — игрок видит один вариант:\n`;
for(const d of variants)collapse+=`\n${DIFFICULTIES[d].name}:\n${DIFFICULTIES[d].graceDays} ${graceLine}\n`;
collapse+=`\nКНОПКА ПОД СТАТЬЁЙ:\n${exact('Принять остров. Начать заново.')}\n`;
manifest.screens.push({id:'К.04',source:'game/lib/game/collapse-story.ts',headline:EXPOSE.headline.ru,deck:EXPOSE.deck.ru,paragraphs:EXPOSE.paragraphs.map(p=>p.ru),legacyLine,graceLine});
save('04 Крах — титры и газетная статья.txt',collapse);
let legacy='АРХИВ — СТАРЫЙ СЦЕНАРИЙ\n\nЭто отдельная старая ветка для совместимости с давними сохранениями. В новой игре используется сценарий из файлов 01–05. Здесь намеренно сохранены прежние формулировки, дороги, суммы и этапы: это точная выгрузка, а не рекомендуемая версия механик. Редактировать необязательно.\n\n';
for(let m=0;m<BRIEFINGS.length;m++)legacy+=section(m,true);
save('Архив — старый сценарий/Старые диалоги.txt',legacy);
save('06 Общие подписи окна диалога.txt',`ОБЩИЕ ПОДПИСИ ОКНА ДИАЛОГА

Эти тексты повторяются на многих экранах. Если меняете название кнопки, достаточно изменить его здесь. В основных файлах подписи кнопок нужны для контекста.

ПОДПИСЬ ПЕРСОНАЖА:
Ваш покровитель

ПОДПИСЬ ОТПРАВИТЕЛЯ ПИСЬМА:
Письмо фонда

ТИП СЦЕНЫ — обычная встреча:
ЛИЧНОЕ ПОРУЧЕНИЕ

ТИП СЦЕНЫ — после краха:
СВЯЗЬ С ДРУГОЙ СТОРОНОЙ

ТИП СЦЕНЫ — письмо:
ПОЧТА ФОНДА

КАНАЛ — обычная встреча:
Частный канал

КАНАЛ — призрак:
На связи с той стороны

КАНАЛ — письмо:
Срочное уведомление

БЛАНК ПИСЬМА — верхняя строка:
ПОПЕЧИТЕЛЬСКИЙ СОВЕТ

БЛАНК ПИСЬМА — нижняя строка:
ЛИЧНО УПРАВЛЯЮЩЕМУ

КНОПКА — предыдущая страница:
Назад

КНОПКА — следующая страница:
Далее

КНОПКА — конец первого разговора:
Принять остров

КНОПКА — конец обычного разговора:
Приступить

КНОПКА — конец повторного просмотра:
Вернуться к острову

КНОПКА — принятие управления в старом сценарии:
Принять управление
`);
const campaignCount=Array.from({length:15},(_,i)=>pagesFor(i).length).reduce((a,b)=>a+b,0);
const legacyCount=BRIEFINGS.reduce((a,b)=>a+b.length,0);
save('00 Начать здесь.txt',`ДИАЛОГИ ДЛЯ РЕДАКТИРОВАНИЯ
Снимок текстов игры на 13 октября 2026 года.

Откройте любой файл в Блокноте или другом текстовом редакторе. Если строки уходят за край окна, включите «Перенос по словам». Все файлы — обычный текст, не код.

ПОРЯДОК ЧТЕНИЯ

01 Первые гости — задания 01–04.txt
Прибытие управляющего, причал, первые заведения, газета и развитие острова.

02 Тайная сторона — задания 05–09.txt
Церемония, подземелье, роли последователей, покои, усталость, исследования, улучшения, VIP, непогода и журналисты.

03 Вершина и последнее письмо — задания 10–11.txt
Развитая империя и письмо после смерти владельца.

04 Крах — титры и газетная статья.txt
Разрушение острова, расследование и условия передачи управления.

05 После краха — задания 12–15.txt
Призрак покровителя, повторный запуск, возвращение репутации и финал.

06 Общие подписи окна диалога.txt
Имя говорящего, подписи каналов, бланк фонда и повторяющиеся кнопки.

Архив — старый сценарий
Отдельная устаревшая ветка для старых сохранений. Для правки новой игры можно её не открывать.

КАК ПРАВИТЬ

Меняйте текст под подписями «ЗАГОЛОВОК», «РЕПЛИКА», «ЦЕЛЬ» и другими понятными названиями. Можно переписывать целиком, добавлять абзацы, менять настроение персонажа.

Один блок «ЭКРАН» соответствует одной странице, которую игрок читает перед нажатием кнопки. Сохраните номера экранов, чтобы я точно нашёл нужную реплику. Если хотите разделить длинную страницу на две, напишите прямо в тексте «Разделить экран здесь». Если хотите удалить или перенести страницу, оставьте пометку с её номером.

Строки «Когда появляется», «Говорит», «Поза» и «Кнопка вперёд» объясняют контекст. Слово «призрак» в строке «Говорит» — пояснение для вас; имя в самом окне остаётся «Ваш покровитель».

После каждого разговора дана цель из панели заданий. Это не продолжение речи персонажа. При повторном просмотре последняя кнопка называется «Вернуться к острову»; на первой странице «Назад» неактивна.

Если реплика зависит от сложности, перечислены три варианта. Игрок видит только один из них. В новом сценарии это экран 12.02, а также показатели под газетной статьёй. Остальные реплики общие.

Суммы, сроки и условия переписаны из текущей игры без исправления. Если хотите поменять механику вместе с текстом, добавьте пометку «Изменить механику: ...», чтобы новая реплика не противоречила правилам.

Все художественные тексты даны по-русски. Island Daily и VIP оставлены как в самой игре. Английский редактировать не нужно: после получения ваших файлов я переведу окончательный вариант с сохранением характера персонажа и стиля.

Можете вернуть всю папку или только изменённые файлы. Они пока не подключены к игре — это ваша рабочая копия, изменения появятся в игре после переноса.

ЧТО ВЫГРУЖЕНО

${campaignCount} страниц актуального сценария в 15 заданиях, все варианты по сложности, цели заданий, три титра краха, газетный экран со всей статьёй и условиями, общие подписи окна. В архиве — ещё ${legacyCount} страниц старого сценария и его короткие цитаты.

Это полный набор сюжетных диалогов. В файлах 07 и 08 отдельно приложены все русские газетные шаблоны, сообщения событий и отзывы. Цифровые ведомости и названия кнопок строительства не относятся к речи персонажа.

НОВОЕ В ЭТОЙ КОПИИ

Добавлены объяснения общины, покоев, усталости и исследований. Уточнены ночной доход статуй, автоматическое расписание и покупка территории участками. Позиции выбраны из ваших новых артов. Старую папку «Диалоги на правку 2026-09-30» я не менял; если там уже есть ваши правки, сохраните её для последующего объединения.

Случайные комментарии персонажа пока не подключены. После вашей редакции можно подготовить несколько реплик на каждое событие и выбирать их без повторов: онлайн-генерация для этого не нужна.
`);
const eventCounts=exportEventCopy(root,save,manifest);
mkdirSync(resolve(root,'game/outputs/mentor-20261013'),{recursive:true});
writeFileSync(resolve(root,'game/outputs/mentor-20261013/dialogue-manifest.json'),JSON.stringify(manifest,null,2)+'\n');
console.log(JSON.stringify({out,campaignPages:campaignCount,legacyPages:legacyCount,files:manifest.files.map(f=>f.name),baselineRecords:manifest.screens.length,eventCounts},null,2));
