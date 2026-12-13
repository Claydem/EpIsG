import type {Simulation} from './simulation.ts';
export const MENTOR_COMMENT_LINES={
  profit:[['Счета оплачены, а деньги остались. Вот это уже похоже на управление.','The bills are paid and there is money left. Now that looks like management.'],['Приличный вечер. Постарайтесь завтра не раздать всё обратно.','A respectable evening. Try not to give it all back tomorrow.']],
  loss:[['Сегодня остров отдыхал за ваш счёт. Завтра пусть попробует заработать.','Today the island enjoyed itself at your expense. Tomorrow, let it try earning something.'],['Расходы проявили завидный аппетит. Проверьте, кто здесь кормит кого.','The expenses have quite an appetite. Check who is feeding whom.']],
  storm:[['Берег ещё на месте. Иногда это уже хороший итог дня.','The shore is still there. Sometimes that is a good result in itself.']],
  project:[['Внушительно. Теперь заставьте эту красоту оплачивать собственное содержание.','Impressive. Now make this beauty pay for its own upkeep.']],
} as const;
export function mentorComment(sim:Simulation,kind:keyof typeof MENTOR_COMMENT_LINES) {
  const s=sim.state,c=s.challenge.campaign;
  if(!s.ghost||s.tutorial.briefed<14||c.commentsMuted||c.commentDay===sim.day)return;
  const variants=MENTOR_COMMENT_LINES[kind],index=(c.commentSequence??0)%variants.length,[ru,en]=variants[index];
  c.commentSequence=(c.commentSequence??0)+1;c.commentDay=sim.day;c.ghostComment={ru,en};
}
