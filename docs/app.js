'use strict';
const $ = id => document.getElementById(id);
let ru = document.documentElement.lang === 'ru';
const t = (en, russian) => ru ? russian : en;
const samples = [
  ['Sedan','Седан',2020,60000,'Run & Drive','Minor dents','Вмятины',96,67,4000,1000],
  ['SUV','Внедорожник',2018,120000,'Stationary','Flood','Затопление',47,67,3200,5000],
  ['Wagon','Универсал',2019,null,null,'Front end','Передняя часть',64,33,3800,2500]
];
const inputs = [
  ['budget','Budget','Бюджет',15000],['price','Your bid','Твоя ставка',4000],
  ['fee','Fixed fee','Фикс. сбор',500],['percent','Fee (%)','Комиссия (%)',3],
  ['shipping','Shipping incl. port','Доставка и порт',2300],['customs','Customs','Таможня',5000],
  ['repair','Repairs','Ремонт',1000],['other','Other costs','Прочее',0]
];
let selected = 0;
const demos=samples.map((r,i)=>({id:'DEMO-'+(i+1),title:r[0],year:r[2],km:r[3],
  start:r[4]||'',damage:r[5],price:r[9],repair:r[10]}));
let lots=demos, offers=[], page=0, favoritesOnly=false;
const storageKey='santeh-favorites-v3';
let favorites=[];
try {
  const saved=localStorage.getItem(storageKey);
  if(saved) favorites=parseCatalog(saved,false);
} catch { favorites=[]; }
const keyOf=lot=>JSON.stringify([lot.id,lot.title,lot.year,lot.km,lot.damage,lot.start]);
const starred=lot=>favorites.some(f=>keyOf(f)===keyOf(lot));
function toggleFavorite(lot) {
  const changed=starred(lot)?favorites.filter(f=>keyOf(f)!==keyOf(lot)):[...favorites.filter(f=>f.id!==lot.id),lot];
  try {
    if(changed.length>1000) throw Error();
    const rows=changed.map(x=>({id:x.id,title:x.title,year:x.year,_mileage_km:x.km,
      start_code:x.start,primary_damage:x.damage,bid:x.price,repair:x.repair}));
    if(changed.length) localStorage.setItem(storageKey,JSON.stringify(rows));
    else localStorage.removeItem(storageKey);
    favorites=changed;
    $('status').textContent=t('Favorites saved on this device.','Избранное сохранено на устройстве.');
    if(favoritesOnly) load(favorites);
    else cards();
  } catch { $('status').textContent=t('Cannot save favorites here.','Не удалось сохранить избранное.'); }
}
const number = n => n.toLocaleString(ru ? 'ru-RU' : 'en-US');
const usd = cents => (cents/100).toLocaleString(ru ? 'ru-RU':'en-US',{style:'currency',currency:'USD',currencyDisplay:'narrowSymbol'});
const translations = [...document.querySelectorAll('[data-ru],[data-en]')].map(el =>
  [el, el.dataset.en ?? el.textContent, el.dataset.ru ?? el.textContent]);
function carArt(i) {
  const colors = ['#b2d8fa','#ffb18e','#b3ddd0'];
  const roof = ['M19 75L29 62 64 58Q90 34 116 33L162 34Q178 35 212 59L268 69 282 81',
    'M16 78L23 38 38 31 164 31Q177 32 213 59L270 63 282 75',
    'M17 76L26 47 45 37 167 37Q179 38 212 60L268 68 282 80'][i];
  const windows = ['M75 58Q98 37 118 37H128V58Z','M32 39H126V56H28Z','M35 48L50 42H126V58H32Z'][i];
  const wheels = [66,234].map(x => `<g transform="translate(${x} 94)"><circle r="23" fill="#10212a" stroke="#79909b"/><circle r="15" fill="#8ca3ae" stroke="#e0edf1" stroke-width="2"/>${[0,60,120].map(a=>`<path d="M0 -13V13" transform="rotate(${a})" stroke="#263c46" stroke-width="6"/>`).join('')}<circle r="4" fill="white"/></g>`).join('');
  return `<svg viewBox="0 0 300 135" aria-hidden="true">
    <ellipse cx="149" cy="116" rx="135" ry="5" fill="#091419" opacity=".58"/>
    <path d="${roof}L286 97 269 101H29L13 94Z" fill="${colors[i]}" stroke="#e3f2f6" stroke-width="1.5"/>
    <path d="M15 83L284 80 285 96 270 101H30L14 95Z" fill="#10212a" opacity=".26"/>
    <path d="${windows} M134 ${i===2?42:38}H162Q175 38 202 59H134Z" fill="#18323f"/>
    <path d="M134 62V95M199 62L203 94M97 94H199M97 62L94 90" fill="none" stroke="#253945" opacity=".56"/>
    <path d="M109 67h12m60 0h12" stroke="#203947" stroke-width="3"/>
    <path d="M17 73h19l4 7H16Z" fill="#fa664a"/><path d="M253 74h21l7 7h-19Z" fill="#fffada"/>
    <path d="M21 87H278" stroke="#fff" opacity=".38"/>${wheels}</svg>`;
}
function visible() {
  return lots.map((x,i)=>i).filter(i=>!$('drive').checked || affirmative(lots[i].start));
}
function load(rows) {
  lots=rows;
  offers=rows.map(x=>[x.price,x.repair]);
  $('drive').checked=false;
  $('stars').setAttribute('aria-pressed',String(favoritesOnly));
  page=0;
  choose(rows.length?0:-1);
}
function cards() {
  const matching=visible();
  const ids=matching.slice(page*3,page*3+3);
  $('cars').replaceChildren();
  $('pager').hidden=matching.length<=3;
  $('page').textContent=(page+1)+' / '+Math.ceil(matching.length/3);
  $('back').disabled=page===0;
  $('next').disabled=(page+1)*3>=matching.length;
  $('count').textContent=matching.length+'/'+lots.length;
  $('clear').hidden=!favorites.length;
  $('stars').textContent=t('★ Favorites','★ Избранное')+' ('+favorites.length+')';
  for(const el of document.querySelectorAll('.calc,.analysis,.report')) el.hidden=!ids.length;
  if(!ids.length) {
    $('cars').textContent=t('No matches. Try Samples or change the filter.','Нет лотов. Открой примеры или измени фильтр.');
    return;
  }
  for(const i of ids) {
    const lot=lots[i], info=assess(lot);
    const demo=lots===demos;
    const name=demo && ru?samples[i][1]:lot.title;
    const start=demo && ru && i===1?'Не на ходу':lot.start;
    const damage=demo && ru?samples[i][6]:lot.damage;
    const div=document.createElement('div');
    div.className='tile';
    div.innerHTML=`<button class="car" data-index="${i}" aria-pressed="${selected===i}">
      <span class="art"><span class="line"><span class="tag"></span><span class="check">${selected===i?'✓':''}</span></span>${carArt(demo?i:0)}</span>
      <span class="info"><span class="title"></span><span class="facts"></span>
      <span class="metrics"><span>${t('Condition','Оценка')}<b>${info.score??'—'}/100</b></span><span>${t('Coverage','Полнота')}<b>${info.coverage}%</b></span></span>
      <span class="damage"></span><span class="risk ${info.level>=2?'critical':''}"></span></span></button>
      <button class="star" data-favorite="${i}" aria-pressed="${starred(lot)}">${starred(lot)?'★':'☆'}</button>`;
    // All imported strings are written as text, never as markup.
    const put=(cls,value)=>div.querySelector('.'+cls).textContent=value;
    put('tag',lot.id);
    put('title',[lot.year,name].filter(Boolean).join(' · '));
    put('facts',(lot.km!=null?number(lot.km)+t(' km',' км'):t('Mileage unknown','Пробег неизвестен'))+' · '+(start||t('Start unknown','Запуск неизвестен')));
    put('damage',damage||t('Damage unknown','Повреждения неизвестны'));
    const levels=[t('Unknown risk','Риск неизвестен'),t('Review','Проверить'),t('High risk','Высокий риск'),t('Critical risk','Критический риск')];
    put('risk',[levels[info.level],...info.flags.map(pair=>t(...pair))].join(' · '));
    div.querySelector('.star').setAttribute('aria-label',t('Favorite ','В избранное ')+lot.id);
    $('cars').append(div);
    if(i===selected) {
      $('selection').textContent=lot.id+' · '+name;
      $('lotTitle').textContent=name;
    }
  }
}
function calculate() {
  const valid = inputs.every(([key]) => $(key).validity.valid);
  const read = key => Math.round($(key).valueAsNumber*100);
  const budget=read('budget'), rate=read('percent');
  const fixed=['fee','shipping','customs','repair','other'].reduce((sum,key)=>sum+read(key),0);
  // Whole cents, including the fee. Search for the highest affordable cent.
  const cost = price => fixed + price + Math.round(price*rate/10000);
  const total=cost(read('price'));
  const feasible=valid && fixed<=budget;
  let lo=0, hi=budget;
  while(feasible && lo<hi) {
    const mid=Math.ceil((lo+hi)/2);
    if(cost(mid)<=budget) lo=mid;
    else hi=mid-1;
  }
  $('bid').textContent=feasible?usd(lo):'—';
  $('total').textContent=valid?usd(total):'—';
  $('balance').textContent=valid?usd(Math.abs(budget-total)):'—';
  $('balanceLabel').textContent=valid && total>budget?t('Over budget','Превышение'):t('Remaining','Остаток');
  $('message').textContent=!valid?t('Use 0–10,000,000, up to 100% and two decimal places.','Значения от 0 до 10 000 000, комиссия до 100%, до двух знаков после запятой.')
    :!feasible?t('Fixed costs alone exceed your budget.','Даже без ставки расходы выше бюджета.')
    :t('Including the auction fee on your bid.','С учётом комиссии от ставки.');
  $('message').classList.toggle('warn',!feasible);
  breakdown(valid,read,total,cost);
  $('balance').classList.toggle('warn',valid && total>budget);
}
function choose(index) {
  selected=index;
  if(index>=0) [$('price').value,$('repair').value]=offers[index];
  cards();
  calculate();
}
function render() {
  document.documentElement.lang=ru?'ru':'en';
  document.title=t('Car auction bid calculator and import costs | SANTEH Auto',
    'Калькулятор ставки и расходов на авто из США | SANTEH Auto');
  routeLabels();
  translations.forEach(([el,en,russian])=>el.textContent=t(en,russian));
  $('lang').textContent=t('RU','EN');
  $('lang').href=t('ru.html','./');
  $('lang').hreflang=t('ru','en');
  document.querySelector('.brand').href=t('./','ru.html');
  $('back').setAttribute('aria-label',t('Previous','Назад'));
  $('next').setAttribute('aria-label',t('Next','Далее'));
  $('cars').ariaLabel=t('Lots','Лоты');
  inputs.forEach(([key,en,russian])=>$(key+'Label').textContent=t(en,russian));
  cards();
  calculate();
}
$('fields').innerHTML=inputs.map(([key,,,value])=>`<label><span id="${key}Label"></span><input id="${key}" required type="number" inputmode="decimal" min="0" max="${key==='percent'?100:10000000}" step="0.01" value="${value}"></label>`).join('');
$('lang').onclick=event=>{
  if(event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
  event.preventDefault();
  if(location.protocol !== 'file:') history.replaceState(null,'',$('lang').href);
  ru=!ru;
  $('status').textContent='';
  render();
};
$('cars').onclick=e=>{
  const card=e.target.closest('button');
  if(!card) return;
  if(card.dataset.favorite!==undefined) return toggleFavorite(lots[Number(card.dataset.favorite)]);
  choose(Number(card.dataset.index));
  document.querySelector('.car[aria-pressed=true]').focus({preventScroll:true});
};
$('drive').onchange=()=>{page=0;choose(visible()[0]??-1)};
$('fields').oninput=()=>{
  if(selected>=0) offers[selected]=[$('price').value,$('repair').value];
  calculate();
};
$('reset').onclick=()=>{
  inputs.forEach(([key,,,value])=>$(key).value=value);
  offers=lots.map(x=>[x.price,x.repair]);
  makeRoutes();
  choose(selected);
};
$('back').onclick=()=>choose(visible()[--page*3]);
$('next').onclick=()=>choose(visible()[++page*3]);
$('demo').onclick=()=>{favoritesOnly=false;catalog=demos;$('status').textContent='';load(demos)};
$('stars').onclick=()=>{
  favoritesOnly=!favoritesOnly;
  load(favoritesOnly?favorites:catalog);
};
$('clear').onclick=()=>{
  if(!confirm(t('Remove all saved lots?','Удалить все сохранённые лоты?'))) return;
  localStorage.removeItem(storageKey);
  favorites=[];
  if(favoritesOnly) load(favorites);
  else cards();
  $('status').textContent='';
};
let catalog=demos;
$('open').onclick=()=>$('file').click();
$('file').onchange=async()=>{
  const file=$('file').files[0];
  if(!file) return;
  $('file').value='';
  try {
    if(file.size>2097152 || !/\.(csv|json)$/i.test(file.name)) throw Error();
    catalog=parseCatalog(await file.text(),/\.csv$/i.test(file.name));
    favoritesOnly=false;
    load(catalog);
    $('status').textContent=t('Imported lots · ','Загружено лотов · ')+catalog.length;
  } catch {
    $('status').textContent=t('Check CSV or JSON. Use unique id and title, up to 1,000 rows and 2 MiB.','Проверь CSV или JSON. Нужны уникальный id и поле title, до 1 000 строк и 2 МиБ.');
  }
};
$('pdf').onclick=()=>window.print();
function makeRoutes() {
  $('routes').innerHTML=['Poland','Belarus'].map((country,i)=>`<div class="route">
    <label><span></span><input maxlength="32" required value="${country}"></label>
    <label><span></span><input type="number" min="0" max="10000000" step=".01" required value="${i?2300:1550}"></label>
    <label><span></span><input type="number" min="0" max="10000000" step=".01" required value="${i?5000:5400}"></label>
    <b></b></div>`).join('');
  routeLabels();
}
function routeLabels(){
  const labels=[t('Destination','Страна'),t('Shipping','Доставка'),t('Customs','Таможня')];
  document.querySelectorAll('.route span').forEach((el,i)=>el.textContent=labels[i%3]);
}
function breakdown(valid,read,total,cost) {
  $('chart').replaceChildren();
  $('pdf').disabled=!valid;
  if(valid) {
    const values=[['price',read('price')],['fee',read('fee')+total-cost(0)-read('price')],
      ...['shipping','customs','repair','other'].map(k=>[k,read(k)])];
    for(const [key,value] of values) {
      const row=document.createElement('div');
      row.className='bar';
      const label=key==='fee'?t('Fees','Сборы'):$(key+'Label').textContent;
      row.innerHTML=`<span>${label}</span><meter min="0" max="${total||1}" value="${value}" aria-label="${label}"></meter><b>${usd(value)}</b>`;
      $('chart').append(row);
    }
  }
  const totals=[...document.querySelectorAll('.route')].map(row=>{
    const [country,shipping,customs]=row.querySelectorAll('input');
    const ok=valid && country.value.trim() && shipping.validity.valid && customs.validity.valid;
    const amount=ok?total-read('shipping')-read('customs')+Math.round(shipping.valueAsNumber*100)+Math.round(customs.valueAsNumber*100):null;
    row.querySelector('b').textContent=ok?usd(amount):'—';
    return amount;
  });
  $('difference').textContent=totals.includes(null)?t('Check amounts and destinations.','Проверь суммы и направления.'):
    t('Difference at your bid · ','Разница при твоей ставке · ')+usd(Math.abs(totals[0]-totals[1]));
  $('pdf').disabled=!valid || totals.includes(null);
}
$('routes').oninput=calculate;
makeRoutes();
load(demos);
render();
