# 뉴스 사이트 레이아웃 — 해외 공영 방송 뉴스 기사 페이지의 화면 구성을 레퍼런스로 배치한다 (PRD 10.1, S10-2, S20 다시 짬).
# 이름·로고는 실제 언론사가 아닌 가상의 'W·E·B 뉴스'. 글 배치·링크·문단·출구는 PageLayout 공통.
# 다크·화이트 두 모드 (색 이름은 맨 아래 theme.register). 호버(S20): 메뉴·버튼·주제 칩은 뒤에 회색 네모,
# '더 보기' 기사는 제목에 밑줄이 쳐지고 사진이 조금 밝아짐.
#
# 메인 화면 (kind: home, S20): top_left [기사 2] · lead 머리기사 · top_right [기사 3] · row [사진 카드 4]
#   · watch [영상 카드 4] (watch_title) · sections [{name, stories [큰 기사 + 글 기사 3], row [사진 카드]}]
#   기사 = {title, summary?, image?, time?, section?, video?, live?} — title을 [[제목]]으로 쓰면 그 기사가 있을 때 파란 링크
#
# 기사 문서 (data/pages/news/*.json):
#   title, section(분야), time(올린 시각 글), author, role(직함)
#   lead: {image, caption, credit}           대표 사진 (16:9)
#   blocks: ['p', 글] / ['h2', 소제목] / ['img', {image, caption, credit}] / ['quote', 글]
#   topics: [주제, ...]                      기사 끝 주제 칩 (없으면 분야 하나)
#   related: [{title, image, summary?, time?}, ...]   '더 보기' 기사 (제목이 그 기사로 가는 링크, 사진은 오른쪽)
import sys

import config
from ui.draw import text_width
from world import theme
from world.page_layout import PageLayout

NEWS_DEFAULTS = {
    'section': '기술',
    'time': '3시간 전',
    'author': '김웹 기자',
    'role': '기술 담당',
    'blocks': [],
    'related': [],
}

# 색 (S20 — 다크·화이트 두 모드, world/theme.py가 모드에 맞는 값으로 바꿔 끼움)
PALETTE = {
    'dark': {'BG': (14, 14, 14), 'FG': (240, 240, 240), 'SUB': (150, 150, 150), 'LINE': (58, 58, 58),
             'STRONG': (200, 200, 200), 'CHIP': (38, 38, 38), 'BTN_BG': (240, 240, 240), 'BTN_FG': (14, 14, 14),
             'FOOT': (0, 0, 0)},
    'light': {'BG': (255, 255, 255), 'FG': (20, 20, 20), 'SUB': (84, 84, 84), 'LINE': (224, 224, 224),
              'STRONG': (50, 50, 50), 'CHIP': (242, 242, 242), 'BTN_BG': (20, 20, 20), 'BTN_FG': (255, 255, 255),
              'FOOT': (255, 255, 255)},
}
#   BG 바탕 · FG 글·아이콘 · SUB 시각·캡션·직함 · LINE 얇은 구분선 · STRONG 굵은 구분선(관련 기사 위)
#   CHIP 주제 칩·언어 단추 바탕 · BTN_BG/BTN_FG 로고 블록·회원가입 단추 · FOOT 바닥글 바탕
CREDIT_BG, CREDIT_FG = (20, 20, 20), (235, 235, 235)   # 사진 오른쪽 아래 출처 딱지 (사진 위라 모드와 상관없이)
NAV = ['홈', '뉴스', '스포츠', '비즈니스', '기술', '건강', '문화', '여행', '지구', '오디오', '영상', '라이브']
FOOTER_LINKS = ['이용 약관', '회사 소개', '개인정보 처리방침', '쿠키', '접근성 도움말', '문의하기', '광고 문의', '도움말']
IMG_W, IMG_H = 680, 383      # 본문 사진 (16:9)
WIDE_W = 900                 # 대표 사진은 기사 단보다 넓게 (가운데)
MORE_IMG_W, MORE_IMG_H = 240, 135   # '더 보기' 사진
FRONT_X = 80                 # 메인 화면 좌우 여백
LIVE = (210, 20, 30)         # 라이브 표시 (빨강)
BAND_BG, BAND_FG, BAND_SUB = (24, 26, 30), (240, 240, 240), (160, 160, 160)   # '꼭 볼 영상' 띠 (두 모드 모두 어둡게)


class NewsLayout(PageLayout):
    BODY_SIZE = 16
    LINE_H = 28
    TEXT = (225, 225, 225)            # (글색·링크색·밝기는 맨 아래 theme.register로 모드마다 바뀜)
    LINK = (110, 190, 255)            # 먹을 수 있는 링크: 하늘색 + 밑줄
    VISITED = (170, 150, 220)
    REDLINK = (235, 120, 105)
    ALPHA = 0.6
    CONTENT_X = 300                   # 가운데 680px 기사 단
    CONTENT_W = IMG_W
    LINK_UNDERLINE = True
    HEADER_H = 64
    NAV_H = 44

    def build(self, doc):
        doc = dict(NEWS_DEFAULTS, **doc)
        top = self.height
        self.fill(0, 0, config.SCREEN_W, top, BG)
        self.header(top)
        if doc.get('kind') == 'home':
            return self.front(doc, top)                       # 메인 화면
        y = self.nav(doc, top - self.HEADER_H)
        y = self.title_area(doc, y - 40)
        if 'lead' in doc:
            y = self.lead_photo(doc['lead'], y)
        y = self.body(doc, y)
        y = self.topics(doc, y)
        y = self.comments(y)
        y = self.related(doc, y)
        y = self.exit_box(y)
        return self.footer(y)

    # ── 머리글 ──
    def logo(self, x, mid, size):
        # 블록 로고: 사각형 세 개에 W·E·B (가상의 언론사)
        for i, ch in enumerate('WEB'):
            bx = x + i * (size + 6)
            self.fill(bx, mid - size / 2, size, size, BTN_BG)
            self.text_mid(bx + (size - text_width(ch, int(size * 0.62), 'bold')) / 2, mid, ch, int(size * 0.62), 'bold', BTN_FG)
        return x + 3 * (size + 6) - 6

    def text_button(self, x, mid, label, size, kind, color, pad=8):
        # 글 단추 (메뉴·로그인·바닥글 링크): 크롤러가 올라가면 뒤에 회색 네모 (hover 'card', 둥글지 않게)
        start = len(self.items)
        w = self.text_mid(x, mid, label, size, kind, color)
        h = size + 10
        self.hover('card', x, mid - h / 2, w, h, start, r=0, pad=pad)
        return w

    def header(self, top):
        # ≡·검색 아이콘 · 가운데 블록 로고 · 오른쪽 회원가입 단추 · 로그인
        mid = top - self.HEADER_H / 2
        s = len(self.items)
        self.icon('menu', 24, mid - 11, 22, FG, len(self.items))
        self.icon('search', 50, mid - 11, 22, FG, len(self.items))
        self.hover('card', 24, mid - 11, 48, 22, s, r=0, pad=6)
        size = 36
        self.logo((config.SCREEN_W - (3 * size + 12)) / 2, mid, size)
        r = config.SCREEN_W - 32
        lw = text_width('로그인', 15, 'bold')
        self.text_button(r - lw, mid, '로그인', 15, 'bold', FG)
        bw = text_width('회원가입', 15, 'bold') + 36
        bx = r - lw - 28 - bw
        self.fill(bx, mid - 22, bw, 44, BTN_BG)
        self.text_mid(bx + 18, mid, '회원가입', 15, 'bold', BTN_FG)
        self.line(0, top - self.HEADER_H, config.SCREEN_W, top - self.HEADER_H, 1, LINE)

    def nav(self, doc, y):
        # 가운데 정렬 메뉴 줄 — 지금 분야는 굵은 밑줄. 오디오 앞에 세로 구분선
        h = self.NAV_H
        mid = y - h / 2
        gap = 20
        widths = [text_width(n, 15, 'bold') for n in NAV]
        cx = (config.SCREEN_W - (sum(widths) + gap * (len(NAV) - 1))) / 2
        active = '홈' if doc.get('kind') == 'home' else doc['section'] if doc['section'] in NAV else '뉴스'
        for name, w in zip(NAV, widths):
            if name == '오디오':
                self.line(cx - gap / 2, y - h + 8, cx - gap / 2, y - 8, 1, LINE)
            self.text_button(cx, mid, name, 15, 'bold', FG, pad=6)
            if name == active:
                self.fill(cx - 8, y - h, w + 16, 3, FG)
            cx += w + gap
        self.line(0, y - h, config.SCREEN_W, y - h, 1, LINE)
        return y - h

    # ── 메인 화면 (kind: home, S20) ──
    def front(self, doc, top):
        # 위: [왼쪽 사진 기사 2] [가운데 큰 머리기사] [오른쪽 글 기사 3] → 사진 카드 4 → '꼭 볼 영상' 어두운 띠 → 분야 묶음들
        y = self.nav(doc, top - self.HEADER_H) - 36
        x0, full = FRONT_X, config.SCREEN_W - 2 * FRONT_X
        lw, cw, rw, gap = 300, 520, 260, 20
        cx, rx = x0 + lw + gap, x0 + lw + gap + cw + gap
        ly = y
        for i, st in enumerate(doc.get('top_left', [])):
            if i:
                self.line(x0, ly, x0 + lw, ly, 1, LINE)
                ly -= 20
            ly = self.story(st, x0, ly, lw, 19, image_h=lw * 9 // 16) - 20
        my = self.story(doc['lead'], cx, y, cw, 28, image_h=cw * 9 // 16, line_h=38) if doc.get('lead') else y
        ry = y
        for i, st in enumerate(doc.get('top_right', [])):
            if i:
                self.line(rx, ry, rx + rw, ry, 1, LINE)
                ry -= 20
            ry = self.story(st, rx, ry, rw, 19) - 20
        y = min(ly, my, ry) - 30
        y = self.card_row(doc.get('row', []), x0, y, full)
        if doc.get('watch'):
            y = self.watch_band(doc['watch'], doc.get('watch_title', '꼭 볼 영상'), y - 10)
        for sec in doc.get('sections', []):
            y = self.front_section(sec, x0, y - 20, full)
        return self.footer(self.exit_box(y - 10))

    def story(self, st, x, y, w, size, image_h=0, line_h=None, fg=None, sub=None):
        # 기사 하나: (사진 — 영상이면 왼쪽 아래 ▶ 네모) · (라이브 표시) · 굵은 제목 · 요약 · '시각 | 분야'
        # 제목이 이 사이트에 있는 기사면 파란 링크(먹을 수 있음), 없으면 보통 글 — 나중에 그 제목의 기사를 만들면 저절로 링크가 됨
        # 크롤러가 올라가면 제목에 밑줄이 쳐지고 사진이 조금 밝아짐 (hover 'link')
        fg, sub = fg or FG, sub or SUB
        top = y
        shine = None
        if image_h:
            self.image(x, y - image_h, w, image_h, st['image'])
            shine = (x, y - image_h, w, image_h)
            if st.get('video'):
                b = max(36, image_h // 4)
                self.fill(x, y - image_h, b, b, (0, 0, 0))
                self.icon('play', x + b * 0.25, y - image_h + b * 0.25, b * 0.5, (255, 255, 255), len(self.items))
            y -= image_h + 12
        if st.get('live'):
            self.round(x, y - size + 4, size - 8, size - 8, (size - 8) / 2, LIVE)
            self.text_mid(x + size, y - size / 2 + 2, '라이브', size, 'bold', LIVE)
            y -= size + 8
        title = st['title']
        if title.startswith('[[') and title.endswith(']]') and title[2:-2] not in self.titles:
            title = title[2:-2]                                   # 아직 없는 기사: 링크 대신 보통 글
        start = len(self.items)
        linked = title.startswith('[[')
        y = self.paragraph(title if linked else '**' + title + '**', x, y, w, size, fg, line_h or int(size * 1.4))
        lines = self.underlines(start, self.LINK if linked else fg)
        if st.get('summary'):
            y = self.paragraph(st['summary'], x, y - 8, w, 14, fg, 22)
        if st.get('time') or st.get('section'):
            y -= 10
            sx = x
            if st.get('time'):
                sx += self.text_mid(x, y - 8, st['time'], 12, 'ui', sub) + 20
                if st.get('section'):
                    self.line(sx - 10, y - 16, sx - 10, y, 1, sub)     # 시각 | 분야
            if st.get('section'):
                self.text_mid(sx, y - 8, st['section'], 12, 'ui', sub)
            y -= 18
        self.hover('link', x, y, w, top - y, len(self.items), lines, shine=shine)
        return y

    def card_row(self, stories, x, y, w, fg=None, sub=None):
        # 사진 카드 한 줄 (4장) — 가장 긴 카드 아래로
        if not stories:
            return y
        n, gap = len(stories), 20
        cw = (w - gap * (n - 1)) / n
        lowest = y
        for i, st in enumerate(stories):
            lowest = min(lowest, self.story(st, x + i * (cw + gap), y, cw, 17, image_h=int(cw * 9 / 16), fg=fg, sub=sub))
        return lowest - 30

    def section_head(self, name, x, y, w, color):
        # 분야 머리: 굵은 선 + 굵은 이름 + ›
        self.fill(x, y - 2, w, 2, color)
        nw = self.text_mid(x, y - 26, name, 17, 'bold', color)
        self.line(x + nw + 8, y - 20, x + nw + 13, y - 26, 2, color)
        self.line(x + nw + 13, y - 26, x + nw + 8, y - 32, 2, color)
        return y - 56

    def watch_band(self, stories, title, y):
        # '꼭 볼 영상': 화면 폭 어두운 띠 (화이트 모드에서도 어둡게) + 영상 카드 (사진 왼쪽 아래 ▶)
        top = y
        start = len(self.items)
        x0, w = FRONT_X, config.SCREEN_W - 2 * FRONT_X
        y = self.section_head(title, x0, y - 30, w, BAND_FG)
        y = self.card_row(stories, x0, y, w, fg=BAND_FG, sub=BAND_SUB)
        bottom = y - 10
        self.items.insert(start, ('fill', bottom, top, 0, bottom, config.SCREEN_W, top - bottom, BAND_BG))   # 띠는 카드 밑에
        return bottom - 20

    def front_section(self, sec, x, y, w):
        # 분야 묶음: 머리 → 왼쪽 큰 사진 기사 + 오른쪽 글 기사들, 그 아래 사진 카드 줄(있으면)
        y = self.section_head(sec['name'], x, y, w, STRONG)
        stories = sec.get('stories', [])
        if not stories:
            return y
        half = (w - 30) / 2
        ly = self.story(stories[0], x, y, half, 24, image_h=int(half * 9 / 16), line_h=32)
        ry = y
        for i, st in enumerate(stories[1:4]):
            if i:
                self.line(x + half + 30, ry, x + w, ry, 1, LINE)
                ry -= 20
            ry = self.story(st, x + half + 30, ry, half, 19) - 20
        y = min(ly, ry) - 30
        return self.card_row(sec.get('row', []), x, y, w)


    # ── 기사 ──
    def title_area(self, doc, y):
        # 큰 제목(여러 줄) → 왼쪽 시각 · 오른쪽 공유·저장 → 기자 이름(굵게)과 직함
        x, w = self.left, self.CONTENT_W
        y = self.paragraph('**' + doc['title'] + '**', x, y, w, 32, FG, 44)
        y -= 18
        mid = y - 10
        self.text_mid(x, mid, doc['time'], 13, 'ui', SUB)
        rx = x + w
        for label, name in [('저장', 'save'), ('공유', 'share')]:   # [글 아이콘] 단추 (오른쪽부터)
            bw = text_width(label, 14, 'bold') + 26
            rx -= bw
            start = len(self.items)
            self.text_mid(rx, mid, label, 14, 'bold', FG)
            self.icon(name, rx + bw - 20, mid - 9, 18, FG, len(self.items))
            self.hover('card', rx, mid - 12, bw, 24, start, r=0, pad=6)
            rx -= 22
        y -= 40
        self.text_mid(x, y - 10, doc['author'], 16, 'bold', FG)
        self.text_mid(x, y - 32, doc['role'], 13, 'ui', SUB)
        return y - 60

    def credit(self, ph, x, y, w):
        # 사진 오른쪽 아래 출처 딱지
        if ph.get('credit'):
            cw = text_width(ph['credit'], 12) + 20
            self.fill(x + w - cw, y, cw, 24, CREDIT_BG)
            self.text_mid(x + w - cw + 10, y + 12, ph['credit'], 12, 'ui', CREDIT_FG)

    def lead_photo(self, ph, y):
        # 대표 사진: 기사 단보다 넓게 가운데 (WIDE_W, 16:9) + 출처 · 아래 캡션은 기사 단에
        x = (config.SCREEN_W - WIDE_W) / 2
        h = WIDE_W * 9 // 16
        self.image(x, y - h, WIDE_W, h, ph['image'])
        self.credit(ph, x, y - h, WIDE_W)
        y -= h + 10
        if ph.get('caption'):
            y = self.paragraph(ph['caption'], self.left, y, self.CONTENT_W, 13, SUB, 20)
        return y - 28

    def photo(self, ph, y):
        # 본문 사진 (기사 단 폭, 16:9) + 출처 + 캡션
        x = self.left
        self.image(x, y - IMG_H, IMG_W, IMG_H, ph['image'])
        self.credit(ph, x, y - IMG_H, IMG_W)
        y -= IMG_H + 8
        if ph.get('caption'):
            y = self.paragraph(ph['caption'], x, y, IMG_W, 13, SUB, 20)
        return y - 20

    def body(self, doc, y):
        x, w = self.left, self.CONTENT_W
        for block in doc['blocks']:
            kind = block[0]
            if kind == 'p':
                y = self.body_paragraph(block[1], x, y, w) - 14
            elif kind == 'h2':
                y -= 12
                y = self.paragraph('**' + block[1] + '**', x, y, w, 24, FG, 34) - 10
            elif kind == 'img':
                y = self.photo(block[1], y - 6)
            elif kind == 'quote':
                top = y
                y = self.paragraph(block[1], x + 22, y, w - 22, 19, FG, 32)
                self.fill(x, y, 4, top - y, self.LINK)               # 인용 왼쪽 굵은 막대
                y -= 18
        return y

    def topics(self, doc, y):
        # 기사 끝 주제 칩: 회색 네모 (크롤러가 올라가면 조금 진해짐), 줄이 넘치면 다음 줄로
        names = doc.get('topics') or [doc['section']]
        x, cx = self.left, self.left
        y -= 8
        for name in names:
            w = text_width(name, 14) + 28
            if cx + w > x + self.CONTENT_W:
                cx, y = x, y - 54
            start = len(self.items)
            self.fill(cx, y - 44, w, 44, CHIP)
            self.text_mid(cx + 14, y - 22, name, 14, 'ui', FG)
            self.hover('card', cx, y - 44, w, 44, start, r=0, pad=0)
            cx += w + 10
        return y - 70

    def comments(self, y):
        # 댓글란: 주제 칩 아래, 관련 기사 위 (실제 기사처럼). 버튼(댓글 둥지)은 적이 그린다 — 여기선 자리만
        x = self.left
        y -= 6
        self.line(x, y, x + self.CONTENT_W, y, 1, LINE)
        self.nest_spot = (x + 70, y - 26)
        return y - 58

    def related(self, doc, y):
        # '더 보기': 굵은 선 + 굵은 머리말 → 기사마다 [시각 | 제목(링크) · 요약 | 사진]
        # 크롤러가 올라가면 제목에 밑줄이 쳐지고 사진이 조금 밝아짐 (hover 'link')
        if not doc['related']:
            return y
        x, right = 160, config.SCREEN_W - 160
        y -= 10
        self.fill(x, y - 2, right - x, 2, STRONG)
        self.text_mid(x, y - 26, 'W·E·B 뉴스 더 보기', 16, 'bold', FG)
        y -= 64
        tx = x + 130
        ix = right - MORE_IMG_W
        tw = ix - 24 - tx
        for i, card in enumerate(doc['related']):
            top = y
            self.text_mid(x + 30, y - 8, card.get('time', '%d시간 전' % (i * 3 + 2)), 12, 'ui', SUB)
            self.image(ix, y - MORE_IMG_H, MORE_IMG_W, MORE_IMG_H, card['image'])
            start = len(self.items)
            cy = self.paragraph('[[' + card['title'] + ']]', tx, y, tw, 20, FG, 30)
            lines = self.underlines(start, self.LINK)
            if card.get('summary'):
                cy = self.paragraph(card['summary'], tx, cy - 6, tw, 14, FG, 22)
            bottom = min(cy, y - MORE_IMG_H)
            self.hover('link', x, bottom, right - x, top - bottom, len(self.items), lines,
                       shine=(ix, y - MORE_IMG_H, MORE_IMG_W, MORE_IMG_H))
            y = bottom - 24
            if i < len(doc['related']) - 1:
                self.line(tx, y, right, y, 1, LINE)
                y -= 24
        return y - 10

    def exit_box(self, y):
        # 출구 상자는 기사 단(680)보다 넓게 — 칸 5개에 기사 제목이 들어가도록
        left, right = self.left, self.right
        self.left, self.right = 160, config.SCREEN_W - 160
        y = super().exit_box(y)
        self.left, self.right = left, right
        return y

    def footer(self, y):
        # 바닥글: 윗선 · 로고 · 메뉴 링크 · '다른 언어로 보기 ▾' 회색 단추 · 얇은 선 · 약관 링크 · 저작권
        top = y - 10
        h = 250
        self.fill(0, 0, config.SCREEN_W, top, FOOT)                 # 페이지 맨 아래까지
        self.line(0, top, config.SCREEN_W, top, 1, STRONG)
        x = 160
        self.logo(x, top - 40, 28)
        cx = x
        for name in NAV[:10] + ['날씨', '쇼핑']:
            cx += self.text_button(cx, top - 86, name, 15, 'bold', FG, pad=5) + 20
        lw = text_width('다른 언어로 보기', 15, 'bold') + 54
        start = len(self.items)
        self.fill(x, top - 150, lw, 46, CHIP)
        self.text_mid(x + 14, top - 127, '다른 언어로 보기', 15, 'bold', FG)
        for k in range(6):                                    # ▾
            self.line(lw + x - 30 + k, top - 124 - k * 0.8, lw + x - 30 + 11 - k, top - 124 - k * 0.8, 1, FG)
        self.hover('card', x, top - 150, lw, 46, start, r=0, pad=0)
        self.line(x, top - 168, config.SCREEN_W - 160, top - 168, 1, LINE)
        cx = x
        for name in FOOTER_LINKS:
            cx += self.text_button(cx, top - 192, name, 13, 'ui', FG, pad=4) + 20
        self.text_mid(x, top - 222, '© 2026 W·E·B 뉴스. 이 사이트는 CRAWL.EXE 속 가상의 뉴스 사이트이며 실제 언론사가 아닙니다.',
                      12, 'ui', SUB)
        return top - h


theme.register(sys.modules[__name__], PALETTE)          # 이 파일의 색 이름들 (BG, FG, …)
theme.register(NewsLayout, {
    'dark': {'TEXT': (225, 225, 225), 'LINK': (110, 190, 255), 'VISITED': (170, 150, 220), 'REDLINK': (235, 120, 105),
             'ALPHA': 0.6, 'BG': PALETTE['dark']['BG'], 'HOVER': (52, 52, 52)},
    'light': {'TEXT': (30, 30, 30), 'LINK': (20, 90, 200), 'VISITED': (110, 70, 170), 'REDLINK': (200, 40, 30),
              'ALPHA': 0.85, 'BG': PALETTE['light']['BG'], 'HOVER': (226, 226, 226)},
})
