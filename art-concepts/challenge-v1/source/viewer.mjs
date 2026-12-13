import { Engine, Scene, ArcRotateCamera, Vector3, Color3, Color4, HemisphericLight, DirectionalLight, ShadowGenerator, MeshBuilder, StandardMaterial, SceneLoader } from '../../../game/node_modules/@babylonjs/core/index.js';
import '../../../game/node_modules/@babylonjs/core/Loading/Plugins/babylonFileLoader.js';
import { setupNewspaper } from './newspaper.mjs';
const $=id=>document.getElementById(id);
const canvas=$('render'), engine=new Engine(canvas,true), scene=new Scene(engine);
scene.clearColor=new Color4(.16,.19,.21,1);
const camera=new ArcRotateCamera('camera',Math.PI*.32,1.13,5,new Vector3(0,1,0),scene);camera.attachControl(canvas,true);camera.lowerRadiusLimit=.8;camera.upperRadiusLimit=24;camera.wheelDeltaPercentage=.025;camera.pinchDeltaPercentage=.015;camera.minZ=.05;
const ambient=new HemisphericLight('sky',new Vector3(0,1,0),scene);ambient.intensity=.72;ambient.groundColor=new Color3(.28,.29,.3);
const sun=new DirectionalLight('sun',new Vector3(-.45,-1,-.5),scene);sun.position.set(8,12,7);sun.intensity=1.25;
const shadows=new ShadowGenerator(1024,sun);shadows.useBlurExponentialShadowMap=true;shadows.blurKernel=16;shadows.setDarkness(.35);
const ground=MeshBuilder.CreateGround('studio-floor',{width:100,height:100},scene);ground.position.y=-.015;ground.receiveShadows=true;ground.isPickable=false;
const floorMat=new StandardMaterial('floor',scene);floorMat.diffuseColor=Color3.FromHexString('#535d63').toLinearSpace();floorMat.specularColor.set(0,0,0);ground.material=floorMat;
let loaded=null, category='journalists', token=0, current=null, bounds=null;
const {models}=await(await fetch('/catalogue.json')).json();
const atlas=await(await fetch('/sprites/atlas.json')).json();
await setupNewspaper(atlas);
const descriptions={journalists:'Іменовані суглоби й два GLB-кліпи: walk та inspect. Камера/блокнот/мікрофон — окрема геометрія.',infrastructure:'Модульна споруда у масштабі острова: 2 світові одиниці на клітину. Жодної економіки чи поведінки тут немає.',upgrades:'I — базова форма. II — додаткова функціональна деталь. III — помітне укріплення або розвинений ритуальний комплекс.',deities:'Окремий силует, камінь і стримана бронза. Статуї призначені для підземного шару.'};
const sheets=[['journalists-v1.png','Журналісти — додаткові персонажі','Зліва направо, зверху вниз: Леон Рід, Ніна Вольт, Віктор Грей, Ада Брукс, Ігор Стілл, Віра Кросс. Основний спосіб подачі подій — газети.'],['infrastructure-v1.png','Інфраструктура','Дамба, насосна, метеостанція; пресцентр, редакція, пляж; відкрита сцена, музей, герметичний вхід.'],['upgrades-v1.png','Рівні покращень','Рядки: кафе, генератор, ідол Ктулху. Стовпці: I, II, III.'],['deities-v1.png','Божества','Ктулху, Молох, Дагон.'],['effects-v1.png','Пакти, відгуки та негода','Перші два рядки — шість пактів; третій — нудьга, задоволення, повторні візити (квитки); четвертий — шторм, паводок, спека.'],['newspaper-illustrations-v1.png','Газетні ілюстрації','Зникнення гостей, податкові питання; наслідки шторму, відновлення острова. Текст набирається окремо й перекладається.']];
for(const [file,name,text] of sheets){const article=document.createElement('article');article.innerHTML=`<h2>${name}</h2><p>${text}</p><a href="/sprites/${file}" target="_blank">Відкрити PNG ↗</a><img loading="lazy" src="/sprites/${file}" alt="${name}">`;$('sheets-page').append(article);}
function reset(){if(!bounds)return;camera.setTarget(bounds.center);camera.alpha=Math.PI*.32;camera.beta=current?.category==='journalists'?1.36:1.05;camera.radius=bounds.radius;}
async function select(id){
 const mine=++token;current=models.find(m=>m.id===id);$('load-state').textContent='Завантаження…';
 if(loaded){for(const m of loaded.meshes)shadows.removeShadowCaster(m);loaded.dispose();loaded=null;}
 const next=await SceneLoader.LoadAssetContainerAsync('/',current.preview,scene);
 if(mine!==token){next.dispose();return;}loaded=next;next.addAllToScene();
 let min=new Vector3(Infinity,Infinity,Infinity),max=new Vector3(-Infinity,-Infinity,-Infinity);
 for(const m of next.meshes){m.computeWorldMatrix(true);if(!m.getTotalVertices())continue;const b=m.getBoundingInfo().boundingBox;min=Vector3.Minimize(min,b.minimumWorld);max=Vector3.Maximize(max,b.maximumWorld);m.receiveShadows=true;shadows.addShadowCaster(m);}
 const span=max.subtract(min), size=Math.max(span.x,span.y,span.z);bounds={center:min.add(max).scale(.5),radius:size*2.05};reset();
 $('name').textContent=current.name;$('description').textContent=descriptions[current.category];
 $('stats').innerHTML=`<dt>Трикутники</dt><dd>${current.triangles.toLocaleString('uk')}</dd><dt>Окремі частини</dt><dd>${current.meshes}</dd><dt>Габарит у клітинах</dt><dd>${current.footprint?.join(' × ')??'персонаж'}</dd>`;
 $('glb').href='/'+current.model;$('babylon').href='/'+current.preview;$('animate').disabled=!current.clips.length;
 const s=current.sprite,a=atlas[s.sheet];$('sprite').style.backgroundImage=`url('/sprites/${s.sheet}')`;
 if(a){const [x,y,w,h]=a.cells.find(c=>c.col===s.col&&c.row===s.row).rect;$('sprite-frame').style.aspectRatio=`${w}/${h}`;$('sprite').style.backgroundSize=`${a.width/w*100}% ${a.height/h*100}%`;$('sprite').style.backgroundPosition=`${a.width===w?0:x/(a.width-w)*100}% ${a.height===h?0:y/(a.height-h)*100}%`;}
 $('sheet-link').href='/sprites/'+s.sheet;
 $('load-state').textContent='3D-прототип · '+current.id;animate();
}
function animate(){if(!loaded)return;for(const n of [...loaded.transformNodes,...loaded.meshes]){scene.stopAnimation(n);if(n.animations.length){n.rotation.set(0,0,0);if($('animate').checked)scene.beginAnimation(n,0,30,true);}}}
function setCategory(next){category=next;document.querySelectorAll('nav button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.category===category)));$('sheets-page').hidden=category!=='sheets';$('newspapers-page').hidden=category!=='newspapers';const isModel=!['sheets','newspapers'].includes(category);$('model-page').style.display=isModel?'':'none';if(!isModel)return;const list=models.filter(m=>m.category===category);$('model').innerHTML=list.map(m=>`<option value="${m.id}">${m.name}</option>`).join('');select(list[0].id).catch(error);}
function error(e){$('load-state').textContent='Помилка: '+e.message;console.error(e);}
document.querySelectorAll('nav button').forEach(b=>b.addEventListener('click',()=>setCategory(b.dataset.category)));
$('model').addEventListener('change',()=>select($('model').value).catch(error));$('animate').addEventListener('change',animate);$('reset').addEventListener('click',reset);
new ResizeObserver(()=>engine.resize()).observe(canvas);engine.runRenderLoop(()=>{if(!['sheets','newspapers'].includes(category))scene.render();});setCategory('newspapers');
