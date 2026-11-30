# 페이지(스테이지 하나) — 폭 1280, 세로로 긴 웹페이지 (PRD 10.1)
# 배경은 문서(data/pages/<사이트>/*.json)를 그 사이트 모양으로 배치한 것 (world/page_layout.py + 사이트별 레이아웃).
# 외전(PRD 21장)에서는 실제 웹페이지 글이 같은 형식으로 들어간다.
import json
import math
import os
import random
import re
from collections import deque

import config
from ui.draw import (fill_round_rect, round_corners, draw_icon, draw_image_part, draw_line, draw_rect, draw_circle, fill_rect, draw_static_text, get_image, text_width, fill_rect_rotated,
                     new_canvas, render_into, copy_texture)
from world.wiki_layout import WikiLayout
from world.news_layout import NewsLayout
from world.shop_layout import ShopLayout
from world.video_layout import VideoLayout
from world.mail_layout import MailLayout
from world.boss import CoreLayout
from world.home_layout import HomeLayout

LAYOUTS = {'wiki': WikiLayout, 'news': NewsLayout, 'shop': ShopLayout, 'video': VideoLayout, 'mail': MailLayout, 'core': CoreLayout, 'home': HomeLayout}   # 사이트 JSON의 layout → 레이아웃 클래스


# 사이트(스테이지) JSON에 없는 항목의 기본값 (PRD 11.2 스키마)
SITE_DEFAULTS = {
    'url': '/',
    'targets': [],
    'min_pages': 1,
    'min_hops': 2,
    'page_quota': 3,
    'par_time': 60,
    'autoscroll': 0,
    'dark': False,
    'darkness': False,    # 암흑 모드 (S16-1): 발 주변만 보임 — 스테이지 6 /404
    'pages': {},
    'layout': 'wiki',     # 문서 모양: wiki / news / shop / video / mail (LAYOUTS)
    'name': '',           # 홈·결과 페이지에 보일 사이트 이름 (비면 id)
}


def load_site(site_id):
    # data/stages/<id>.json(사이트 설정) + data/pages/<pages_dir>/*.json(문서들)을 읽는다
    with open(os.path.join(config.STAGE_DIR, site_id + '.json'), encoding='utf-8') as f:
        site = json.load(f)
    for key, value in SITE_DEFAULTS.items():
        site.setdefault(key, value)
    site['name'] = site['name'] or site['id']
    folder = os.path.join(config.PAGE_DIR, site['pages_dir'])
    site['docs'] = {}                                   # 제목 → 문서
    for name in sorted(os.listdir(folder)):
        if name.endswith('.json'):
            with open(os.path.join(folder, name), encoding='utf-8') as f:
                doc = json.load(f)
            site['docs'][doc['title']] = doc
    return site


LINK = re.compile(r'\[\[(!?)([^\]|]+?)(?:\|(.+?))?\]\]')   # [[제목]] [[제목|표시]] [[!빨간]]


def rewrite(value, fn):
    # 문서 안의 글(문자열)을 전부 fn으로 바꾼 사본 — 목록·사전 속까지 (문서 모양이 사이트마다 달라서)
    if isinstance(value, str):
        return fn(value)
    if isinstance(value, list):
        return [rewrite(v, fn) for v in value]
    if isinstance(value, dict):
        return {k: rewrite(v, fn) for k, v in value.items()}
    return value


def doc_texts(doc):
    # 문서에서 표기가 들어갈 수 있는 글 전부 (제목 빼고 문서 안의 모든 글) + 관련 기사 카드(뉴스 — 제목이 그 기사로 가는 링크)
    texts = []
    for key, value in doc.items():
        if key not in ('title', 'related'):
            rewrite(value, lambda t: texts.append(t))
    texts += ['[[%s]]' % card['title'] for card in doc.get('related', [])]
    return texts


def link_hops(site):
    # 시작 문서에서 파란 링크 몇 번 만에 갈 수 있는지 {제목: 단계} — 너비 우선 탐색 (PRD 11.3-7)
    docs = site['docs']
    hops = {site['start']: 0}
    queue = deque([site['start']])
    while queue:
        cur = queue.popleft()
        for text in doc_texts(docs[cur]):
            for m in LINK.finditer(text):
                nxt = m.group(2)
                if not m.group(1) and nxt in docs and nxt not in hops:   # 파란 링크이고 처음 닿는 문서
                    hops[nxt] = hops[cur] + 1
                    queue.append(nxt)
    return hops


def pick_goal(site):
    # 목표 후보 중 시작에서 갈 수 있고 min_hops단계 이상 떨어진 것 하나를 무작위로. {'page', 'keyword', 'hops'}
    hops = link_hops(site)
    usable = [t for t in site['targets'] if hops.get(t['page'], -1) >= site['min_hops']]
    if not usable:
        return {'page': None, 'keyword': '-', 'hops': 0}   # 목표 후보가 없는 사이트(만드는 중)는 목표 없이 둘러보기
    goal = dict(random.choice(usable))
    goal['hops'] = hops[goal['page']]
    return goal


def mark_goal(doc, keyword, fixed=None):
    # 목표 문서의 {{키워드|대체어}} 자리 중 하나를 뽑아 <<키워드>>로 바꾼 사본 (나머지 자리는 그대로 → 대체어로 보임)
    # fixed: 몇 번째 자리를 쓸지 정해 둠 (데모: 0 = 문서 맨 앞쪽 자리). None이면 무작위
    slot = re.compile(r'\{\{' + re.escape(keyword) + r'\|(.+?)\}\}')
    count = sum(len(slot.findall(t)) for t in doc_texts(doc))
    chosen = random.randrange(count) if fixed is None else min(fixed, count - 1)   # 몇 번째 자리를 쓸지
    seen = [0]

    def replace(m):
        hit = seen[0] == chosen
        seen[0] += 1
        return '<<' + keyword + '>>' if hit else m.group(0)

    # doc_texts와 같은 순서로 글을 훑으며 바꾼다 (센 자리 번호가 맞도록)
    return {k: (v if k in ('title', 'related') else rewrite(v, lambda t: slot.sub(replace, t))) for k, v in doc.items()}


def fit_text(text, size, width):
    # 글이 width보다 길면 뒤를 잘라 '…'를 붙인다 (출구 칸 글자처럼 좁은 칸에)
    if text_width(text, size) <= width:
        return text
    while text and text_width(text + '…', size) > width:
        text = text[:-1]
    return text + '…'


class Shifted:
    # 카메라를 dy만큼 옮긴 것처럼 (호버 조작 줄이 아래에서 올라오는 연출 — 그리기 목록을 그대로 아래로 밀어 그림)
    def __init__(self, camera, dy):
        self.y = camera.y + dy

    def to_screen(self, x, y):
        return x, y - self.y


class Page:
    def __init__(self, doc, titles, layout_cls=WikiLayout):
        # 문서 높이는 글 길이로 정한다: 아주 높은 페이지에 한 번 배치해 쓴 높이를 재고, 그 높이로 다시 배치
        # layout_cls: 사이트 모양 (위키·뉴스·쇼핑). 링크 색·페이지 밝기 같은 꾸밈 값도 여기서 가져온다
        self.style = layout_cls
        trial = layout_cls(config.PAGE_TRIAL_H, titles)
        used = config.PAGE_TRIAL_H - trial.build(doc)
        self.height = max(config.SCREEN_H, int(used + config.PAGE_BOTTOM_PAD))
        layout = layout_cls(self.height, titles)
        layout.build(doc)
        self.title = doc['title']
        self.items = layout.items      # 그리기 목록 (월드 좌표)
        self.links = layout.links      # 파란 링크 조각 (x, y, w, h, 글, 대상 문서, 링크 번호) — 데이터 조각
        self.exit_rect = layout.exit_rect   # 다음 문서 상자 (x, 아래 y, w, h) — 페이지 출구
        self.goals = layout.goals           # 목표 키워드 조각 (x, y, w, h) — 목표 문서에만 있음
        self.paragraphs = layout.paragraphs # 본문 문단 위치 — 보호된 문단 고르기용
        self.nest_spot = layout.nest_spot   # 댓글 둥지 자리 (기사 끝 댓글란) — 없으면 None
        self.review_spots = layout.review_spots   # 낮은 별점 리뷰 자리 (쇼핑몰)
        self.reco_items = layout.reco_items       # 상품 카드들 (쇼핑몰)
        self.sub_spot = layout.sub_spot           # 구독 단추 자리 (동영상)
        self.short_cards = layout.short_cards     # 쇼츠 카드 (동영상) — 있으면 카메라가 카드 단위로 넘어감
        self.baits = layout.baits           # 낚시 링크 조각 (x, y, w, h, 낚시 번호)
        self.hovers = layout.hovers         # 크롤러가 올라가면 반응하는 곳 (S20) — 카드 강조 · 플레이어 조작 줄
        self.hover_k = [0.0] * len(self.hovers)   # 곳마다 반응 정도 0~1 (천천히 켜지고 꺼짐)
        self.hover_point = None             # 크롤러 머리 (월드 좌표) — play_mode가 매 프레임 알려 줌
        self.deleted = doc.get('deleted', False)   # 삭제된 문서 (404): 위쪽 빨간 띠 + 가끔 지직거림
        self.darkness = doc.get('darkness', False) # 이 문서만 암흑 (보스 추격 페이지)
        self.trail = doc.get('trail')              # 빨간 '격리 경로' 링크의 대상 (보스 추격 — 이 링크를 따라가야 함)
        self.bait_urls = layout.bait_urls   # 낚시 번호 → 가짜 주소 (메일 피싱)
        self.sprung = {}                    # 낚시 번호 → [물고 난 뒤 지난 시간, 물린 x, 물린 y] (BAIT_REARM 동안 힘 빠짐)
        self.time = 0.0                     # 키워드 반짝임용
        self.parts = []                     # 다리 파츠 (play_mode가 사이트 설정 개수대로 무작위 배치)
        self.hazards = []                   # 위험 지점 [x, y, 반지름] — F2 시험용
        self.enemies = []                   # 적 (play_mode가 사이트 설정 개수대로 무작위 배치, world/enemies.py)
        # 링크 하나(여러 조각일 수 있음)마다: 가리키는 문서, 먹었는지, 먹은 뒤 지난 시간(번쩍임용)
        self.groups = {}
        for x, y, w, h, text, target, lid in self.links:
            self.groups.setdefault(lid, {'target': target, 'eaten': False, 'age': 0.0, 'reverted': None})
        self.bursts = []               # 수집 이펙트 [x, y, 나이]

    def eat_at(self, x, y):
        # 발이 (x, y)에 착지: 아직 안 먹은 링크 조각 상자(+여유) 안이면 그 링크를 먹고 돌려준다
        m = config.COLLECT_MARGIN
        for px, py, w, h, text, target, lid in self.links:
            group = self.groups[lid]
            if not group['eaten'] and px - m <= x <= px + w + m and py - m <= y <= py + h + m:
                group['eaten'] = True
                group['age'] = 0.0
                self.bursts.append([x, y, 0.0])
                return group
        return None

    def bait_at(self, x, y):
        # 발이 (x, y)에 착지: 힘이 남은 낚시 링크 조각 위면 물고(번호 돌려줌), 아니면 None. 여유 없이 글자 상자 안만
        for bx, by, w, h, bid in self.baits:
            if bid not in self.sprung and bx <= x <= bx + w and by <= y <= by + h:
                self.sprung[bid] = [0.0, x, y]
                return bid
        return None

    def part_at(self, x, y):
        # 발 착지 (x, y)에 있는 아직 안 주운 파츠 (없으면 None)
        for part in self.parts:
            if part.hit(x, y):
                return part
        return None

    def goal_at(self, x, y):
        # 발이 목표 키워드 상자(+여유) 안에 착지했는지 — 링크와 같은 판정
        m = config.COLLECT_MARGIN
        return any(px - m <= x <= px + w + m and py - m <= y <= py + h + m for px, py, w, h in self.goals)

    def eaten_count(self):
        # 이 문서에서 먹은 링크 수 (HUD '이 문서 n/N', 출구 조건)
        return sum(group['eaten'] for group in self.groups.values())

    def slot_rects(self, n):
        # 다음 문서 상자 안 칸 n개의 위치 [(x, y, w, h)] — 왼쪽 위부터 한 줄에 EXIT_COLS칸
        bx, by, bw, bh = self.exit_rect
        pad, gap, cols = config.EXIT_PAD, config.EXIT_GAP, config.EXIT_COLS
        w = (bw - pad * 2 - gap * (cols - 1)) / cols
        h = config.EXIT_SLOT_H
        top = by + bh - pad - config.EXIT_TITLE_H              # 제목 줄 아래부터
        return [(bx + pad + (i % cols) * (w + gap), top - (i // cols + 1) * h - (i // cols) * gap, w, h)
                for i in range(n)]

    def update(self, dt):
        self.time += dt
        for i, hv in enumerate(self.hovers):           # 머리가 그 곳 안(+여유)에 있으면 k → 1, 나가면 → 0
            x, y, w, h = hv['rect']
            p, m = self.hover_point, config.HOVER_MARGIN
            inside = p is not None and x - m <= p[0] <= x + w + m and y - m <= p[1] <= y + h + m
            step = dt / config.HOVER_FADE
            self.hover_k[i] = min(1.0, self.hover_k[i] + step) if inside else max(0.0, self.hover_k[i] - step)
        for part in self.parts:
            part.update(dt)
        for group in self.groups.values():
            group['age'] += dt
            if group['reverted'] is not None:
                group['reverted'] += dt
        for b in self.bursts:
            b[2] += dt
        for s in self.sprung.values():
            s[0] += dt
        self.sprung = {bid: s for bid, s in self.sprung.items() if s[0] < config.BAIT_REARM}   # 다시 힘이 참
        self.bursts = [b for b in self.bursts if b[2] < config.COLLECT_FX_TIME]

    def spawn(self):
        # 시작 위치: 문서 맨 위 가운데
        return config.SCREEN_W / 2, self.height - config.SPAWN_FROM_TOP

    DYNAMIC = ('link', 'bait', 'goal')            # 매 프레임 모양이 바뀌는 것 (먹은 링크 색 · 낚시 지직 · 목표 반짝임)

    def draw(self, camera):
        bottom, top = camera.y, camera.y + config.SCREEN_H   # 화면에 보이는 월드 y 범위
        if hasattr(camera, 'lo'):                    # 보스 구멍: 구멍에 보이는 높이만
            bottom, top = camera.lo, camera.hi
        a = self.style.ALPHA
        if getattr(config, 'WEB', False) and self.height <= config.SCREEN_H + 1 and not hasattr(camera, 'lo'):
            # 웹: 한 화면짜리 페이지(보스 아레나·홈)는 안 바뀌는 글·선·채움을 한 장에 그려 두고 다시 씀
            # (아레나 바닥 회로 선만 매 프레임 수백 번 그리던 것) — 바뀌는 링크·목표만 그 위에
            key = int(camera.y)
            if getattr(self, 'static_key', None) != key:
                if getattr(self, 'static_tex', None) is None:
                    self.static_tex = new_canvas()

                def paint():
                    fill_rect(0, 0, config.SCREEN_W, config.SCREEN_H, self.style.BG)
                    for it in self.items:
                        if it[0] not in self.DYNAMIC and not (it[2] < bottom or it[1] > top):
                            self.draw_item(it, camera, a)
                render_into(self.static_tex, paint)
                self.static_key = key
            copy_texture(self.static_tex, 0, 0, config.SCREEN_W, config.SCREEN_H, 0, 0, config.SCREEN_W, config.SCREEN_H)
            items = [it for it in self.items if it[0] in self.DYNAMIC]
        else:
            items = self.items
        for item in items:
            if item[2] < bottom or item[1] > top:            # 화면 밖은 그리지 않는다
                continue
            self.draw_item(item, camera, a)
        self.draw_hovers(camera, bottom, top, a)
        self.draw_over(camera, bottom, top)

    def draw_hovers(self, camera, bottom, top, a):
        # 크롤러가 올라간 곳 (S20): 카드 = 둥근 옅은 바탕을 깔고 카드를 그 위에 다시 그림,
        # 플레이어 = 아래쪽 그늘 + 조작 줄(재생 막대·단추)이 조금 아래에서 올라오며 나타남
        for hv, k in zip(self.hovers, self.hover_k):
            x, y, w, h = hv['rect']
            if k <= 0.01 or y + h < bottom or y > top:
                continue
            e = 1 - (1 - k) ** 3                          # 빨리 시작해 부드럽게 멈춤
            if hv['kind'] == 'zoom':                      # 상품 사진 확대: 사진 위 확대 상자 + 옆에 크게
                self.draw_zoom(hv, camera, e)
            elif hv['kind'] == 'link':                      # 링크 카드: 사진이 조금 밝아지고 제목에 밑줄
                if hv['shine'] is not None:
                    sx, sy, sw, sh = hv['shine']
                    fill_rect(sx, sy - camera.y, sw, sh, (255, 255, 255), config.HOVER_SHINE * e)
                for it in hv['overlay']:
                    self.draw_item(it, camera, a, e)
            elif hv['kind'] == 'card':
                p = hv['pad']
                hc = hv.get('color') or self.style.HOVER
                fill_round_rect(x - p, y - p - camera.y, w + 2 * p, h + 2 * p, hv['r'], hc, e)
                bg = tuple(int(b + (c - b) * e) for b, c in zip(self.style.BG, hc))
                for it in hv['items']:
                    if it[0] == 'corners':
                        cx, cy, cw, ch, r = it[3:8]
                        round_corners(cx, cy - camera.y, cw, ch, r, bg)   # 사진 모서리 덮개도 강조 바탕색으로
                    else:
                        self.draw_item(it, camera, a)
                for it in hv['overlay']:                  # 호버할 때만 보이는 것 (⋮ 단추)
                    self.draw_item(it, camera, a, e)
            else:
                for i in range(config.HOVER_SHADE_STEPS):   # 아래쪽 그늘: 아래로 갈수록 진하게
                    sh = config.HOVER_SHADE_H / config.HOVER_SHADE_STEPS
                    fill_rect(x, y + i * sh - camera.y, w, sh, (0, 0, 0), 0.5 * e * (1 - i / config.HOVER_SHADE_STEPS))
                cam = Shifted(camera, (1 - e) * config.HOVER_RISE)
                for it in hv['overlay']:
                    self.draw_item(it, cam, a, e)

    def draw_zoom(self, hv, camera, e):
        # 크롤러 머리가 있는 곳을 가운데로 한 확대 상자(사진의 ZOOM_LENS만큼)를 사진 위에 표시하고,
        # 그 부분을 옆 창(hv['panel'])에 크게 그린다 — 실제 쇼핑몰의 '마우스를 올리면 확대'
        x, y, w, h = hv['rect']
        p = self.hover_point
        if p is None:
            return
        lens = config.ZOOM_LENS
        u = min(max((p[0] - x) / w - lens / 2, 0.0), 1 - lens)              # 확대할 곳 (왼쪽 위 비율)
        v = min(max(1 - (p[1] - y) / h - lens / 2, 0.0), 1 - lens)
        u, v = round(u, 2), round(v, 2)                                      # 조금씩 움직일 때 같은 그림을 다시 씀
        lx, ly = x + u * w, y + (1 - v - lens) * h - camera.y
        fill_rect(lx, ly, lens * w, lens * h, (255, 255, 255), 0.22 * e)    # 사진 위 확대 상자
        draw_rect(lx, ly, lens * w, lens * h, 1, (120, 120, 120), e)
        px, py, pw, ph = hv['panel']
        fill_rect(px - 1, py - 1 - camera.y, pw + 2, ph + 2, (120, 120, 120), e)
        fill_rect(px, py - camera.y, pw, ph, self.style.BG, e)
        draw_image_part(hv['image'], u, v, lens, lens, px, py - camera.y, pw, ph, e)

    def draw_item(self, item, camera, a, fade=1.0):
        # 그리기 목록의 한 줄 (글 · 선 · 사각 · 채움 · 둥근 채움 · 모서리 덮개 · 그림 · 링크 · 낚시 · 목표)
        # fade: 나타나는 중인 것(호버 조작 줄)의 투명도 — 채움까지 같이 흐려짐
        if True:
            kind = item[0]
            if kind == 'text':
                x, y, text, size, font, color = item[3:]
                sx, sy = camera.to_screen(x, y)
                draw_static_text(sx, sy, text, size, color, a * fade if fade < 1 else a, font)
            elif kind == 'line':
                x1, y1, x2, y2, width, color = item[3:]
                draw_line(x1, y1 - camera.y, x2, y2 - camera.y, width, color, a * fade if fade < 1 else a)
            elif kind == 'rect':
                x, y, w, h, color = item[3:]
                draw_rect(x, y - camera.y, w, h, 1, color, a)
            elif kind == 'fill':
                x, y, w, h, color = item[3:]
                fill_rect(x, y - camera.y, w, h, color, fade)
            elif kind == 'round':
                x, y, w, h, r, color = item[3:]
                fill_round_rect(x, y - camera.y, w, h, r, color, fade)
            elif kind == 'corners':
                x, y, w, h, r, color = item[3:]
                round_corners(x, y - camera.y, w, h, r, color)
            elif kind == 'crop':
                x, y, w, h, name, (u, v, s, vs) = item[3:]
                if not draw_image_part(name, u, v, s, vs, x, y - camera.y, w, h, a):
                    self.draw_image(x, y - camera.y, w, h, name, a)   # 그림이 없음: 빈 자리 표시
            elif kind == 'icon':
                x, y, size, name, color, fallback = item[3:]
                if not draw_icon(name, x, y - camera.y, size, size, color, fade):
                    for it in fallback:                      # 아이콘 그림이 아직 없음: 도형으로
                        self.draw_item(it, camera, a, fade)
            elif kind == 'image':
                x, y, w, h, name = item[3:]
                self.draw_image(x, y - camera.y, w, h, name, a)
            elif kind == 'link':
                x, y, text, size, lid = item[3:]
                group = self.groups[lid]
                if group['reverted'] is not None and not group['eaten']:
                    self.draw_reverted(x, y - camera.y, text, size, group['reverted'])
                elif group['eaten']:
                    # 먹은 링크: 하얗게 번쩍였다가 방문한 링크 색(보라)으로, 페이지 밝기로 가라앉음
                    k = min(1.0, group['age'] / config.COLLECT_FX_TIME)
                    color = tuple(int(w + (v - w) * k) for w, v in zip(config.COLOR_WHITE, self.style.VISITED))
                    draw_static_text(x, y - camera.y, text, size, color, 1 + (a * config.EATEN_SHELL - 1) * k)   # 글자가 빠져나간 흐린 껍데기
                else:
                    # 먹을 수 있는 링크: 페이지 글보다 밝게 (밟을 수 있다는 표시)
                    draw_static_text(x, y - camera.y, text, size, self.style.LINK, config.LINK_ALPHA)
                    if self.style.LINK_UNDERLINE:                # 밑줄 링크 (뉴스)
                        draw_line(x, y - camera.y - 1, x + text_width(text, size), y - camera.y - 1, 1, self.style.LINK)
            elif kind == 'bait':
                self.draw_bait(*item[3:], camera, a)
            elif kind == 'goal':
                # 목표 키워드: 금색, 밝기가 숨쉬듯 오르내리고 아래에 금색 밑줄
                x, y, text, size = item[3:]
                glow = 0.75 + 0.25 * math.sin(self.time * config.GOAL_PULSE)
                draw_static_text(x, y - camera.y, text, size, config.COLOR_GOLD, glow, 'bold')
                draw_line(x, y - camera.y - 2, x + text_width(text, size, 'bold'), y - camera.y - 2, 2, config.COLOR_GOLD, glow)

    def draw_over(self, camera, bottom, top):
        # 페이지 글 위에 그리는 것: 삭제 띠 · 다리 파츠 · 낚시 턱 · 먹은 자리 이펙트
        if self.deleted:
            self.draw_deleted(camera)
        for part in self.parts:                    # 다리 파츠 (페이지 글 위, 크롤러 아래)
            if not part.taken and bottom - 20 <= part.y <= top + 20:
                part.draw(camera)
        for age, x, y in self.sprung.values():     # 낚시 링크가 문 자리: 이빨 달린 턱이 콱 다물림 (피싱은 낚싯줄을 play_mode가 그림)
            if age < config.BAIT_SNAP_TIME and self.style.BAIT_PREFIX:
                draw_jaws(x, y - camera.y, age / config.BAIT_SNAP_TIME)
        # 수집 이펙트: 착지한 자리에서 링크 색 원이 퍼지며 사라짐
        for x, y, age in self.bursts:
            k = age / config.COLLECT_FX_TIME
            draw_circle(x, y - camera.y, 4 + config.COLLECT_FX_R * k, 2, self.style.LINK, 1 - k)

    def prewarm(self, canvas):
        # 처음 그릴 때 멈칫하지 않게 (S19-3): 문서 속 그림을 미리 읽고, 페이지 전체를 한 화면씩 빈 텍스처에 한 번 그려
        # 글자 그림을 미리 만들어 둔다 — 문서를 여는 순간(창이 열리는 연출 뒤)에 한 번
        from ui.draw import render_into

        class Cam:
            y = 0.0

            def to_screen(self, x, y):
                return x, y - self.y
        for item in self.items:
            if item[0] == 'image':
                get_image(item[7])
        cam = Cam()
        y = 0.0
        while y < self.height:
            cam.y = y
            render_into(canvas, lambda: self.draw(cam))
            y += config.SCREEN_H

    def draw_deleted(self, camera):
        # 삭제된 문서: 머리글 바로 아래 빨간 띠 '404 Not Found' + 화면 곳곳에 가로로 어긋나는 지직 줄 (DELETED_GLITCH마다 바뀜)
        y = self.height - config.DELETED_BAR_TOP - camera.y
        if -40 < y < config.SCREEN_H:
            fill_rect(0, y, config.SCREEN_W, config.DELETED_BAR_H, (120, 20, 24), 0.92)
            draw_static_text(24, y + 8, '404 Not Found', 16, (255, 255, 255), 1.0, 'bold')
            draw_static_text(170, y + 9, '이 페이지는 삭제되었습니다 — 남은 조각만 크롤링할 수 있습니다', 13, (240, 200, 200))
        seed = int(self.time / config.DELETED_GLITCH)
        for k in range(4):                                  # 지직 줄: 무작위 높이·폭 (같은 순간엔 같은 모양)
            h = (seed * 7919 + k * 104729) % 1000 / 1000
            if h < 0.45:
                continue
            gy = (h * 997 % 1) * config.SCREEN_H
            gx = (h * 571 % 1) * config.SCREEN_W * 0.6
            fill_rect(gx, gy, config.SCREEN_W * (0.2 + h * 0.4), 2 + k, (255, 60, 80) if k % 2 else (80, 220, 255), 0.25)

    def draw_bait(self, x, y, text, size, bid, camera, a):
        # 낚시 링크: 평소엔 파란 링크와 똑같다. 가끔 아주 잠깐 빨갛게 지직거리는 게 유일한 티 (읽고 피하는 적)
        sy = y - camera.y
        if bid in self.sprung:                       # 물고 난 뒤: 힘 빠진 흐린 빨강 (다시 힘이 찰 때까지 안전)
            draw_static_text(x, sy, text, size, config.WIKI_REDLINK, a * 0.6)
            return
        phase = (self.time + bid * 0.37) % config.BAIT_FLICKER
        glitch = phase < config.BAIT_GLITCH and self.style.BAIT_PREFIX   # 피싱(메일)은 지직거리지도 않음 — 주소로만 알아봄
        color = config.COLOR_RED if glitch else self.style.LINK
        dx = 1.5 if glitch else 0.0
        draw_static_text(x + dx, sy, text, size, color, config.LINK_ALPHA)
        if self.style.LINK_UNDERLINE:
            draw_line(x + dx, sy - 1, x + dx + text_width(text, size), sy - 1, 1, color)

    def revert(self, group):
        # 되돌리기 봇이 먹힌 링크를 되돌림: 다시 먹을 수 있는 파란 링크로, diff 연출 시작
        group['eaten'] = False
        group['reverted'] = 0.0

    def draw_reverted(self, x, y, text, size, age):
        # 되돌린 링크: 위키 문서 비교(diff)처럼 빨간 배경 + 취소선(지워짐) → 초록 배경(복구됨) → 파란 링크
        w = text_width(text, size)
        h = size + 6
        if age < config.REVERT_DEL_TIME:
            fill_rect(x - 3, y - 3, w + 6, h, config.COLOR_RED, 0.55)
            draw_static_text(x, y, text, size, config.COLOR_WHITE)
            draw_line(x - 2, y + h / 2 - 3, x + w + 2, y + h / 2 - 3, 2, config.COLOR_WHITE)   # 취소선
        else:
            k = min(1.0, (age - config.REVERT_DEL_TIME) / config.REVERT_ADD_TIME)
            fill_rect(x - 3, y - 3, w + 6, h, config.COLOR_GREEN, 0.5 * (1 - k))
            draw_static_text(x, y, text, size, self.style.LINK, config.LINK_ALPHA)

    def draw_exit(self, camera, choices, need, time, fill):
        # 다음 문서 상자. need = 출구가 열리려면 더 먹어야 할 링크 수 (0이면 열림)
        # choices = [(칸에 쓸 글, 갈 문서, 뒤로인지)] — play_mode가 방문 대기열과 뒤로 기록으로 만든다
        # fill = (밟고 있는 칸의 문서, 0~1) — 그 칸이 왼쪽부터 주황으로 차오른다
        bx, by, bw, bh = self.exit_rect
        y = by - camera.y
        if y > config.SCREEN_H or y + bh < 0:
            return
        size = config.WIKI_FONT_BODY
        title_y = y + bh - config.EXIT_PAD - 18
        if need > 0:
            # 잠김: 회색 점선 상자 + 남은 수
            self.draw_dashed(bx, y, bw, bh, config.COLOR_GRAY)
            draw_static_text(bx + config.EXIT_PAD, title_y, '다음 문서', config.WIKI_FONT_H3, config.COLOR_GRAY, 1.0, 'bold')
            draw_static_text(bx + config.EXIT_PAD, y + bh / 2 - 20, '이 문서에서 링크를 %d개 더 먹으면 열립니다.' % need,
                             size, config.COLOR_GRAY)
            return
        # 열림: 주황 테두리가 깜빡이고, 칸마다 갈 문서
        glow = 0.6 + 0.4 * math.sin(time * config.EXIT_PULSE)       # 0.2 ~ 1.0 사이로 숨쉬듯
        fill_rect(bx, y, bw, bh, config.WIKI_BOX_BG, 0.8)
        draw_rect(bx, y, bw, bh, 2, config.COLOR_ORANGE, glow)
        draw_static_text(bx + config.EXIT_PAD, title_y, '다음 문서', config.WIKI_FONT_H3, config.COLOR_ORANGE, 1.0, 'bold')
        if not choices:
            draw_static_text(bx + config.EXIT_PAD, y + bh / 2 - 20, '갈 수 있는 문서가 없습니다. 링크를 더 먹어 보세요.',
                             size, config.WIKI_SUBTLE)
        for (sx, sy, w, h), (label, title, back) in zip(self.slot_rects(len(choices)), choices):
            color = config.WIKI_SUBTLE if back else self.style.LINK         # 뒤로 칸은 회색, 새 문서 칸은 링크 색
            fill_rect(sx, sy - camera.y, w, h, config.COLOR_BG)
            if title == fill[0]:
                fill_rect(sx, sy - camera.y, w * fill[1], h, config.COLOR_ORANGE, 0.35)   # 연속으로 밟은 만큼 차오름
            draw_rect(sx, sy - camera.y, w, h, 1, color)
            label = fit_text(label, size, w - 20)                        # 칸보다 길면 끝을 …로
            draw_static_text(sx + 12, sy - camera.y + h / 2 - 9, label, size, color)

    def draw_dashed(self, x, y, w, h, color):
        # 점선 사각형 — EXIT_DASH 길이 토막을 한 칸씩 건너뛰며 긋는다
        d = config.EXIT_DASH
        for i in range(0, int(w), d * 2):
            draw_line(x + i, y, x + min(w, i + d), y, 1, color)
            draw_line(x + i, y + h, x + min(w, i + d), y + h, 1, color)
        for i in range(0, int(h), d * 2):
            draw_line(x, y + i, x, y + min(h, i + d), 1, color)
            draw_line(x + w, y + i, x + w, y + min(h, i + d), 1, color)

    def draw_image(self, x, y, w, h, name, alpha):
        # 직접 만든 그림이 assets/images/에 있으면 그리고, 없으면 빈 자리 표시
        image = get_image(name)
        if image is not None:
            image.opacify(alpha)
            image.draw_to_origin(x, y, w, h)
        else:
            # 그림이 아직 없음: 어두운 판 + X + 파일 이름 (docs/IMAGES.md 요청서대로 만들어 넣으면 바로 보임)
            fill_rect(x, y, w, h, config.WIKI_BOX_BG, alpha)
            draw_rect(x, y, w, h, 1, config.WIKI_BORDER, alpha)
            draw_line(x, y, x + w, y + h, 1, config.WIKI_BORDER, alpha)
            draw_line(x, y + h, x + w, y, 1, config.WIKI_BORDER, alpha)
            if w > 80:
                tw = text_width(name, 11)
                fill_rect(x + (w - tw) / 2 - 4, y + h / 2 - 9, tw + 8, 18, config.COLOR_BG)
                draw_static_text(x + (w - tw) / 2, y + h / 2 - 7, name, 11, config.WIKI_SUBTLE)


def draw_jaws(x, y, k):
    # 덫 턱: 위·아래 턱이 이빨을 세우고 (x, y)로 콱 다물렸다가 흐려진다. k = 0 → 1
    close = min(1.0, k / 0.35)                       # 앞 35% 동안 다물림
    gap = config.BAIT_JAW_GAP * (1 - close)
    alpha = 1.0 if k < 0.6 else (1 - k) / 0.4
    w = config.BAIT_JAW_W
    for side in (1, -1):                             # 위턱(+) · 아래턱(-)
        jy = y + side * (gap + 4)
        fill_rect(x - w / 2, jy - 2 + side * 2, w, 4, config.COLOR_RED, alpha)
        for i in range(5):                           # 이빨: 턱에서 가운데로 향한 작은 마름모
            tx = x - w / 2 + 4 + i * (w - 8) / 4
            fill_rect_rotated(tx, jy - side * 2, 5, 5, math.pi / 4, config.COLOR_WHITE, alpha)
