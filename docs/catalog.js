'use strict';
// Local readers. Expected fields are allowlisted before rendering or storage.
function parseCSV(text) {
  const rows = [];
  let row = [], value = '', quoted = false, closed = false;
  for (let i = 0; i <= text.length; i++) {
    const ch = text[i] ?? '\n';
    if (quoted) {
      if (ch !== '"') value += ch;
      else if (text[i+1] === '"') { value += '"'; i++; }
      else { quoted = false; closed = true; }
    } else if (ch === ',' || ch === '\n' || ch === '\r') {
      row.push(value.trim());
      if (row.length > 32) throw Error();
      value = ''; closed = false;
      if (ch !== ',') {
        if (row.some(Boolean)) rows.push(row);
        if (rows.length > 1001) throw Error();
        row = [];
        if (ch === '\r' && text[i+1] === '\n') i++;
      }
    } else if (ch === '"' && !value && !closed) quoted = true;
    else if (closed || ch === '"') throw Error();
    else value += ch;
  }
  if (quoted) throw Error();
  const header = rows.shift();
  if (!header || !header.includes('id') || !header.includes('title') ||
      header.some(k=>!k) || new Set(header).size !== header.length) throw Error();
  return rows.map(fields=>{
    if (fields.length !== header.length) throw Error();
    return Object.fromEntries(header.map((k,i)=>[k,fields[i]]));
  });
}

function affirmative(code) {
  return /^runs?(?:\s*[/&]\s*|\s+and\s+|\s+)drives?$/i.test(code);
}

function parseCatalog(text,csv) {
  text = text.replace(/^\uFEFF/,'');
  const rows = csv ? parseCSV(text) : JSON.parse(text);
  if (!Array.isArray(rows) || !rows.length || rows.length > 1000) throw Error();
  const seen = new Set();
  return rows.map(row=>{
    function field(key) {
      const v = row[key] ?? '';
      if (typeof v !== 'string' || v.length > 250) throw Error();
      return v.trim();
    }
    function numeric(key,max,min=0) {
      const raw = row[key];
      if (raw == null || raw === '') return null;
      if (typeof raw !== 'number' && !(typeof raw === 'string' && /^\d+(\.\d{1,2})?$/.test(raw))) throw Error();
      const n = Number(raw);
      if (!Number.isFinite(n) || n < min || n > max || Math.abs(n*100-Math.round(n*100))>1e-6) throw Error();
      return n;
    }
    const id=field('id'), title=field('title'), year=numeric('year',2035,1980);
    if (!/^[\w-]{1,40}$/.test(id) || seen.has(id) || !title || (year && !Number.isInteger(year))) throw Error();
    seen.add(id);
    return {id,title,year,km:numeric('_mileage_km',1000000),start:field('start_code'),
      damage:[field('primary_damage'),field('loss_type')].filter(Boolean).join(' · ').slice(0,250),
      price:numeric('bid',10000000) ?? 0, repair:numeric('repair',10000000) ?? 0};
  });
}

function assess({year,km,start,damage}) {
  let score=0, max=0, known=0;
  function add(points,weight) {score+=points;max+=weight;known++;}
  if(year) add(year>=2018?10:year>=2017?8.5:year>=2016?7:year>=2014?5:3,10);
  if(km>0) add(km<=50000?15:km<=100000?12.75:km<=150000?10.5:km<=200000?7.5:km<=250000?3.75:0,15);
  if(start) add(affirmative(start)?10:/^(starts|runs|engine starts|engine runs|starts only)$/i.test(start)?6:0,10);
  if(damage) add(/minor|hail|царап|град|scratch|dent/i.test(damage)?15:/rear|зад/i.test(damage)?9:/side|бок/i.test(damage)?7.2:/front|перед/i.test(damage)?6:3,15);
  const flags=[];
  let risk=0;
  function flag(test,points,en,ru) {
    if(test) {risk+=points;flags.push([en,ru]);}
  }
  flag(/\b(flood|water)\b|затоп|утоплен/i.test(damage),55,'Water exposure','Вода');
  flag(/\b(fire|burn)\b|пожар|возгоран/i.test(damage),55,'Fire','Пожар');
  flag(/\b(frame|unibody)\b|лонжерон|геометри|структурн/i.test(damage),35,'Structure','Геометрия');
  flag(/(airbag|подушк)/i.test(damage) && /deploy|сработ|раскрыл/i.test(damage),35,'Airbags','Подушки');
  flag(/engine damage|transmission damage|повреждение двигателя/i.test(damage),25,'Powertrain','Мотор или КПП');
  flag(/suspension damage|повреждение подвески/i.test(damage),20,'Suspension','Подвеска');
  flag(/stationary|не запуска/i.test(start),20,'Stationary','Не на ходу');
  return {score:max?Math.round(100*score/max):null,coverage:Math.round(known*100/6),
    flags,level:risk>=70?3:risk>=45?2:risk>=20?1:0};
}
