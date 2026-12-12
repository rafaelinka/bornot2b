#!/usr/bin/env python3
"""Assemble an offline review from the journal's existing reader components.

This writes only editorial/issue-07 and an explicitly requested review output.
It neither changes public routes nor creates a publication date for a draft.
"""
from pathlib import Path
from html import escape as E
from lxml import html
import argparse, base64, json, math, re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SITE = ROOT / 'site'
parser = argparse.ArgumentParser()
parser.add_argument('--output', required=True)
args = parser.parse_args()
articles = sum([json.loads((HERE / f).read_text()) for f in ('articles-a.json', 'articles-b.json')], [])
briefs = json.loads((HERE / 'briefs.json').read_text())
assets = json.loads((HERE / 'assets.json').read_text())
template = html.fromstring((SITE / 'ru/issue-06/index.html').read_text())
header = html.tostring(template.xpath('//header')[0], encoding='unicode')
footer = html.tostring(template.xpath('//footer')[0], encoding='unicode')
bee = html.tostring(template.xpath('//span[@class="bee"]/svg')[0], encoding='unicode')
header = header.replace('/ru/issue-06/#contents', '#issue~contents').replace('/ru/issue-06/', '#issue').replace('Выпуск №06', 'Выпуск №07')
header = re.sub(r'<a[^>]*class="language-switch"[^>]*>.*?</a>', '<span class="draft-en" aria-label="Английская версия ещё не собрана">EN готовится</span>', header)
def public_link(m):
    val=m[1]
    return 'href="https://bornot2b.com'+val+'"' if val.startswith('/') else 'href="'+val+'"'
header=re.sub(r'href="([^"]*)"', public_link, header)
footer=re.sub(r'href="([^"]*)"', public_link, footer)
footer=footer.replace('href="#top"','href="#issue"')

symbols=[]
for key,m in assets.items():
    data=base64.b64encode((HERE/m['path']).read_bytes()).decode()
    symbols.append(f'<symbol id="asset-{key}" viewBox="0 0 {m["width"]} {m["height"]}"><image width="{m["width"]}" height="{m["height"]}" href="data:image/webp;base64,{data}"/></symbol>')
def art(key,alt,extra=''):
    m=assets[key]
    return f'<svg class="review-art {extra}" width="{m["width"]}" height="{m["height"]}" viewBox="0 0 {m["width"]} {m["height"]}" role="img" aria-label="{E(alt,quote=True)}"><use href="#asset-{key}"/></svg>'
def p(t):return '<p>'+E(t)+'</p>'
def table(headers,rows):
    return '<div class="i5-table"><table><thead><tr>'+''.join('<th scope="col">'+E(x)+'</th>' for x in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+E(str(x))+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>'
def sources(a):
    ss=[(a['source'],a['sourceLabel'])]
    if a.get('extraSource'):ss.append((a['extraSource'],a.get('extraLabel','Дополнительный первоисточник')))
    ss += [(x['url'],x['label']) for x in a.get('extraSources',[])]
    return '<ol class="source-list">'+''.join(f'<li><a href="{E(u,quote=True)}" target="_blank" rel="noopener">{E(label)}</a></li>' for u,label in ss)+'</ol>'
def chart():
    return '''<div class="number-chart"><p class="i5-kicker">Август–октябрь к маю–июлю 2026 · % · сезонная корректировка</p><div class="metric-controls" role="group" aria-label="Показатель графика"><button type="button" data-metric="production" aria-pressed="true">Объём производства</button><button type="button" data-metric="turnover" aria-pressed="false">Оборот</button></div><div class="chart-scroll"><svg id="cso-chart" role="img" aria-labelledby="chart-title chart-desc" viewBox="0 0 720 300"><title id="chart-title">Изменение объёма производства</title><desc id="chart-desc">Предварительные данные CSO. Общее производство минус 5,7 процента, пищевые продукты плюс 2,9, мясо плюс 5,9, молочная категория без изменения.</desc><g id="chart-bars"></g></svg></div><p class="chart-note">Предварительные данные CSO, публикация 9 декабря. Категории вложены друг в друга и не суммируются. Значения доступны также в таблице.</p>'''+table(['Категория','Объём, %','Оборот, %'],[['Обрабатывающее производство','−5,7','−2,8'],['Пищевые продукты','+2,9','+2,9'],['Мясо и мясная продукция','+5,9','+2,9'],['Молочная продукция','0,0','−0,3']])+'</div>'

def card(a,lead=False):
    picture=art(a['art'],a['title']) if a.get('art') else '<div class="number-teaser"><span>−5,7%</span><b>обрабатывающее производство</b><span>+2,9%</span><b>пищевая категория</b></div>'
    words=len((' '.join(sum([s['p'] for s in a['sections']],[]))+' '+a['facts']).split())
    return f'<article class="i5-card {"i5-lead" if lead else ""}"><a class="i5-card-art" href="#{a["id"]}">{picture}</a><div class="i5-card-copy"><p class="i5-kicker">{E(a["section"])} <span>· {max(2,math.ceil(words/180))} мин</span></p><h3><a href="#{a["id"]}">{E(a["title"])}</a></h3>{p(a["summary"])}<a class="i5-link" href="#{a["id"]}">Читать полный разбор ↗</a></div></article>'

sections=[('theme','Тема недели',['exone']),('production','Производство и товар',['pirelli','oreca']),('market','Путь к клиенту и условия',['kitsch','calmer']),('tools','Инструменты и приложения',['cargox','kibo','onestop']),('numbers','Цифра под лупой',['numbers'])]
byid={a['id']:a for a in articles}
cover='<figure class="poster">'+art('cover','Концепт обложки №07: лента заказа соединяет деталь и производство')+f'<div class="poster-mast"><span>BORNOT2B</span><i>{bee}</i></div><p class="poster-date">№07 · 12 ДЕКАБРЯ 2026</p><h2 class="poster-title">КТО ПРИНОСИТ<br>СЛЕДУЮЩИЙ<br>ЗАКАЗ?</h2><p class="poster-bottom">EXONE · PIRELLI · KITSCH</p></figure>'
intro='<section class="i5-issue-cover">'+cover+'<div class="i5-cover-copy"><p class="i5-kicker">Субботний журнал о бизнесе между компаниями</p><h1>Кто приносит<br>следующий заказ</h1><p class="i5-dek">Станок создаёт возможность производить. Данные помогают увидеть потребность. Но кто превращает их в заказ, выгодный покупателю и поставщику?</p><p class="i5-reading">Первый редакционный макет · 17 материалов и практикум · полные разборы открываются отдельно</p><a class="i5-button" href="#exone">Начать с темы недели ↗</a><a class="i5-link" href="#issue~contents">Выбрать материал ↓</a></div></section>'
toc='<nav id="contents" class="i5-contents" aria-label="Содержание выпуска">'+''.join(f'<a href="#issue~{sec}"><b>{i:02}</b>{E(title)}</a>' for i,(sec,title,_) in enumerate(sections,1))+'<a href="#issue~week"><b>06</b>Неделя в сделках</a><a href="#issue~book"><b>07</b>Книга недели</a><a href="#practice"><b>08</b>Практикум</a></nav>'
content=''
for i,(sec,title,ids) in enumerate(sections,1):
    grid='i5-grid '+('three' if len(ids)==3 else 'two' if len(ids)==2 else '')
    cards=''.join(card(byid[k],sec=='theme') for k in ids)
    content+=f'<section class="i5-section" id="{sec}"><div class="i5-rule"><span>{i:02}</span><h2>{E(title)}</h2><span>СОБСТВЕННЫЙ РАЗБОР</span></div><div class="{grid}">{cards}</div></section>'
brief_html=''
for b in briefs:
    extra=f'<li><a href="{E(b["extraSource"],quote=True)}" target="_blank" rel="noopener">Текст соглашения</a></li>' if b.get('extraSource') else ''
    brief_html+=f'<article class="i5-brief" id="brief-{b["id"]}"><p class="i5-kicker">{E(b["country"])} · {E(b["date"])} · {E(b["rubric"])}</p><h3>{E(b["title"])}</h3>{p(b["facts"])}<p><b>Что не установлено.</b> {E(b["limit"])}</p><p><b>Редакционный взгляд.</b> {E(b["angle"])}</p><details><summary>Источник и дата события</summary>{p(b["event"])}<ol class="source-list"><li><a href="{E(b["source"],quote=True)}" target="_blank" rel="noopener">Первичное сообщение</a></li>{extra}</ol><p>Проверено 12 декабря 2026.</p></details></article>'
content+='<section class="i5-section" id="week"><div class="i5-rule"><span>06</span><h2>Неделя в сделках</h2><span>ВОСЕМЬ КОРОТКИХ МАТЕРИАЛОВ</span></div><div class="i5-brief-grid">'+brief_html+'</div></section>'
content+='''<section class="i5-section i5-book" id="book"><div class="i5-rule"><span>07</span><h2>Книга недели</h2><span>ВЫБОР ОТКРЫТ</span></div><div class="book-pending"><p class="i5-kicker">Редакционный выбор вне новостного окна</p><h3>The New Science of Retailing</h3><p>Marshall Fisher, Ananth Raman · Harvard Business Press · 2010.</p><p>Предлагаем связать книгу с решениями о спросе, ассортименте и запасах. Карточка издателя прочитана; полный текст ещё не получен и не прочитан, поэтому рецензии здесь нет.</p><a class="i5-link" href="https://store.hbr.org/product/the-new-science-of-retailing-how-analytics-are-transforming-the-supply-chain-and-improving-performance/1057" target="_blank" rel="noopener">Карточка издателя ↗</a><p class="i5-small">Альтернатива: Getting to We — Jeanette Nyden, Kate Vitasek, David Frydlinger; Palgrave Macmillan, 2013. Окончательный выбор ожидает ответа владельца.</p></div></section>'''
content+='''<section class="i5-section"><div class="i5-rule"><span>08</span><h2>В работу с понедельника</h2></div><div class="i5-peppol"><p class="i5-kicker">Практикум номера</p><h3>Одна заявка, которую можно сравнить</h3><p>Проверьте, достаточно ли в запросе исходных данных, чтобы два поставщика рассчитали одно и то же. Локальная форма помогает собрать основу заявки.</p><a class="i5-link" href="#practice">Открыть практикум ↗</a></div></section>'''
method='''<section class="i5-method"><h2>Как читать этот макет</h2><p>Публикации 6–12 декабря 2026. Прочитаны подборки за 7–10 декабря и опубликованные выпуски №1–6. Новые документы дополнительно проверены 12 декабря. Первичные заявления отделены от нашей интерпретации; подписанные договоры и фактическое исполнение не предполагаются подтверждёнными, если это прямо не указано. Сцены — редакционные иллюстрации, не фотографии объектов и не интерфейсы продуктов. Инструменты не тестировались в реальных сделках. Книга и английская версия ещё готовятся. Сайт и опубликованные выпуски не изменялись.</p></section>'''
issue='<section class="review-page" data-page="issue">'+header+'<main class="wrap i5-main" id="issue-main"><div class="i5-editionline"><span>№07 · рабочая дата 12 декабря 2026</span><span>Не опубликовано · первый макет</span></div>'+intro+toc+'<aside class="i5-editor-note"><p class="i5-kicker">От редакции</p><p>Общий вопрос номера: кто организует следующий полезный шаг между интересом покупателя и принятой партией? Смотрим на производство, торговлю, сервис и инструменты.</p></aside>'+content+method+'</main>'+footer+'</section>'

pages=[issue]
for index,a in enumerate(articles):
    pic=''
    if a.get('art'):
        pic='<figure class="i5-reader-art">'+art(a['art'],a['title'])+'<figcaption>Смысловая редакционная иллюстрация. Объект, люди и интерфейсы не изображают документальную съёмку.</figcaption></figure>'
    body='<aside class="evidence-box"><h2>Что сообщает первоисточник</h2>'+p(a['facts'])+'<p class="fact-date"><b>Публикация:</b> '+E(a['published'])+'. <b>Событие:</b> '+E(a['event'])+'</p><p class="fact-date"><b>Пределы проверки:</b> '+E(a['limits'])+'</p></aside><p class="analysis-label">Далее — редакционный анализ и явно обозначенные условные примеры</p>'
    body+='<details class="i5-article-toc"><summary>В этом разборе</summary><ol>'+''.join(f'<li><a href="#{a["id"]}~s-{i}">{E(s["h"])}</a></li>' for i,s in enumerate(a['sections']))+'</ol></details>'
    if a.get('chart'):body+=chart()
    for i,s in enumerate(a['sections']):body+=f'<h2 id="{a["id"]}-s-{i}">{E(s["h"])}</h2>'+''.join(p(t) for t in s['p'])
    if a.get('table'):body+=table(a['table']['headers'],a['table']['rows'])
    body+='<blockquote><b>Наша оценка.</b> '+E(a['verdict'])+'</blockquote><div class="i5-sources"><h2>Источники и следующая проверка</h2>'+sources(a)+p('Проверено 12 декабря 2026. '+a['next'])+'</div>'
    nxt=articles[index+1] if index+1<len(articles) else None
    body+='<nav class="i5-next"><a href="#issue~contents">← К содержанию номера</a>'+(f'<a href="#{nxt["id"]}"><span>Следующий разбор</span>{E(nxt["title"])} →</a>' if nxt else '<a href="#practice">Перейти к практикуму →</a>')+'</nav>'
    pages.append(f'<section class="review-page" data-page="{a["id"]}" hidden>'+header+'<main class="i5-reader"><div class="i5-reader-top"><a href="#issue~contents">← Выпуск №07</a><span>Редакционный макет · RU</span></div><header class="i5-article-head"><p class="i5-kicker">'+E(a['section'])+' · '+E(a['country'])+'</p><h1>'+E(a['title'])+'</h1><p class="i5-dek">'+E(a['dek'])+'</p></header>'+pic+'<div class="i5-reader-body">'+body+'</div></main>'+footer+'</section>')

fields=[('spec','Товар и действующая спецификация','Например: корпус насоса, ревизия B'),('qty','Количество и единица','Например: 100 шт., одна партия'),('accept','Условие приёмки','Каким документом и проверкой подтверждается результат'),('delivery','Дата и место готовности','Какая дата нужна и где принимают товар'),('change','Кто согласует изменение','Ответственный и порядок пересмотра цены или срока'),('repeat','Что сохранить для повторного заказа','Ревизия, согласованные условия и история приёмки')]
inputs=''.join(f'<label for="req-{k}">{E(label)}<textarea id="req-{k}" name="{k}" rows="2" placeholder="{E(ph,quote=True)}"></textarea></label>' for k,label,ph in fields)
practice='<section class="review-page" data-page="practice" hidden>'+header+'<main class="i5-reader"><div class="i5-reader-top"><a href="#issue~contents">← Выпуск №07</a><span>Редакционный практикум</span></div><header class="i5-article-head"><p class="i5-kicker">В работу с понедельника</p><h1>Одна заявка, которую можно сравнить</h1><p class="i5-dek">Соберите основу запроса так, чтобы предложения поставщиков относились к одинаковому результату.</p></header><div class="i5-reader-body"><p>Это наша форма проверки полноты исходных данных. Она не рассчитывает цену и не подтверждает техническую пригодность заказа. Заполненные поля не означают, что поставщик принял обязательство.</p><form id="request-form" class="request-form">'+inputs+'<div class="practice-actions"><button type="button" id="copy-request">Копировать основу заявки</button><button type="reset">Очистить</button></div></form><p id="req-status" class="form-status" role="status" aria-live="polite"></p><pre id="request-output"></pre><p class="i5-small">Форма работает в этом документе. Отправки, серверного сохранения и загрузки файлов нет. При копировании используются только введённые вами значения.</p><h2>Как обсуждать результат</h2><p>Покажите одну заявку продавцу, закупщику и человеку, который принимает товар. Сверьте, одинаково ли они понимают единицу, дату и результат. Если определения расходятся, сначала устраните расхождение, затем сравнивайте цены.</p><p>Для повторного заказа особенно важно отличать «тот же товар» от «той же согласованной ревизии». Сохранённая история помогает поставить понятный вопрос, но не отменяет проверки актуальных условий.</p><nav class="i5-next"><a href="#issue~contents">← К содержанию</a></nav></div></main>'+footer+'</section>'
pages.append(practice)

css='\n'.join((SITE / pth).read_text() for pth in ['assets/editorial.css','assets/glossy.css','assets/issue-05/issue05.css'])
css+='''
.issue-seven{--paper:#fbf6ee;--ink:#302336;--blue:#6c365f;--line:#d7cbd4;background:var(--paper)}
.issue-seven .site-head{background:#fbf6eef5}.issue-seven .i5-button:hover{background:#4a2541}.issue-seven .i5-card{background:#eee5e9}.issue-seven .i5-lead{background:#e8dce8}.issue-seven .i5-table th{background:#e8dce8}.issue-seven .i5-table tr:nth-child(even){background:#f1eceb}
.review-page[hidden]{display:none!important}.review-art{display:block;width:100%;height:auto}.i5-card-art .review-art{aspect-ratio:3/2}.i5-reader-art .review-art{border-radius:24px}.draft-en{font-size:10px;opacity:.55}
.review-banner{padding:10px 24px;display:flex;justify-content:space-between;gap:14px;background:#3e2541;color:#fff4db;font:12px/1.5 Arial,sans-serif}.review-banner a{color:inherit}.review-banner span:last-child{opacity:.8}
.poster{position:relative;container-type:inline-size;overflow:hidden}.poster-mast{position:absolute;inset:4% 5% auto;display:flex;align-items:center;justify-content:space-between;color:#482140;line-height:1}.poster-mast>span{font:900 12.6cqw/.9 Arial,sans-serif;letter-spacing:-.07em}.poster-mast i{width:12%;display:block}.poster-mast svg{display:block;width:100%;height:auto}.poster-date{position:absolute;top:11.2%;left:6.5%;margin:0;font:700 2.8cqw/1 Arial,sans-serif;letter-spacing:.03em}.poster-title{position:absolute;top:17%;left:6.5%;margin:0;font:900 7.6cqw/.99 Arial,sans-serif;letter-spacing:-.055em;color:#482140}.poster-bottom{position:absolute;bottom:2.5%;right:5%;margin:0;font:800 2.3cqw/1 Arial,sans-serif;letter-spacing:.08em;color:#fff8e9;line-height:1}
.evidence-box{padding:26px 28px;background:#eee7ec;border-radius:20px;margin-bottom:32px;font-family:Arial,sans-serif}.evidence-box h2{margin:0 0 18px;font-size:21px}.evidence-box>p{font-size:16px;line-height:1.75}.evidence-box .fact-date{font-size:12px;line-height:1.8}.analysis-label{font:700 11px/1.8 Arial,sans-serif;letter-spacing:.03em;text-transform:uppercase;color:#6c365f}.book-pending{padding:32px;border:1px dashed #aa8ca4;border-radius:20px;max-width:900px}.book-pending h3{font:500 35px/1.2 Georgia,serif}.book-pending>p{font-size:16px;line-height:1.8}.number-teaser{background:#482140;color:#fff8e7;min-height:320px;display:grid;grid-template-columns:1fr 1fr;align-content:center;gap:8px 20px;padding:35px;font-family:Arial,sans-serif}.number-teaser span{font-size:65px;font-weight:800}.number-teaser b{font-size:12px;font-weight:400}.number-teaser span:nth-child(3){grid-column:1;grid-row:2}.number-teaser b:nth-child(2){grid-column:1}.number-teaser b:nth-child(4){grid-column:2;grid-row:2}.number-teaser span:first-child{grid-row:1}.number-teaser b:nth-child(2){grid-column:2;grid-row:1}
.number-chart{font-family:Arial,sans-serif;background:#f1e9ed;border-radius:20px;padding:24px;margin:30px 0}.metric-controls{display:flex;flex-wrap:wrap;gap:10px;margin-bottom:20px}.metric-controls button,.practice-actions button{border:1px solid #6c365f;background:#fff9f0;color:#482140;border-radius:8px;padding:12px 16px;font:700 13px/1.4 Arial,sans-serif;cursor:pointer}.metric-controls button[aria-pressed=true],.practice-actions button:first-child{background:#6c365f;color:white}.chart-scroll{overflow:auto}.chart-scroll svg{min-width:560px;display:block;width:100%;height:auto}.chart-note{font:12px/1.7 Arial,sans-serif}.request-form{display:grid;grid-template-columns:1fr 1fr;gap:22px;font:700 13px/1.7 Arial,sans-serif}.request-form label{display:block}.request-form textarea{display:block;width:100%;margin-top:8px;padding:12px;border:1px solid #bca8ba;border-radius:8px;background:#fffdf9;font:15px/1.6 Arial,sans-serif;resize:vertical;min-height:110px}.practice-actions{grid-column:1/-1;display:flex;gap:12px;flex-wrap:wrap}.form-status{font:700 14px/1.7 Arial,sans-serif!important;padding:20px 0 0}#request-output{font:14px/1.8 Arial,sans-serif;background:#eee5e9;border-radius:15px;padding:22px;white-space:pre-wrap;overflow-wrap:anywhere;min-height:120px}.i5-table{isolation:isolate}a:focus-visible,button:focus-visible,textarea:focus-visible{outline:3px solid #c78011;outline-offset:4px}body:not(.js-ready) .review-page[data-page=issue]{display:block}
@media(max-width:700px){.review-banner{padding:10px 16px;font-size:10px}.review-banner span:last-child{display:none}.request-form{grid-template-columns:1fr}.evidence-box{padding:20px}.i5-reader-art .review-art{border-radius:16px}.number-chart{padding:18px}.number-teaser{min-height:220px}.number-teaser span{font-size:50px}}
@media print{.review-page[hidden]{display:block!important}.review-page{break-before:page}.site-head,.review-banner,.practice-actions{display:none}.i5-card{break-inside:avoid}.review-art{max-height:70vh}a{overflow-wrap:anywhere}}
'''
script='''
document.body.classList.add('js-ready');
function showPage(){let [page,anchor]=(location.hash.slice(1)||'issue').split('~');let target=document.querySelector('[data-page="'+CSS.escape(page)+'"]');if(!target){page='issue';target=document.querySelector('[data-page="issue"]');}document.querySelectorAll('.review-page').forEach(p=>p.hidden=p!==target);const heading=target.querySelector('h1');document.title=(heading?.innerText.replace(/[ ]+/g,' ').replaceAll(String.fromCharCode(10),' ')||'Выпуск №07')+' — BORNOT2B · черновик';let el=anchor?target.querySelector('#'+CSS.escape(page==='issue'?anchor:page+'-'+anchor)):null;requestAnimationFrame(()=>{if(el)el.scrollIntoView({block:'start'});else window.scrollTo(0,0);});}
addEventListener('hashchange',showPage);showPage();
const cso=[['Обрабатывающее производство',-5.7,-2.8],['Пищевые продукты',2.9,2.9],['Мясо и мясная продукция',5.9,2.9],['Молочная продукция',0,-0.3]];
function drawMetric(metric){const idx=metric==='production'?1:2;let svg='<line x1="412" y1="20" x2="412" y2="260" stroke="#9b8296" stroke-width="1"/>';for(let i=0;i<4;i++){const y=35+i*58,v=cso[i][idx],w=Math.abs(v)*24,x=v<0?412-w:412;const label=(v>0?'+':'')+v.toFixed(1).replace('.',',')+'%';svg+='<text x="5" y="'+(y+22)+'" font-family="Arial" font-size="13" fill="#302336">'+cso[i][0]+'</text><rect x="'+x+'" y="'+y+'" width="'+Math.max(w,2)+'" height="32" rx="4" fill="'+(v<0?'#ab554a':'#6c365f')+'"/><text x="'+(v<0?x-10:x+w+10)+'" y="'+(y+22)+'" text-anchor="'+(v<0?'end':'start')+'" font-family="Arial" font-size="17" font-weight="700" fill="#302336">'+label+'</text>';}svg+='<text x="412" y="284" text-anchor="middle" font-size="12" font-family="Arial">0%</text>';document.getElementById('chart-bars').innerHTML=svg;const title=metric==='production'?'Изменение объёма производства':'Изменение оборота';document.getElementById('chart-title').textContent=title;document.getElementById('chart-desc').textContent=title+'. '+cso.map(r=>r[0]+' '+r[idx]+' процента').join('; ');document.querySelectorAll('[data-metric]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.metric===metric)));}
document.querySelectorAll('[data-metric]').forEach(b=>b.addEventListener('click',()=>drawMetric(b.dataset.metric)));drawMetric('production');
const fieldLabels=FIELD_LABELS;
function updateRequest(){const vals=fieldLabels.map(([k,label])=>[label,document.getElementById('req-'+k).value.trim()]);const done=vals.filter(x=>x[1]).length;document.getElementById('req-status').textContent='Заполнено '+done+' из '+vals.length+' полей. Это проверка полноты, не подтверждение заказа.';document.getElementById('request-output').textContent=vals.map(([label,value])=>label+': '+(value||'[уточнить]')).join('\\n\\n');}
document.getElementById('request-form').addEventListener('input',updateRequest);document.getElementById('request-form').addEventListener('reset',()=>setTimeout(updateRequest,0));document.getElementById('copy-request').addEventListener('click',async()=>{try{await navigator.clipboard.writeText(document.getElementById('request-output').textContent);document.getElementById('req-status').textContent='Основа заявки скопирована. Отправки не было.';}catch{const sel=getSelection(),range=document.createRange();range.selectNodeContents(document.getElementById('request-output'));sel.removeAllRanges();sel.addRange(range);document.getElementById('req-status').textContent='Текст выделен. Скопируйте его сочетанием клавиш.';}});updateRequest();
'''.replace('FIELD_LABELS',json.dumps([(k,label) for k,label,_ in fields],ensure_ascii=False))
out=Path(args.output).resolve()
out.parent.mkdir(parents=True,exist_ok=True)
doc='<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>BORNOT2B №07 — первый редакционный макет</title><style>'+css+'</style></head><body class="issue-five issue-seven"><div class="review-banner"><strong>№07 · ПЕРВЫЙ РЕДАКЦИОННЫЙ МАКЕТ · НЕ ОПУБЛИКОВАНО</strong><span>RU · книга и EN готовятся · <a href="#issue">к номеру ↑</a></span></div><svg aria-hidden="true" style="position:absolute;width:0;height:0;overflow:hidden"><defs>'+''.join(symbols)+'</defs></svg>'+''.join(pages)+'<script>'+script+'</script></body></html>'
doc=doc.replace('↗','→')
out.write_text(doc)
words=sum(len(' '.join([a['facts'],a['limits'],a['verdict']]+sum([s['p'] for s in a['sections']],[])).split()) for a in articles)+sum(len(' '.join([b['facts'],b['limit'],b['angle']]).split()) for b in briefs)
(HERE/'assembly.json').write_text(json.dumps({'issue':7,'working_date':'2026-12-12','status':'unpublished-first-assembly','analyses':len(articles),'briefs':len(briefs),'practice_pages':1,'views':len(pages),'unique_art_assets':len(assets),'russian_body_words':words,'book':'pending','english':'pending','public_site_modified':False},ensure_ascii=False,indent=2))
print(json.dumps({'output':str(out),'bytes':out.stat().st_size,'analyses':len(articles),'briefs':len(briefs),'views':len(pages),'russian_body_words':words}))
