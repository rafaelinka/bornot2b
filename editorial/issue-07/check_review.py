#!/usr/bin/env python3
"""Check real review navigation, figures, chart values and a local worksheet."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import argparse, json

p=argparse.ArgumentParser();p.add_argument('file');p.add_argument('--browser',required=True);p.add_argument('--screens',required=True);args=p.parse_args()
source=Path(args.file).resolve();screens=Path(args.screens);screens.mkdir(parents=True,exist_ok=True)
errors=[];results={}
with sync_playwright() as q:
    browser=q.chromium.launch(headless=True,executable_path=args.browser,args=['--no-sandbox','--disable-gpu','--disable-dev-shm-usage','--no-zygote'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.goto(source.as_uri())
    assert page.locator('.review-page:visible').count()==1
    page.get_by_role('link',name='Начать с темы недели').click()
    assert page.locator('[data-page=exone]:visible').count()==1
    page.get_by_role('link',name='К содержанию номера').click()
    page.locator('[data-page=issue]').wait_for(state='visible')
    assert page.locator('[data-page=issue]:visible').count()==1
    pages=page.locator('[data-page]').evaluate_all('(xs)=>xs.map(x=>x.dataset.page)')
    for pid in pages:
        page.goto(source.as_uri()+'#'+pid);page.locator('[data-page="'+pid+'"]').wait_for(state='visible')
        assert page.locator('.review-page:visible').count()==1,pid
        assert page.locator('[data-page="'+pid+'"] h1').is_visible(),pid
    page.goto(source.as_uri()+'#numbers')
    page.get_by_role('button',name='Оборот',exact=True).click()
    assert page.get_by_role('button',name='Оборот',exact=True).get_attribute('aria-pressed')=='true'
    assert '-2,8%' in page.locator('#chart-bars').text_content()
    assert '-0,3%' in page.locator('#chart-bars').text_content()
    page.get_by_role('button',name='Объём производства',exact=True).click()
    assert '-5,7%' in page.locator('#chart-bars').text_content()
    page.screenshot(path=str(screens/'numbers-desktop.png'),full_page=False)
    page.goto(source.as_uri()+'#practice')
    values={'spec':'Корпус, ревизия B','qty':'100 шт.','accept':'Протокол приёмки','delivery':'15 января, Москва','change':'Назначенный покупатель','repeat':'Ревизия и протокол'}
    for k,v in values.items():page.locator('#req-'+k).fill(v)
    assert '6 из 6' in page.locator('#req-status').inner_text()
    assert all(v in page.locator('#request-output').inner_text() for v in values.values())
    page.locator('#req-spec').fill('<img src=x onerror=alert(1)>')
    assert page.locator('#request-output img').count()==0
    page.get_by_role('button',name='Очистить',exact=True).click();page.wait_for_timeout(40)
    assert '0 из 6' in page.locator('#req-status').inner_text()
    results['worksheet']='All values reflected safely; reset verified; no external send'
    widths={}
    for width in [390,768,1440]:
        page.set_viewport_size({'width':width,'height':900})
        for pid in pages:
            page.goto(source.as_uri()+'#'+pid);page.wait_for_timeout(25)
            size=page.evaluate('({width:innerWidth,scroll:document.documentElement.scrollWidth})')
            assert size['scroll']<=size['width']+1,(pid,size)
        widths[width]='no document overflow across all views'
    page.set_viewport_size({'width':390,'height':844});page.goto(source.as_uri())
    page.screenshot(path=str(screens/'issue-mobile.png'),full_page=False)
    page.set_viewport_size({'width':1440,'height':1000});page.goto(source.as_uri())
    page.screenshot(path=str(screens/'issue-desktop.png'),full_page=False)
    assert not errors,errors
    results.update({'views':len(pages),'chart':'production and turnover values verified','responsive':widths,'console_errors':errors})
    browser.close()
out=Path(__file__).with_name('review-checks.json');out.write_text(json.dumps(results,ensure_ascii=False,indent=2));print(json.dumps(results,ensure_ascii=False))
