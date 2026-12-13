// Isolated development-browser test. No normal save slots or user volume preferences.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {createRequire} from 'node:module';
import {park,place} from '../tests/fixtures.mjs';
import {parseSave} from '../lib/game/simulation.ts';
const {chromium}=createRequire(import.meta.url)(process.env.PLAYWRIGHT_PATH||'C:/Users/User/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const out='outputs/audio-20261023';fs.mkdirSync(out,{recursive:true});
const browser=await chromium.launch({channel:'msedge',headless:true,args:['--enable-unsafe-swiftshader']});
const context=await browser.newContext({viewport:{width:1440,height:1000}});
await context.addInitScript(()=>{
  window.__contexts=[];
  const Original=window.AudioContext;
  window.AudioContext=class extends Original {
    constructor(options){super(options);this.voices=[];this.meters=[];window.__contexts.push(this);}
    createBufferSource(){const node=super.createBufferSource(),start=node.start.bind(node),stop=node.stop.bind(node);this.voices.push(node);node.start=(...args)=>{node.began=true;return start(...args);};node.stop=(...args)=>{node.ended=true;return stop(...args);};node.addEventListener('ended',()=>{node.ended=true;});return node;}
    createDynamicsCompressor(){const node=super.createDynamicsCompressor(),meter=super.createAnalyser();meter.fftSize=2048;node.connect(meter);this.meters.push(meter);return node;}
  };
});
const page=await context.newPage(),requests=[],errors=[];
page.on('request',r=>{if(r.url().includes('/audio/')&&r.url().endsWith('.ogg'))requests.push(r.url());});
page.on('pageerror',e=>errors.push(e.message));
const active=()=>page.evaluate(()=>window.__contexts.at(-1)?.voices.filter(s=>s.began&&!s.ended).map(s=>s.buffer.duration));
const measure=()=>page.evaluate(()=>{const ctx=window.__contexts.at(-1),data=new Float32Array(2048);ctx.meters[0].getFloatTimeDomainData(data);return {state:ctx.state,rms:Math.sqrt(data.reduce((v,s)=>v+s*s,0)/data.length),peak:Math.max(...data.map(Math.abs))};});
const sim=park();sim.state.mission=14;sim.state.tutorial={briefed:14,page:0};sim.state.ghost=true;sim.state.challenge.campaign.phase='endless';sim.state.cash=200000;
place(sim,'entrance',12,19);place(sim,'hall',11,15,'underground');
sim.state.challenge.world={kind:'tiles',base:'legacy',cells:[]};
const passed=[];
async function load(state){parseSave(JSON.stringify(state));await page.locator('input[type=file]').setInputFiles({name:'qa-audio.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(state))});await page.locator('.main-menu').waitFor({state:'hidden',timeout:120000});await page.getByRole('button',{name:'Пауза',exact:true}).click();}
try{
  await page.goto('http://localhost:3000/?qa=1&run=audio-20261023',{waitUntil:'domcontentloaded',timeout:120000});
  await page.waitForFunction(()=>performance.getEntriesByName('island:menu-ready').length>0,null,{timeout:120000});
  assert.equal(await page.evaluate(()=>window.__contexts.length),0);assert.equal(requests.length,0);passed.push('no audio context or download before interaction');
  await page.getByRole('button',{name:'Звук',exact:true}).click();
  await page.waitForFunction(()=>window.__contexts.at(-1)?.voices.filter(s=>s.began&&!s.ended).length===2,null,{timeout:30000});
  await page.waitForTimeout(3600);const surface=await measure();assert.equal(surface.state,'running');assert.ok(surface.rms>.001);assert.ok(surface.peak<1);assert.equal(requests.length,2);passed.push('surface music and nature decode and produce audio');
  await page.getByRole('slider',{name:'Музыка',exact:true}).fill('31');
  await page.getByRole('checkbox',{name:'Без звука',exact:true}).check();
  await page.waitForFunction(()=>window.__contexts.at(-1).state==='suspended');
  await page.reload({waitUntil:'domcontentloaded'});await page.waitForFunction(()=>performance.getEntriesByName('island:menu-ready').length>0,null,{timeout:120000});await page.getByRole('button',{name:'Звук',exact:true}).click();
  assert.equal(await page.getByRole('slider',{name:'Музыка',exact:true}).inputValue(),'31');assert.ok(await page.getByRole('checkbox',{name:'Без звука',exact:true}).isChecked());assert.equal(await page.evaluate(()=>window.__contexts.length),0);assert.equal(requests.length,2);passed.push('volume persists and stored mute prevents downloads');
  await page.getByRole('checkbox',{name:'Без звука',exact:true}).uncheck();
  await page.waitForFunction(()=>window.__contexts.at(-1)?.voices.filter(s=>s.began&&!s.ended).length===2);
  await page.getByRole('button',{name:'Вернуть стандартные',exact:true}).click();
  await page.screenshot({path:`${out}/sound-settings-ru.png`});
  await page.getByRole('combobox',{name:'Язык',exact:true}).selectOption('en');await page.getByRole('slider',{name:'Nature and ambience',exact:true}).waitFor();await page.screenshot({path:`${out}/sound-settings-en.png`});
  await page.locator('.language-control select').selectOption('ru');passed.push('Russian and English sound settings');
  await load(sim.state);await page.getByRole('tab',{name:'Подземелье',exact:true}).click();
  await page.waitForFunction(()=>window.__contexts.at(-1)?.voices.some(s=>!s.ended&&s.buffer?.duration===96),null,{timeout:30000});await page.waitForTimeout(3500);
  assert.deepEqual((await active()).sort((a,b)=>a-b),[48,96]);const underground=await measure();assert.ok(underground.rms>.001);passed.push('dungeon choir and cavern replace both surface stems');
  for(let i=0;i<6;i++){await page.getByRole('tab',{name:i%2?'Подземелье':'Поверхность',exact:true}).click();}
  await page.waitForTimeout(3500);assert.equal((await active()).length,2);assert.equal(await page.evaluate(()=>window.__contexts.length),1);passed.push('rapid switching keeps a single context and retires old loops');
  await page.getByTitle('Настройки и сохранения',{exact:true}).click();await page.getByRole('button',{name:'Звук',exact:true}).click();await page.getByRole('slider',{name:'Природа и окружение',exact:true}).waitFor();await page.keyboard.press('Escape');passed.push('sound settings reachable from game gear');
  await page.evaluate(()=>{Object.defineProperty(document,'hidden',{configurable:true,get:()=>true});document.dispatchEvent(new Event('visibilitychange'));});
  await page.waitForFunction(()=>window.__contexts.at(-1).state==='suspended');
  await page.evaluate(()=>{delete document.hidden;document.dispatchEvent(new Event('visibilitychange'));});await page.waitForFunction(()=>window.__contexts.at(-1).state==='running');passed.push('visibility events suspend and resume the real audio context');
  await page.getByRole('button',{name:'Главное меню',exact:true}).click();sim.state.tick=1600;await load(sim.state);await page.getByRole('tab',{name:'Поверхность',exact:true}).click();
  await page.waitForTimeout(4000);assert.ok(requests.some(u=>u.endsWith('shore-night.ogg')));assert.deepEqual((await active()).sort((a,b)=>a-b),[48,80]);passed.push('surface at night uses insects and surf');
  assert.deepEqual(errors,[]);assert.equal(new Set(requests).size,5);
  fs.writeFileSync(`${out}/browser.json`,JSON.stringify({passed,errors,surface,underground,requests},null,2));console.log(JSON.stringify({passed,errors,surface,underground},null,2));
}catch(error){await page.screenshot({path:`${out}/failure.png`}).catch(()=>{});console.log((await page.locator('body').innerText()).slice(-2500));console.log({errors,requests,active:await active()});throw error;}finally{await browser.close();}
