import ts from 'typescript';
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';

// Append event prose separately from the mentor's conversations. Never execute
// the simulation to fabricate outcomes or replace the player's current save.
export function exportEventCopy(root, save, manifest) {
  const files = {
    'media-content': 'Названия изданий, журналисты и темы статей',
    investigations: 'Расследования и ответы прессе',
    media: 'Покупка изданий и редакционные статьи',
    deities: 'Вмешательство богов',
    disasters: 'Погода и катастрофы',
    community: 'Исследования и жизнь общины',
    campaign: 'События кампании',
    simulation: 'События острова, VIP и церемонии',
    'guest-experience': 'Впечатления гостей',
    recovery: 'Долг и восстановление',
    expansion: 'Расширение острова',
    upgrades: 'Улучшения построек',
  };
  let articles='ГАЗЕТНЫЕ СОБЫТИЯ\n\nВсе шаблоны событийных статей из игры. Это речь изданий, а не покровителя. Цифры, имена и названия в фигурных скобках игра подставляет сама. Сохраните скобки; остальной текст можно переписывать. Полное расследование краха — в файле 04.\n\n';
  let notices='УВЕДОМЛЕНИЯ И ВПЕЧАТЛЕНИЯ ГОСТЕЙ\n\nКороткие сообщения, появляющиеся во время игры. Это интерфейсные уведомления; случайных реплик покровителя пока нет. В фигурных скобках — изменяемые данные.\n\n';
  let a=0,n=0;
  for(const [file,label] of Object.entries(files)) {
    const relative=`game/lib/game/${file}.ts`;
    const source=ts.createSourceFile(relative,readFileSync(resolve(root,relative),'utf8'),ts.ScriptTarget.Latest,true);
    const placeholders=new Map();
    function variable(node) {
      const expr=node.getText(source);
      if(placeholders.has(expr))return placeholders.get(expr);
      let name=/PUBLISHERS.*name|pub.name/.test(expr)?'название издания':/TOPICS/.test(expr)?'тема расследования':/\.name/.test(expr)?'имя':/fine/.test(expr)?'штраф':/amount/.test(expr)?'количество':/day/.test(expr)?'день':/cost|price|cash/.test(expr)?'сумма':`значение ${placeholders.size+1}`;
      if([...placeholders.values()].includes(`{${name}}`))name+=' '+(placeholders.size+1);
      const value=`{${name}}`;placeholders.set(expr,value);return value;
    }
    function text(node) {
      if(!node)return '';
      if(ts.isStringLiteral(node)||ts.isNoSubstitutionTemplateLiteral(node))return node.text;
      if(ts.isTemplateExpression(node))return node.head.text+node.templateSpans.map(s=>(ts.isConditionalExpression(s.expression)?'['+text(s.expression)+']':variable(s.expression))+s.literal.text).join('');
      if(ts.isBinaryExpression(node)&&node.operatorToken.kind===ts.SyntaxKind.PlusToken)return (text(node.left)||variable(node.left))+(text(node.right)||variable(node.right));
      if(ts.isCallExpression(node)&&['copy','L'].includes(node.expression.getText(source)))return text(node.arguments[0]);
      if(ts.isConditionalExpression(node))return [text(node.whenTrue),text(node.whenFalse)].filter(Boolean).join('\n\nДругой исход:\n');
      return '';
    }
    function collect(node) {
      if(ts.isCallExpression(node)&&node.expression.getText(source)==='article') {
        placeholders.clear();
        const headline=text(node.arguments[2]),body=text(node.arguments[3]);
        // The collapse article is referenced by its data object and exported in 04.
        if(headline||body){
          const id=`ГАЗЕТА-${String(++a).padStart(3,'0')}`;
          articles+=`${'='.repeat(50)}\n${id} — ${label}\n\nЗАГОЛОВОК:\n${headline}\n\nТЕКСТ:\n${body}\n\n`;
          manifest.screens.push({id,source:relative,line:source.getLineAndCharacterOfPosition(node.getStart()).line+1,headline,text:body,placeholders:Object.fromEntries(placeholders)});
        }
        return;
      }
      if(ts.isCallExpression(node)&&node.expression.getText(source)==='copy') {
        placeholders.clear();const value=text(node.arguments[0]);
        if(/[А-Яа-яЁё]/.test(value)) {
          const id=`ГАЗЕТА-${String(++a).padStart(3,'0')}`;
          articles+=`${id} — ${label}, текстовая вставка\n\nТЕКСТ:\n${value}\n\n${'—'.repeat(45)}\n\n`;
          manifest.screens.push({id,source:relative,line:source.getLineAndCharacterOfPosition(node.getStart()).line+1,text:value,placeholders:Object.fromEntries(placeholders)});
        }
        return;
      }
      if(ts.isCallExpression(node)&&ts.isPropertyAccessExpression(node.expression)&&node.expression.name.text==='message') {
        placeholders.clear();const value=text(node.arguments[0]);
        if(/[А-Яа-яЁё]/.test(value)) {
          const id=`СОБЫТИЕ-${String(++n).padStart(3,'0')}`;
          notices+=`${id} — ${label}\n\nТЕКСТ:\n${value}\n\n${'—'.repeat(45)}\n\n`;
          manifest.screens.push({id,source:relative,line:source.getLineAndCharacterOfPosition(node.getStart()).line+1,text:value,placeholders:Object.fromEntries(placeholders)});
        }
        return;
      }
      if(file==='guest-experience'&&(ts.isStringLiteral(node)||ts.isNoSubstitutionTemplateLiteral(node))&&/[А-Яа-яЁё]/.test(node.text)) {
        const id=`СОБЫТИЕ-${String(++n).padStart(3,'0')}`;
        notices+=`${id} — ${label}\n\nТЕКСТ:\n${node.text}\n\n${'—'.repeat(45)}\n\n`;
        manifest.screens.push({id,source:relative,line:source.getLineAndCharacterOfPosition(node.getStart()).line+1,text:node.text});
      }
      ts.forEachChild(node,collect);
    }
    collect(source);
  }
  save('07 Газетные события.txt',articles);
  save('08 Уведомления и отзывы.txt',notices);
  return {articles:a,notices:n};
}
