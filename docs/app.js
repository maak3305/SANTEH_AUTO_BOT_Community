'use strict';
const $ = id => document.getElementById(id);
let ru = navigator.language.toLowerCase().startsWith('ru');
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
const offers = samples.map(row => row.slice(-2));
const number = n => n.toLocaleString(ru ? 'ru-RU' : 'en-US');
const usd = cents => (cents/100).toLocaleString(ru ? 'ru-RU':'en-US',{style:'currency',currency:'USD',currencyDisplay:'narrowSymbol'});
const translations = [...document.querySelectorAll('[data-ru]')].map(el => [el,el.textContent]);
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
function cards() {
  $('cars').innerHTML = samples.map(([en,russian,year,km,start,damage,damageRu,score,coverage],i) => {
    if ($('drive').checked && i!==0) return '';
    const status = start===null ? t('Start unknown','Запуск неизвестен') : i===1 ? t(start,'Не на ходу') : start;
    return `<button class="car" data-index="${i}" aria-pressed="${selected===i}">
      <span class="art"><span class="line"><span class="tag">DEMO-0${i+1}</span><span class="check">${selected===i?'✓':''}</span></span>${carArt(i)}</span>
      <span class="info"><span class="title">${year} · ${t(en,russian)}</span>
      <span class="facts">${km ? number(km)+t(' km',' км') : t('Mileage unknown','Пробег неизвестен')} · ${status}</span>
      <span class="metrics"><span>${t('Condition','Оценка')}<b>${score}/100</b></span><span>${t('Coverage','Полнота')}<b>${coverage}%</b></span></span>
      <span class="damage">${t(damage,damageRu)}</span>
      <span class="risk ${i===1?'critical':''}">${i===1?t('Critical risk','Критический риск'):t('Unknown risk','Риск неизвестен')}</span></span></button>`;
  }).join('');
  $('count').textContent = $('drive').checked?'1/3':'3/3';
  $('selection').textContent = 'DEMO-0'+(selected+1)+' · '+samples[selected][ru?1:0];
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
  $('balance').classList.toggle('warn',valid && total>budget);
}
function choose(index) {
  selected=index;
  [$('price').value,$('repair').value]=offers[index];
  cards();
  calculate();
}
function render() {
  document.documentElement.lang=ru?'ru':'en';
  document.title=t('Compare auction lots','Сравнение лотов')+' · SANTEH Auto';
  translations.forEach(([el,en])=>el.textContent=t(en,el.dataset.ru));
  $('lang').textContent=t('RU','EN');
  $('cars').ariaLabel=t('Lots','Лоты');
  inputs.forEach(([key,en,russian])=>$(key+'Label').textContent=t(en,russian));
  cards();
  calculate();
}
$('fields').innerHTML=inputs.map(([key,,,value])=>`<label><span id="${key}Label"></span><input id="${key}" required type="number" inputmode="decimal" min="0" max="${key==='percent'?100:10000000}" step="0.01" value="${value}"></label>`).join('');
$('lang').onclick=()=>{ru=!ru;render()};
$('cars').onclick=e=>{
  const card=e.target.closest('button');
  if(!card) return;
  choose(Number(card.dataset.index));
  document.querySelector('.car[aria-pressed=true]').focus({preventScroll:true});
};
$('drive').onchange=()=>choose($('drive').checked?0:selected);
$('fields').oninput=()=>{
  offers[selected]=[$('price').value,$('repair').value];
  calculate();
};
$('reset').onclick=()=>{
  inputs.forEach(([key,,,value])=>$(key).value=value);
  samples.forEach((s,i)=>offers[i]=s.slice(-2));
  choose(selected);
};
render();
