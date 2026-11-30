# 사이트 설계 검사 (PRD 11.3-6, 11.3-7): 문서별 파란 링크 수, 시작 문서에서의 거리, 목표 후보가 쓸 수 있는지
# 실행: crawl 폴더에서  python tools/check_site.py wiki
import json
import os
import re
import sys
from collections import deque

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
LINK = re.compile(r'\[\[(!?)([^\]|]+?)(?:\|(.+?))?\]\]')
SLOT = re.compile(r'\{\{(.+?)\|(.+?)\}\}')


def strings(value, out):
    # 문서 안의 글(문자열)을 목록·사전 속까지 전부 모은다 (사이트마다 문서 모양이 달라서)
    if isinstance(value, str):
        out.append(value)
    elif isinstance(value, list):
        for v in value:
            strings(v, out)
    elif isinstance(value, dict):
        for v in value.values():
            strings(v, out)


def layout_constants(name, keys):
    # 레이아웃 파일의 목록 상수를 읽어 옴 (게임 코드를 불러오지 않고 글로 읽음 — 그리기 모듈을 띄우지 않으려고)
    import ast
    with open(os.path.join(BASE, 'world', name), encoding='utf-8') as f:
        tree = ast.parse(f.read())
    out = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id in keys:
            out[node.targets[0].id] = ast.literal_eval(node.value)
    return out


def layout_links(doc, layout, titles):
    # 레이아웃이 문서 글 밖에서 그려 넣는 링크 (S20) — 대상 문서가 있을 때만 링크가 되므로 있는 것만
    #   동영상: 홈·구독·채널 화면의 왼쪽 안내 바 항목 · 구독 채널, 카드·시청 화면의 채널 이름
    #   메일: 왼쪽 폴더 목록
    found = []
    if layout == 'video':
        c = layout_constants('video_layout.py', ('GUIDE', 'SUBSCRIBED'))
        if doc.get('kind') in ('home', 'subs', 'channel'):
            found += [target for group in c['GUIDE'] for label, target, icon in group] + c['SUBSCRIBED']
        found += [doc.get('channel', '')] + [card.get('channel', '') for key in ('videos', 'more') for card in doc.get(key, [])]
    elif layout == 'mail':
        found += [name for name, icon in layout_constants('mail_layout.py', ('FOLDERS',))['FOLDERS']]
    return ['[[%s]]' % t for t in found if t in titles and t != doc.get('title')]


def all_text(doc, layout=None, titles=()):
    # 문서에서 링크가 들어갈 수 있는 모든 글 (제목 빼고 전부) + 뉴스 관련 기사 카드 + 레이아웃이 넣는 링크
    texts = []
    for key, value in doc.items():
        if key not in ('title', 'related'):
            strings(value, texts)
    texts += ['[[%s]]' % card['title'] for card in doc.get('related', [])]
    texts += layout_links(doc, doc.get('layout', layout), titles)
    return ' '.join(texts)


def main(site_id):
    with open(os.path.join(BASE, 'data', 'stages', site_id + '.json'), encoding='utf-8') as f:
        site = json.load(f)
    folder = os.path.join(BASE, 'data', 'pages', site['pages_dir'])
    docs = {}
    for name in sorted(os.listdir(folder)):
        if name.endswith('.json'):
            with open(os.path.join(folder, name), encoding='utf-8') as f:
                doc = json.load(f)
            docs[doc['title']] = doc
    titles = set(docs)

    # 문서 → 파란 링크가 가리키는 문서들 (자기 자신 제외, 중복 제외)
    graph = {}
    for title, doc in docs.items():
        blue = []
        for m in LINK.finditer(all_text(doc, site.get('layout'), titles)):
            target = m.group(2)
            if not m.group(1) and target in titles and target != title and target not in blue:
                blue.append(target)
        graph[title] = blue

    # 시작 문서에서 링크 몇 번 만에 가는지 (너비 우선 탐색)
    hops = {site['start']: 0}
    queue = deque([site['start']])
    while queue:
        cur = queue.popleft()
        for nxt in graph[cur]:
            if nxt not in hops:
                hops[nxt] = hops[cur] + 1
                queue.append(nxt)

    problems = 0
    print('문서 %d장, 시작: %s' % (len(docs), site['start']))
    for title in sorted(docs, key=lambda t: hops.get(t, 99)):
        n = len(graph[title])
        warn = '' if 4 <= n <= 8 else '  ← 파란 링크 4–8개 권장'
        if title not in hops:
            warn += '  ← 시작에서 갈 수 없음'
            problems += 1
        if n < site.get('page_quota', 3):
            warn += '  ← page_quota보다 적어 출구가 안 열림'
            problems += 1
        print('  %s단계  %-10s 파란 링크 %d: %s%s' % (hops.get(title, '-'), title, n, ', '.join(graph[title]), warn))

    print('목표 후보 (min_hops %d):' % site.get('min_hops', 2))
    usable = 0
    for t in site['targets']:
        page, key = t['page'], t['keyword']
        slots = [m.group(1) for m in SLOT.finditer(all_text(docs[page]))] if page in docs else []
        ok_slot = key in slots
        h = hops.get(page)
        ok = h is not None and h >= site.get('min_hops', 2) and ok_slot
        usable += ok
        print('  %-3s %s / %s  (%s단계, 키워드 자리 %d개)%s' % ('O' if ok else 'X', page, key, h, slots.count(key),
                                                          '' if ok_slot else '  ← 문서에 {{%s|…}} 자리 없음' % key))
    print('뽑을 수 있는 목표 %d개' % usable)

    # 새로 고침 띠 간격: 띠는 WAVE로만 넘을 수 있으니, 한 문서의 띠가 너무 촘촘하면 못 넘는다
    sys.path.insert(0, BASE)
    import config
    for title, cfg in site.get('pages', {}).items():
        times = []                                   # 한 주기(공배수 대신 20초) 동안 띠가 시작하는 시각들
        for b in cfg.get('beams', []):
            period, offset = b.get('period', config.BAND_PERIOD), b.get('offset', 0.0)
            t = -offset
            while t < 20:
                if t >= 0:
                    times.append(t)
                t += period
        times.sort()
        gaps = [b - a for a, b in zip(times, times[1:])]
        if gaps and min(gaps) < config.BAND_MIN_GAP:
            print('  ← %s: 띠 간격 %.1f초 (최소 %.1f초) — WAVE로 매번 넘을 수 없음' % (title, min(gaps), config.BAND_MIN_GAP))
            problems += 1
    if usable == 0:
        problems += 1
    return problems


SITES = ['wiki', 'news', 'shop', 'video', 'mail', '404']


def overview():
    # 사이트 지도 한눈에 (S20): 사이트마다 문서 수 · 파란/빨간/낚시 링크 · 끊긴 링크(갈 문서가 없어 저절로 빨갛게 되는 것)
    # · 파란 링크가 3개보다 적은 문서. 페이지를 늘리거나 다른 AI가 만든 문서를 받을 때 이걸로 먼저 확인한다
    FULL = re.compile(r'\[\[([!~]?)([^\]|]+?)(?:\|(.+?))?\]\]')
    total_broken = 0
    print('%-6s %4s %6s %6s %6s %6s  %s' % ('사이트', '문서', '파란', '빨강', '낚시', '끊김', '파란 링크 3개 미만'))
    broken_list = []
    for sid in SITES:
        with open(os.path.join(BASE, 'data', 'stages', sid + '.json'), encoding='utf-8') as f:
            site = json.load(f)
        folder = os.path.join(BASE, 'data', 'pages', site['pages_dir'])
        docs = {}
        for name in sorted(os.listdir(folder)):
            if name.endswith('.json'):
                with open(os.path.join(folder, name), encoding='utf-8') as f:
                    doc = json.load(f)
                docs[doc['title']] = doc
        blue = red = bait = broken = 0
        thin = []
        for title, doc in docs.items():
            n_blue = 0
            for m in FULL.finditer(all_text(doc, site.get('layout'), docs)):
                mark, target = m.group(1), m.group(2)
                if mark == '!':
                    red += 1
                elif mark == '~':
                    bait += 1
                elif target in docs:
                    blue += 1
                    n_blue += 1
                else:
                    broken += 1
                    broken_list.append((sid, title, target))
            if n_blue < 3:
                thin.append('%s(%d)' % (title[:12], n_blue))
        total_broken += broken
        print('%-6s %4d %6d %6d %6d %6d  %s' % (sid, len(docs), blue, red, bait, broken, ', '.join(thin) or '-'))
    if broken_list:
        print('\n끊긴 링크 (사이트 · 문서 → 없는 대상):')
        for sid, title, target in broken_list[:40]:
            print('  %s · %s → %s' % (sid, title[:24], target))
    return 1 if total_broken else 0


if __name__ == '__main__':
    arg = sys.argv[1] if len(sys.argv) > 1 else 'wiki'
    sys.exit(overview() if arg == 'all' else main(arg))
