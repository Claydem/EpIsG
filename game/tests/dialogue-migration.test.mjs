import test from 'node:test';
import assert from 'node:assert/strict';
import {Simulation,parseSave} from '../lib/game/simulation.ts';
import {createCampaignState,campaignBriefings} from '../lib/game/campaign.ts';
import {setLanguage} from '../lib/game/i18n.ts';

test('saved briefing cursors clamp shortened scripts and preserve valid pages in extended scripts',()=>{
  for(const [mission,oldPage] of [[1,2],[6,3],[12,3],[13,3],[14,3]]) {
    const s=createCampaignState('challenging');s.started=true;s.mission=mission;s.tutorial={briefed:mission-1,page:oldPage};
    if(mission>=11){s.challenge.campaign.phase='rebuild';s.ghost=true;}
    const buildings=structuredClone(s.buildings),cash=s.cash;
    const loaded=parseSave(JSON.stringify(s));assert.equal(loaded.tutorial.page,Math.min(oldPage,campaignBriefings(loaded).length-1));
    assert.deepEqual(loaded.buildings,buildings);assert.equal(loaded.cash,cash);assert.equal(loaded.mission,mission);
    const sim=new Simulation(loaded);
    for(let i=loaded.tutorial.page;i<campaignBriefings(loaded).length;i++)sim.advanceBriefing();
    assert.equal(sim.state.tutorial.briefed,mission>=11?14:mission);assert.equal(sim.state.tutorial.page,0);
    const corrupt=structuredClone(s);corrupt.tutorial.page=99;assert.throws(()=>parseSave(JSON.stringify(corrupt)));
  }
});

test('revised chapter scripts render in both locales, and the trustees speak before the ghost returns',()=>{
  try{for(const language of ['ru','en']){setLanguage(language);const s=createCampaignState('standard');
    for(let mission=0;mission<=14;mission++){s.mission=mission;const pages=campaignBriefings(s);assert.ok(pages.length>0);
      for(const p of pages){assert.ok(p.title&&p.text);assert.ok(p.text.length<720,'keep dialogue pages readable');if(language==='en')assert.doesNotMatch(p.text+p.title,/[А-Яа-яЁёІіЇїЄєҐґ]/);}
      if(mission===10)assert.ok(pages.every(p=>p.speaker==='foundation'));
      if(mission===11)assert.ok(pages.every(p=>p.speaker!=='foundation'));
    }
  }}finally{setLanguage('ru');}
});
