# -*- coding: utf-8 -*-
"""
올팍 함께갈래 데이터 빌더
- /home/claude/olpark/raw/ 안의 공공데이터포털 CSV(cp949)를 읽어 data.js 를 만든다.
- 파일이 없으면 '표본(sample)' 플래그가 붙은 최소 데이터로 data.js 를 만든다.
사용법: python3 -I build_data.py
"""
import csv, json, os, re, sys, io, glob, datetime, collections

RAW = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'raw')
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'site', 'data.js')

def read_csv_any(path):
    for enc in ('utf-8-sig', 'cp949', 'euc-kr', 'utf-8'):
        try:
            with open(path, 'r', encoding=enc, newline='') as f:
                rows = list(csv.reader(f))
            if rows and len(rows[0]) >= 2:
                return rows, enc
        except Exception:
            continue
    raise RuntimeError('cannot decode ' + path)

def find(pattern):
    hits = [p for p in glob.glob(os.path.join(RAW, '*')) if re.search(pattern, os.path.basename(p))]
    return hits[0] if hits else None

def norm_header(h):
    return [c.strip().replace('﻿', '') for c in h]

today = datetime.date.today().isoformat()
data = {'meta': {'built': today, 'sources': {}}}

# ---------------------------------------------------------------- 1) 주차장 혼잡도 (15164156)
p = find(r'혼잡도')
if p:
    rows, enc = read_csv_any(p)
    hdr = norm_header(rows[0]); body = [r for r in rows[1:] if any(x.strip() for x in r)]
    idx = {h: i for i, h in enumerate(hdr)}
    recs = []
    for r in body:
        try:
            recs.append({
                'zone': r[idx['주차구역']].strip(),
                'lot': r[idx.get('주차장아이디', 1)].strip(),
                'level': r[idx['혼잡도']].strip(),
                'date': r[idx['등록일']].strip()[:10],
                'time': r[idx['등록시간']].strip()[:5],
            })
        except Exception:
            pass
    # 시간대(1시간)별 x 등급 집계, 구역별 최근 상태
    by_hour = collections.defaultdict(lambda: collections.Counter())
    for x in recs:
        m = re.match(r'(\d{1,2})', x['time'])
        if m:
            by_hour[int(m.group(1))][x['level']] += 1
    hours = []
    for h in range(0, 24):
        c = by_hour.get(h, collections.Counter())
        tot = sum(c.values())
        hours.append({'h': h, 'n': tot, '만차': c.get('만차', 0), '혼잡': c.get('혼잡', 0), '원활': c.get('원활', 0)})
    latest = {}
    for x in sorted(recs, key=lambda z: (z['date'], z['time'])):
        latest[x['zone']] = x
    by_month = collections.Counter(x['date'][:7] for x in recs)
    by_zone = collections.defaultdict(collections.Counter)
    for x in recs:
        by_zone[x['zone']][x['level']] += 1
    data['congestion'] = {
        'sample': False, 'n': len(recs), 'file': os.path.basename(p), 'encoding': enc,
        'period': [min(x['date'] for x in recs), max(x['date'] for x in recs)],
        'hours': hours,
        'latest': sorted(latest.values(), key=lambda z: z['zone']),
        'by_month': sorted(by_month.items()),
        'by_zone': {k: dict(v) for k, v in sorted(by_zone.items())},
        'rows': recs[-400:],   # 최근 400건만 탑재 (용량)
    }
    data['meta']['sources']['15164156'] = {'file': os.path.basename(p), 'rows': len(recs)}
else:
    data['congestion'] = {'sample': True, 'n': 0, 'hours': [], 'latest': [], 'by_month': [], 'by_zone': {}, 'rows': [],
                          'period': ['2025-02', '2026-08']}

# ---------------------------------------------------------------- 2) FAQ (15089962)
p = find(r'질문|FAQ|faq')
if p:
    rows, enc = read_csv_any(p)
    hdr = norm_header(rows[0]); idx = {h: i for i, h in enumerate(hdr)}
    faq = []
    for r in rows[1:]:
        if not any(x.strip() for x in r):
            continue
        try:
            faq.append({
                'no': r[idx.get('순번', 0)].strip(),
                'id': r[idx.get('일련번호', 1)].strip(),
                'cat': r[idx.get('카테고리', 2)].strip(),
                'q': r[idx.get('제목', 3)].strip(),
                'a': re.sub(r'\s+', ' ', r[idx.get('내용', 4)]).strip(),
                'date': r[idx.get('등록일', 5)].strip()[:10],
            })
        except Exception:
            pass
    data['faq'] = {'sample': False, 'n': len(faq), 'file': os.path.basename(p), 'items': faq}
    data['meta']['sources']['15089962'] = {'file': os.path.basename(p), 'rows': len(faq)}
else:
    data['faq'] = {'sample': True, 'n': 0, 'items': []}

# ---------------------------------------------------------------- 3) 월별주차현황 (15131671)
p = find(r'월별주차')
if p:
    rows, enc = read_csv_any(p)
    hdr = norm_header(rows[0]); idx = {h: i for i, h in enumerate(hdr)}
    mp = []
    for r in rows[1:]:
        if not any(x.strip() for x in r):
            continue
        try:
            mp.append({'y': int(r[idx['연도']]), 'm': int(re.sub(r'\D', '', r[idx['월']])),
                       'place': r[idx['주차장소']].strip(), 'n': int(re.sub(r'\D', '', r[idx['주차대수']]))})
        except Exception:
            pass
    data['monthly'] = {'sample': False, 'n': len(mp), 'file': os.path.basename(p), 'items': mp}
    data['meta']['sources']['15131671'] = {'file': os.path.basename(p), 'rows': len(mp)}
else:
    data['monthly'] = {'sample': True, 'n': 0, 'items': []}

# ---------------------------------------------------------------- 4) 잔디시설정보 (15143220)
p = find(r'잔디')
if p:
    rows, enc = read_csv_any(p)
    hdr = norm_header(rows[0]); idx = {h: i for i, h in enumerate(hdr)}
    lawn = []
    for r in rows[1:]:
        if not any(x.strip() for x in r):
            continue
        try:
            lawn.append({'place': r[idx['장소']].strip(), 'kind': r[idx['개방시간']].strip(),
                         'detail': r[idx['개방내용']].strip(), 'url': r[idx['링크']].strip()})
        except Exception:
            pass
    data['lawn'] = {'sample': False, 'n': len(lawn), 'file': os.path.basename(p), 'items': lawn}
    data['meta']['sources']['15143220'] = {'file': os.path.basename(p), 'rows': len(lawn)}
else:
    data['lawn'] = {'sample': True, 'n': 0, 'items': []}

# ---------------------------------------------------------------- 5) 영문 공연정보 (15149169)
p = find(r'영문|English|english')
if p:
    rows, enc = read_csv_any(p)
    hdr = norm_header(rows[0]); idx = {h: i for i, h in enumerate(hdr)}
    ev = []
    for r in rows[1:]:
        if not any(x.strip() for x in r):
            continue
        try:
            ev.append({'title': r[idx['공연제목']].strip(), 'url': r[idx['상세주소']].strip(),
                       'img': r[idx['공연이미지']].strip(), 'date': r[idx['공연일자']].strip()[:10]})
        except Exception:
            pass
    ev.sort(key=lambda z: z['date'], reverse=True)
    data['events_en'] = {'sample': False, 'n': len(ev), 'file': os.path.basename(p), 'items': ev[:120]}
    data['meta']['sources']['15149169'] = {'file': os.path.basename(p), 'rows': len(ev)}
else:
    data['events_en'] = {'sample': True, 'n': 0, 'items': []}

# ---------------------------------------------------------------- 6) 입출차 2024.7 (15138735) : 시간대 프로파일
p = find(r'입출차')
if p:
    rows, enc = read_csv_any(p)
    hdr = norm_header(rows[0]); idx = {h: i for i, h in enumerate(hdr)}
    hour_wd = collections.Counter(); hour_we = collections.Counter(); daily = collections.Counter()
    n = 0; dup = 0; prev = None; missing_out = 0
    for r in rows[1:]:
        if not any(x.strip() for x in r):
            continue
        key = tuple(r)
        if key == prev:
            dup += 1
        prev = key
        try:
            t = r[idx['입차일시']].strip()
            m = re.match(r'(\d{4})-(\d{2})-(\d{2})[ T](\d{2})', t)
            if not m:
                m = re.match(r'(\d{4})(\d{2})(\d{2})\s*(\d{2})', t)
            if not m:
                continue
            d = datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            h = int(m.group(4))
            if d.weekday() >= 5:
                hour_we[h] += 1
            else:
                hour_wd[h] += 1
            daily[d.isoformat()] += 1
            if not r[idx['출차일시']].strip():
                missing_out += 1
            n += 1
        except Exception:
            pass
    data['inout'] = {'sample': False, 'n': n, 'dup_consecutive': dup, 'missing_out': missing_out,
                     'file': os.path.basename(p),
                     'hour_weekday': [hour_wd.get(h, 0) for h in range(24)],
                     'hour_weekend': [hour_we.get(h, 0) for h in range(24)],
                     'daily': sorted(daily.items())}
    data['meta']['sources']['15138735'] = {'file': os.path.basename(p), 'rows': n}
else:
    data['inout'] = {'sample': True, 'n': 0}

tp = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tests.json')
if os.path.exists(tp):
    data['tests'] = json.load(open(tp, encoding='utf-8'))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'w', encoding='utf-8') as f:
    f.write('// 자동 생성: build_data.py (' + today + ')\n')
    f.write('window.OLPARK_DATA = ' + json.dumps(data, ensure_ascii=False) + ';\n')
print('written', OUT, os.path.getsize(OUT), 'bytes')
for k, v in data.items():
    if isinstance(v, dict) and 'sample' in v:
        print(f"  {k}: sample={v['sample']} n={v.get('n')}")
