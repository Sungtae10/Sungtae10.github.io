# -*- coding: utf-8 -*-
"""프로토타입 규칙 출력 자동 검증 (헤드리스 Chrome). 결과를 tests.json 으로 저장."""
import asyncio, os, json
from playwright.async_api import async_playwright
SITE = 'file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), 'site', 'index.html')) + '?shot=1'
CASES = [
    # (날짜, 동반자, 이동수단, 기대 공연수)
    ('2026-12-05', ['wheel', 'senior'], 'car', 1),
    ('2026-12-05', ['stroller'], 'transit', 1),
    ('2026-12-02', ['senior'], 'transit', 0),
    ('2026-12-06', ['kid', 'stroller'], 'car', 1),
    ('2026-12-09', [], 'walk', 0),
    ('2026-12-31', ['wheel'], 'car', 1),
    ('2027-05-16', ['pet'], 'walk', 0),
]
async def main():
    out = []; errors = []
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        pg = await b.new_page(viewport={'width': 1180, 'height': 900})
        pg.on('pageerror', lambda e: errors.append(str(e)))
        for d, who, mode, nev in CASES:
            await pg.goto(SITE); await pg.wait_for_timeout(300)
            await pg.fill('#date', d); await pg.select_option('#mode', mode)
            for w in who: await pg.click(f'#who .chip[data-v="{w}"]')
            await pg.click('#go'); await pg.wait_for_timeout(200)
            r = await pg.evaluate("""() => ({
                grades: [...document.querySelectorAll('#lights .slot .lv')].map(x=>x.textContent),
                scores: [...document.querySelectorAll('#lights .slot small')].map(x=>x.textContent),
                rec: [...document.querySelectorAll('#lights .slot')].findIndex(x=>x.querySelector('.tag.ok')),
                events: document.querySelectorAll('#evList .ev').length,
                tips: document.querySelectorAll('#tips li').length,
                ev: document.querySelectorAll('#checks .ck.e').length,
                cf: document.querySelectorAll('#checks .ck.c').length,
                evidence: !!document.querySelector('#evidence').textContent.trim(),
                reasons: document.querySelectorAll('#reasons li').length,
                live: document.getElementById('live').textContent,
            })""")
            r.update({'date': d, 'who': who, 'mode': mode, 'expect_events': nev, 'events_ok': r['events'] == nev})
            out.append(r)
        # 물어보세요 검증
        await pg.goto(SITE); await pg.wait_for_timeout(300)
        await pg.click('nav.tabs button[data-tab="ask"]')
        qa = []
        for q in ['휠체어 대여', '유모차 대여', '주차 요금', '개방 시간', '음수대', '드론', '야간 조명 몇 시에 켜지나요']:
            await pg.fill('#q', q); await pg.click('#ask'); await pg.wait_for_timeout(150)
            a = await pg.evaluate("""() => { const f=document.querySelector('#answers .faq-item'); return f? {q: f.querySelector('.q').textContent.trim(), hasEvidence: !!f.querySelector('.evidence'), none: f.querySelector('.q').textContent.includes('찾지 못했습니다')} : null }""")
            qa.append({'query': q, **(a or {})})
        # 접근성 토글
        await pg.click('nav.tabs button[data-tab="plan"]'); await pg.click('#fsL'); await pg.click('#hc'); await pg.click('#lang'); await pg.click('#lang')
        a11y = await pg.evaluate("""() => ({fs: getComputedStyle(document.documentElement).fontSize, hc: document.body.classList.contains('hc'), lang: document.documentElement.lang, enNotes: document.querySelectorAll('#enNote').length, minTouch: Math.min(...[...document.querySelectorAll('.btn,.chip')].filter(e=>e.offsetParent).map(e=>e.getBoundingClientRect().height))})""")
        await b.close()
    res = {'cases': out, 'qa': qa, 'a11y': a11y, 'pageerrors': errors}
    json.dump(res, open(os.path.join(os.path.dirname(__file__), 'tests.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for r in out: print(r['date'], r['who'], r['mode'], r['grades'], 'rec', r['rec'], 'ev/cf', r['ev'], r['cf'], 'events', r['events'], 'ok' if r['events_ok'] else 'MISMATCH')
    for a in qa: print(a)
    print(a11y, 'errors:', errors)
asyncio.run(main())
