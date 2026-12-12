document.body.classList.add('js-ready');
document.body.dataset.activeLang=document.documentElement.lang;
const langOf=el=>el.closest('.review-page')?.lang||'ru';
const fmt=(n,lang)=>new Intl.NumberFormat(lang==='en'?'en-US':'ru-RU',{maximumFractionDigits:0}).format(n);
function contribution(acquisition){return {direct:5400-4200-acquisition,channel:5000-4200-200};}
function renderMargin(){document.querySelectorAll('.margin-widget').forEach(w=>{
  const lang=langOf(w),en=lang==='en',value=Number(w.querySelector('input').value),v=contribution(value),delta=v.channel-v.direct;
  w.querySelector('[data-acquisition-value]').textContent=fmt(value,lang);w.querySelector('[data-direct-margin]').textContent=fmt(v.direct,lang);w.querySelector('[data-channel-margin]').textContent=fmt(v.channel,lang);
  w.querySelector('.margin-explanation').textContent=delta===0?(en?'The two orders contribute equally in this model.':'В этой модели вклад двух заказов одинаков.'):(en?(delta>0?'The coordinated order contributes ':'The direct order contributes ')+fmt(Math.abs(delta),lang)+' more in this model.':(delta>0?'Заказ через координатора даёт на ':'Прямой заказ даёт на ')+fmt(Math.abs(delta),lang)+' больше в этой модели.');
});}
document.querySelectorAll('.acquisition-slider').forEach(input=>input.addEventListener('input',()=>{document.querySelectorAll('.acquisition-slider').forEach(other=>other.value=input.value);renderMargin();}));renderMargin();
function drawMetric(chart,metric){
  const lang=langOf(chart),en=lang==='en';
  chart.querySelectorAll('.metric-row').forEach(r=>{
    const value=Number(r.dataset[metric==='production'?'output':'turnover']),width=Math.abs(value)/6*50;
    const bar=r.querySelector('.metric-fill');bar.style.left=(value<0?50-width:50)+'%';bar.style.width=width+'%';bar.style.background=value<0?'#ab554a':'#6c365f';bar.style.borderLeft=value===0?'2px solid #6c365f':'0';
    r.querySelector('.metric-number').textContent=(value>0?'+':'')+value.toFixed(1).replace('.',en?'.':',')+'%';
  });chart.dataset.activeMetric=metric;chart.querySelector('.metric-bars').setAttribute('aria-label',en?(metric==='production'?'Output changes':'Turnover changes'):(metric==='production'?'Изменение объёма производства':'Изменение оборота'));chart.querySelectorAll('[data-metric]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.metric===metric)));
}
document.querySelectorAll('.number-chart').forEach(chart=>{chart.querySelectorAll('[data-metric]').forEach(b=>b.addEventListener('click',()=>drawMetric(chart,b.dataset.metric)));drawMetric(chart,'production');});
const forms=[...document.querySelectorAll('.request-form')];
const example={ru:['Корпус насоса, ревизия B; материал и чертёж по согласованной спецификации','100 шт., одна партия','Размерный контроль по чертежу; протокол приёмки партии','Согласовать дату; приёмка на складе покупателя','Менеджер покупателя и инженер поставщика; изменение подтвердить письменно','Ревизия B, спецификация, протокол и подтверждённые условия','Запросить цену за штуку в согласованной валюте; отдельно НДС и доставку','Запросить график оплаты, событие начала срока и дату действия цены'],en:['Pump housing, revision B; material and drawing per agreed specification','100 units, one batch','Dimensional inspection against the drawing; batch acceptance report','Agree the date; acceptance at the buyer’s warehouse','Buyer’s manager and supplier’s engineer; confirm changes in writing','Revision B, specification, acceptance record and confirmed terms','Request unit price in the agreed currency; separate VAT and delivery','Request payment schedule, term-start event and quotation validity']};
function updateForm(form){
  const lang=langOf(form),en=lang==='en',fields=[...form.querySelectorAll('textarea')],values=fields.map(f=>[f.parentElement.childNodes[0].textContent.trim(),f.value.trim()]),done=values.filter(x=>x[1]).length,scope=form.closest('.i5-reader-body');
  scope.querySelector('.form-status').textContent=en?done+' of '+fields.length+' fields completed. This is a completeness check, not an accepted order.':'Заполнено '+done+' из '+fields.length+' полей. Это проверка полноты, не подтверждение заказа.';
  scope.querySelector('.request-output').textContent=values.map(([label,value])=>label+': '+(value||(en?'[clarify]':'[уточнить]'))).join('\n\n');form.querySelector('[data-action=example]').disabled=done>0;
}
function syncForms(source){const vals={};source.querySelectorAll('textarea').forEach(t=>vals[t.name]=t.value);forms.forEach(f=>{f.querySelectorAll('textarea').forEach(t=>t.value=vals[t.name]||'');updateForm(f);});}
forms.forEach(form=>{
  const scope=form.closest('.i5-reader-body'),en=langOf(form)==='en';
  form.addEventListener('submit',e=>e.preventDefault());form.addEventListener('input',()=>syncForms(form));form.addEventListener('reset',()=>setTimeout(()=>syncForms(form),0));
  form.querySelector('[data-action=example]').addEventListener('click',()=>{if([...form.querySelectorAll('textarea')].some(t=>t.value.trim()))return;form.querySelectorAll('textarea').forEach((t,i)=>t.value=example[en?'en':'ru'][i]);syncForms(form);scope.querySelector('.form-status').textContent=en?'Illustrative example loaded. Edit the values before using the request.':'Загружен условный пример. Перед использованием измените значения под свою задачу.';});
  form.querySelector('[data-action=copy]').addEventListener('click',async()=>{const out=scope.querySelector('.request-output'),status=scope.querySelector('.form-status');try{await navigator.clipboard.writeText(out.textContent);status.textContent=en?'Request copied. Nothing was sent.':'Заявка скопирована. Отправки не было.';}catch{out.focus();const s=getSelection(),r=document.createRange();r.selectNodeContents(out);s.removeAllRanges();s.addRange(r);status.textContent=en?'Text selected. Copy it with Ctrl+C or your device’s copy command.':'Текст выделен. Скопируйте его сочетанием Ctrl+C или командой вашего устройства.';}});
  form.querySelector('[data-action=download]').addEventListener('click',()=>{const blob=new Blob(['\ufeff'+scope.querySelector('.request-output').textContent],{type:'text/plain;charset=utf-8'}),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='Bornot2B-Request-'+(en?'EN':'RU')+'.txt';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);scope.querySelector('.form-status').textContent=en?'Text file prepared for download. Nothing was sent.':'Текстовый файл подготовлен к скачиванию. Отправки не было.';});updateForm(form);
});

// Keep a reader's work when switching between the two permanent URLs.
const memory={get(key){try{return JSON.parse(sessionStorage.getItem('bornot2b.issue07.'+key));}catch{return null;}},set(key,value){try{sessionStorage.setItem('bornot2b.issue07.'+key,JSON.stringify(value));}catch{}}};
const savedMargin=memory.get('margin');
document.querySelectorAll('.acquisition-slider').forEach(input=>{if(typeof savedMargin==='number'&&savedMargin>=0&&savedMargin<=1400)input.value=savedMargin;input.addEventListener('input',()=>memory.set('margin',Number(input.value)));});renderMargin();
const savedMetric=memory.get('metric');document.querySelectorAll('.number-chart').forEach(chart=>{if(['production','turnover'].includes(savedMetric))drawMetric(chart,savedMetric);chart.querySelectorAll('[data-metric]').forEach(button=>button.addEventListener('click',()=>memory.set('metric',button.dataset.metric)));});
forms.forEach(form=>{const values=memory.get('request');if(values&&typeof values==='object'){form.querySelectorAll('textarea').forEach(t=>{if(typeof values[t.name]==='string')t.value=values[t.name];});updateForm(form);}const persist=()=>{const v={};form.querySelectorAll('textarea').forEach(t=>v[t.name]=t.value);memory.set('request',v);};form.addEventListener('input',persist);form.addEventListener('reset',()=>setTimeout(persist,0));form.querySelector('[data-action=example]').addEventListener('click',persist);});
