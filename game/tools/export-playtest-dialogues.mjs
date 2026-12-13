import {writeFileSync} from 'node:fs';
import {campaignDialogue} from '../lib/game/campaign-dialogue.ts';
import {createCampaignState} from '../lib/game/campaign.ts';
import {MENTOR_COMMENT_LINES} from '../lib/game/mentor-comments.ts';
import {setLanguage} from '../lib/game/i18n.ts';
setLanguage('ru');
const lines=['ДИАЛОГИ ПОСЛЕ ПРАВОК 20 ОКТЯБРЯ 2026',
 'Редактируйте заголовки и реплики прямо здесь. Сохраните номера разделов и экранов, чтобы мы перенесли изменения в нужные места.',
 'Этот файл дополняет старую папку; ваши прежние тексты не перезаписаны.',
 'Важно: старые поручения после краха из файла 05 больше не показываются. Теперь после напутствия начинается свободная игра.',
 'Это текущие тексты игры. Английский перевод будет заново согласован с вашей редакцией.',''];
const labels={3:'Первая газета',4:'Знакомство с тайной программой и пазлом',5:'Подземелье, портал, лабиринт и община',7:'Защита берега',9:'Автоматическая большая стройка',10:'Письмо о крахе',11:'Напутствие привида'};
const s=createCampaignState();
for(const [mission,label] of Object.entries(labels)){
 s.mission=Number(mission);lines.push('============================================================',`УРОК ${Number(mission)+1}. ${label}`,'');
 campaignDialogue(s).forEach((p,i)=>lines.push(`ЭКРАН ${Number(mission)+1}.${i+1}`,`Персонаж: ${p.speaker==='foundation'?'Попечительский совет':s.mission===11?'Привид покровителя':'Покровитель'}`,`Поза: ${p.mood}`,`Заголовок: ${p.title}`,'Реплика:',p.text,''));
}
lines.push('============================================================','КОРОТКИЕ КОММЕНТАРИИ ПРИВИДА','Не более одного за сутки, без паузы и новых заданий. Карточка исчезает через 14 секунд; её можно закрыть или отключить.','');
const triggers={profit:'Большой операционный плюс за смену',loss:'Большой операционный минус за смену',storm:'Катастрофа закончилась',project:'Построено казино или мегапроект'};
for(const [kind,variants] of Object.entries(MENTOR_COMMENT_LINES))variants.forEach(([ru],i)=>lines.push(`СОБЫТИЕ ${kind}.${i+1}: ${triggers[kind]}`,'Реплика:',ru,''));
const file=new URL('../../foto/Диалоги для правки 2026-10-13/12 Пазлы, подземелье и свободная игра — редакция 20 октября.txt',import.meta.url);
writeFileSync(file,'\ufeff'+lines.join('\r\n'),{encoding:'utf8',flag:'wx'});
console.log(file.pathname);
