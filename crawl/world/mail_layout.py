# 메일 사이트 레이아웃 — 웹 메일 화면 구성을 레퍼런스로 배치한다 (PRD 10.1, S15-4, S20 다시 짬).
# 이름·로고는 실제 회사가 아닌 가상의 'W·E·B 메일'. 글 배치·링크·문단·출구는 PageLayout 공통.
# 다크·화이트 두 모드 (색 이름은 맨 아래 theme.register). 호버(S20): 메일 줄은 바탕이 바뀌고 오른쪽에 보관·삭제·읽음·다시 알림 아이콘,
# 폴더·단추는 둥근 회색. 메일 본문은 보낸 곳마다 생김새가 다르다 (template — 아래).
# 문서는 두 종류 (data/pages/mail/*.json의 kind):
#
# 메일 목록 (kind: list) — 받은편지함·프로모션·스팸함 같은 폴더 화면
#   title(문서 이름), folder(왼쪽에서 선택된 폴더 이름), tab(기본/프로모션/소셜 중 선택, 없으면 탭 줄 없음), count('1–50 / 1,234')
#   rows: [{sender, subject, snippet, date, unread?, star?, attach?}]
#         subject는 표기 글 — 보통 [[메일 제목|보일 제목]] (그 메일 읽기 화면으로). snippet은 회색 미리보기
#
# 메일 읽기 (kind: mail)
#   title(메일 제목), folder, labels([글, ...] 제목 옆 꼬리표), sender, address, to, date
#   body: [표기 글, ...]        본문 문단 (링크·키워드 자리 가능)
#   attachments: [{name, image}]  첨부 (그림 카드)
#   thread: [{sender, date, snippet}]   위쪽에 접혀 있는 이전 메일들 (꾸밈)
#   template: 본문 생김새 (S20) — 없으면 plain
#     plain       개인 메일: 글만
#     notice      알림 메일: 가운데 흰 카드 · 위에 브랜드 동그라미 · 인사 · 본문 · 바닥글(회사 주소 · 소셜 동그라미)
#     statement   명세서: 브랜드 색 띠 · 청구 금액 상자 · 내역 표(rows [[항목, 값]]) · 본문
#     order       배송 안내: 진행 단계(steps, step) · 상품 줄(item {name, image, info}) · 본문
#     promo       광고 메일: 어두운 큰 배너(브랜드 동그라미 · headline · images 사진 줄 · cta 단추) · 본문 · 수신 거부 바닥글
#     newsletter  뉴스레터: 제호(brand) · 발행일 · 굵은 선 · 본문 · 구독 바닥글
#     scam        수상한 메일: 노랑 바탕 · 빨간 굵은 테두리 · 커다란 headline · 깜빡이는 듯한 별 · 빨간 단추
#   template 칸: brand(브랜드 이름), brand_color([r, g, b]), headline, greeting, footer, cta, images, amount, rows, steps, step, item
#
# 왼쪽 폴더 목록의 글은 사이트 설정 없이 레이아웃이 그린다. 폴더 이름이 문서 제목과 같으면 그 폴더 화면으로 가는 링크
import re
import sys

import config
from ui.draw import text_width
from world import theme
from world.page_layout import PageLayout

# 색 (S20 — 다크·화이트 두 모드, world/theme.py가 모드에 맞는 값으로 바꿔 끼움)
PALETTE = {
    'dark': {'BG': (31, 31, 31), 'PANEL': (42, 42, 42), 'ROW_READ': (36, 36, 36), 'LINE': (64, 64, 64),
             'SUB': (160, 160, 164), 'FG': (232, 234, 237), 'COMPOSE': (0, 74, 119), 'COMPOSE_FG': (194, 231, 255),
             'SELECT': (65, 69, 75), 'SEARCH': (52, 53, 56), 'CHIP': (70, 70, 72), 'CARD': (50, 50, 53),
             'ROW_HOVER': (58, 58, 62)},
    'light': {'BG': (246, 248, 252), 'PANEL': (255, 255, 255), 'ROW_READ': (242, 246, 252), 'LINE': (226, 228, 232),
              'SUB': (95, 99, 104), 'FG': (31, 31, 31), 'COMPOSE': (194, 231, 255), 'COMPOSE_FG': (0, 29, 53),
              'SELECT': (211, 227, 253), 'SEARCH': (234, 241, 251), 'CHIP': (221, 221, 221), 'CARD': (255, 255, 255),
              'ROW_HOVER': (232, 236, 242)},
}
#   BG 바탕 · PANEL 가운데 판 · ROW_READ 읽은 메일 줄 · LINE 구분선 · SUB 흐린 글 · FG 글·아이콘 · COMPOSE 편지 쓰기 단추
#   SELECT 선택된 폴더 · SEARCH 검색창 · CHIP 꼬리표 · CARD 알림 메일 카드 · ROW_HOVER 크롤러가 올라간 메일 줄
STAR = (244, 180, 0)
PROMO_BG, PROMO_FG = (33, 36, 40), (240, 240, 240)       # 광고 메일 배너 (두 모드 모두 어둡게)
SCAM_BG, SCAM_RED = (255, 236, 80), (226, 20, 20)        # 수상한 메일
FOLDERS = [('받은편지함', 'inbox'), ('별표편지함', 'star'), ('다시 알림', 'snooze'), ('보낸편지함', 'sent'),
           ('임시보관함', 'draft'), ('프로모션', 'promotions'), ('스팸함', 'report'), ('휴지통', 'trash')]
LABELS = [('학교', (90, 160, 110)), ('동아리', (200, 120, 70)), ('알바', (110, 140, 220)), ('영수증', (170, 120, 200))]
TABS = [('기본', 'inbox'), ('프로모션', 'promotions'), ('소셜', 'social')]
MAIL_DEFAULTS = {
    'kind': 'mail', 'folder': '받은편지함', 'tab': None, 'count': '1–50 / 1,284', 'rows': [],
    'labels': ['받은편지함'], 'sender': '보낸 사람', 'address': 'someone@web.mail', 'to': '나에게', 'date': '오후 3:12',
    'body': [], 'attachments': [], 'thread': [], 'template': 'plain',
}
SIDE_W = 240                 # 왼쪽 폴더 목록 폭
ROW_H = 44                   # 메일 목록 한 줄 높이
CARD_W = 680                 # 템플릿 메일 본문 폭
AVATARS = [(60, 130, 110), (25, 103, 210), (200, 90, 60), (150, 70, 160), (190, 140, 40), (70, 140, 170)]
SHOWN = re.compile(r'\[\[[!~]?(?:[^\]|]+\|)?([^\]]+)\]\]')   # [[대상|보일 글]] → 보일 글 (폭 계산용)


def shown(markup):
    return SHOWN.sub(r'\1', markup).replace('**', '')


def avatar_color(name):
    return AVATARS[sum(map(ord, name)) % len(AVATARS)]


class MailLayout(PageLayout):
    BODY_SIZE = 15
    LINE_H = 25
    TEXT = (225, 227, 230)            # (글색·링크색·밝기는 맨 아래 theme.register로 모드마다 바뀜)
    LINK = (138, 180, 248)
    VISITED = (190, 160, 230)
    REDLINK = (242, 139, 130)
    ALPHA = 0.6
    CONTENT_X = SIDE_W + 40           # 가운데 판 안쪽
    CONTENT_W = config.SCREEN_W - SIDE_W - 80
    HEADER_H = 64
    BAIT_PREFIX = False               # 낚시 표기 [[~가짜 주소|글]] = 피싱 링크: 진짜 링크와 똑같이 보이고 주소만 다름

    def build(self, doc):
        doc = dict(MAIL_DEFAULTS, **doc)
        top = self.height
        self.fill(0, 0, config.SCREEN_W, top, BG)
        y = self.header(top)
        side = self.sidebar(doc, y)
        px = SIDE_W + 16
        start = len(self.items)
        if doc['kind'] == 'list':
            bottom = self.list_page(doc, px, y - 8)
        else:
            bottom = self.mail_page(doc, px, y - 8)
        bottom = min(bottom, side)
        self.items.insert(start, ('round', bottom, y - 8, px, bottom, config.SCREEN_W - px - 16, y - 8 - bottom, 16, PANEL))   # 판은 글 밑에
        y = self.exit_box(bottom - 10)
        return y - 40

    # ── 공통 ──
    def mail_icon(self, name, x, y, size, color, fallback=None):
        # 메일 아이콘 (assets/images/icons/<name>.png, docs/IMAGE_PROMPTS_MAIL_ICONS.md) — 그림이 없으면 fallback 글자를 작게
        s = len(self.items)
        if fallback:
            self.text_mid(x + (size - text_width(fallback, 11)) / 2, y + size / 2, fallback, 11, 'ui', color)
        self.icon(name, x, y, size, color, s)

    def circle(self, x, y, d, color):
        self.round(x, y, d, d, d / 2, color)

    def round_hover(self, x, y, w, h, start, r=None, color=None):
        self.hover('card', x, y, w, h, start, r=h / 2 if r is None else r, pad=0, color=color)

    # ── 머리글 ──
    def logo(self, x, mid):
        # 봉투 (둥근 네모 + V자 덮개) + 'W·E·B 메일' (가상의 메일 서비스) — 로고 그림(icons/mail_logo.png)이 있으면 그것
        s = len(self.items)
        self.rect(x, mid - 12, 34, 24, FG)
        self.line(x, mid + 12, x + 17, mid - 2, 2, (234, 67, 53))
        self.line(x + 17, mid - 2, x + 34, mid + 12, 2, (234, 67, 53))
        self.icon('mail_logo', x, mid - 17, 34, (234, 67, 53), s)
        w = self.text_mid(x + 44, mid, 'W·E·B', 19, 'bold', FG)
        self.text_mid(x + 50 + w, mid, '메일', 17, 'ui', SUB)
        return x + 50 + w + 60

    def header(self, top):
        # ≡ · 로고 · 알약 검색창(돋보기 · 거르기) · 오른쪽 도움말 · 설정 · 앱 · 프로필
        mid = top - self.HEADER_H / 2
        self.icon('menu', 22, mid - 12, 24, FG, len(self.items))
        self.logo(66, mid)
        sx, sw = SIDE_W + 16, 720
        self.round(sx, mid - 24, sw, 48, 24, SEARCH)
        self.icon('search', sx + 16, mid - 12, 24, SUB, len(self.items))
        self.text_mid(sx + 56, mid, '메일 검색', 16, 'ui', SUB)
        rx = config.SCREEN_W - 210
        for k, (name, alt) in enumerate([('help', '?'), ('settings', '설정'), ('apps', '앱')]):
            s = len(self.items)
            self.mail_icon(name, rx + k * 46, mid - 12, 24, SUB, alt)
            self.round_hover(rx + k * 46 - 8, mid - 20, 40, 40, s)
        self.circle(rx + 150, mid - 17, 34, (60, 130, 110))
        self.text_mid(rx + 160, mid, '나', 14, 'bold', (255, 255, 255))
        return top - self.HEADER_H

    # ── 왼쪽: 편지 쓰기 · 폴더 · 라벨 ──
    def sidebar(self, doc, y):
        x = 12
        y -= 10
        s0 = len(self.items)
        self.round(x, y - 58, 150, 58, 18, COMPOSE)
        s = len(self.items)
        self.line(x + 24, y - 38, x + 36, y - 22, 3, COMPOSE_FG)                 # 연필
        self.line(x + 22, y - 40, x + 25, y - 37, 3, COMPOSE_FG)
        self.icon('edit', x + 18, y - 41, 24, COMPOSE_FG, s)
        self.text_mid(x + 50, y - 29, '편지쓰기', 15, 'bold', COMPOSE_FG)
        self.round_hover(x, y - 58, 150, 58, s0, r=18)
        y -= 80
        for name, icon in FOLDERS:
            on = name == doc['folder']
            s = len(self.items)
            if on:
                self.round(0, y - 34, SIDE_W - 8, 34, 17, SELECT)
                self.fill(0, y - 34, 17, 34, SELECT)                            # 왼쪽은 화면 끝에 붙고 오른쪽만 둥글게
            self.icon(icon, x + 18, y - 28, 22, FG, len(self.items))
            label = '[[%s]]' % name if name in self.titles and not on else ('**%s**' % name if on else name)
            self.paragraph(label, x + 54, y - 5, 140, 14, FG, 24)
            if name == '받은편지함':
                self.text_mid(SIDE_W - 56, y - 17, '1,284', 12, 'bold' if on else 'ui', FG)
            if not on:
                self.round_hover(0, y - 34, SIDE_W - 8, 34, s)
            y -= 36
        y -= 18
        self.text_mid(x + 18, y - 10, '라벨', 16, 'ui', FG)
        self.text_mid(SIDE_W - 40, y - 10, '+', 18, 'ui', FG)
        y -= 32
        for name, color in LABELS:
            self.round(x + 20, y - 24, 16, 16, 4, color)
            self.text_mid(x + 54, y - 16, name, 14, 'ui', FG)
            y -= 34
        return y

    # ── 메일 목록 ──
    def list_page(self, doc, x, y):
        right = config.SCREEN_W - 32
        # 도구 줄: □▾ · 새로고침 · ⋮ …… 1–50 / 1,284 ‹ ›
        mid = y - 28
        self.round(x + 22, mid - 8, 16, 16, 3, SUB)
        self.round(x + 24, mid - 6, 12, 12, 2, PANEL)
        self.icon('refresh', x + 56, mid - 11, 22, SUB, len(self.items))
        self.icon('more_vert', x + 96, mid - 10, 20, SUB, len(self.items))
        cw = text_width(doc['count'], 12)
        self.text_mid(right - cw - 80, mid, doc['count'], 12, 'ui', SUB)
        self.text_mid(right - 56, mid, '‹      ›', 14, 'ui', SUB)
        y -= 56
        if doc['tab']:                                          # 탭 줄: 기본 · 프로모션 · 소셜 (선택된 탭은 파란 글 · 아이콘 · 굵은 밑줄)
            tw = (right - x) / 4
            for i, (tab, icon) in enumerate(TABS):
                tx = x + i * tw
                on = tab == doc['tab']
                target = '받은편지함' if tab == '기본' else tab          # '기본' 탭 = 받은편지함 화면
                label = '[[%s|%s]]' % (target, tab) if target in self.titles and not on else tab
                color = self.LINK if on else FG
                s = len(self.items)
                self.icon(icon, tx + 24, y - 34, 22, color, len(self.items))
                self.paragraph(('**%s**' % label) if on else label, tx + 60, y - 12, tw - 66, 15, color, 24)
                if on:
                    self.round(tx + 8, y - 56, tw - 16, 4, 2, self.LINK)
                else:
                    self.hover('card', tx, y - 54, tw, 54, s, r=0, pad=0)
            self.line(x, y - 56, right, y - 56, 1, LINE)
            y -= 58
        for r in doc['rows']:
            y = self.mail_row(r, x, y, right)
        return y - 20

    def mail_row(self, r, x, y, right):
        # 한 줄: □ ☆ 보낸 사람 | 제목 - 미리보기 …… (첨부) 날짜. 안 읽은 메일은 밝은 바탕·굵게
        # 크롤러가 올라가면 바탕이 바뀌고 날짜 자리에 보관 · 삭제 · 읽음 표시 · 다시 알림 아이콘 (hover 'card' + overlay)
        unread = r.get('unread', False)
        if not unread:
            self.fill(x, y - ROW_H, right - x, ROW_H, ROW_READ)
        self.line(x, y - ROW_H, right, y - ROW_H, 1, LINE)
        start = len(self.items)
        mid = y - ROW_H / 2
        self.round(x + 22, mid - 8, 16, 16, 3, SUB)
        self.round(x + 24, mid - 6, 12, 12, 2, ROW_READ if not unread else PANEL)
        self.text_mid(x + 50, mid, '★' if r.get('star') else '☆', 16, 'ui', STAR if r.get('star') else SUB)
        kind = 'bold' if unread else 'ui'
        self.text_mid(x + 84, mid, r['sender'], 14, kind, FG)
        sx = x + 270
        date_w = text_width(r['date'], 12, kind)
        limit = right - 30 - date_w - (100 if r.get('attach') else 0)
        subject = r['subject'] if not unread or '[[' in r['subject'] else '**%s**' % r['subject']
        self.paragraph(subject, sx, y - (ROW_H - 22) / 2 + 1, limit - sx, 14, FG, 22)
        used = text_width(shown(r['subject']), 14, kind)
        snippet = ' - ' + r.get('snippet', '')
        while snippet and sx + used + text_width(snippet + '…', 14) > limit:
            snippet = snippet[:-1]                          # 미리보기는 줄 끝에서 잘림
        if len(snippet) > 3:
            self.text_mid(sx + used, mid, snippet + '…', 14, 'ui', SUB)
        if r.get('attach'):
            ax = limit + 10
            self.round(ax, mid - 13, 90, 26, 13, LINE)
            self.round(ax + 1, mid - 12, 88, 24, 12, PANEL)
            self.text_mid(ax + 12, mid, r['attach'][:7], 11, 'ui', SUB)
        self.text_mid(right - 16 - date_w, mid, r['date'], 12, kind, FG if unread else SUB)
        mark = len(self.items)                                 # 호버 때만: 날짜를 덮고 아이콘 넷
        self.fill(right - 190, mid - 16, 186, 32, ROW_HOVER)
        for k, (name, alt) in enumerate([('archive', '보관'), ('trash', '삭제'), ('mark_unread', '읽음'), ('snooze', '알림')]):
            self.mail_icon(name, right - 180 + k * 44, mid - 11, 22, SUB, alt)
        overlay = self.items[mark:]
        del self.items[mark:]
        self.hover('card', x, y - ROW_H, right - x, ROW_H, start, overlay, r=0, pad=0, color=ROW_HOVER)
        return y - ROW_H

    # ── 메일 읽기 ──
    def mail_page(self, doc, x, y):
        right = config.SCREEN_W - 32
        mid = y - 30
        cx = x + 16
        self.circle(cx, mid - 20, 40, ROW_READ)                  # ← 뒤로 (둥근 회색 단추)
        self.mail_icon('back', cx + 8, mid - 12, 24, FG, '뒤로')
        cx += 64
        for name, alt in [('archive', '보관'), ('report', '스팸'), ('trash', '삭제'), (None, None), ('mark_unread', '읽음'),
                          ('move_to', '이동'), ('more_vert', None)]:
            if name is None:
                self.line(cx - 6, mid - 12, cx - 6, mid + 12, 1, LINE)
                cx += 14
                continue
            s = len(self.items)
            self.mail_icon(name, cx, mid - 11, 22, SUB, alt)
            self.round_hover(cx - 9, mid - 20, 40, 40, s)
            cx += 48
        self.text_mid(right - 200, mid, '1 / 1,284', 12, 'ui', SUB)
        self.text_mid(right - 90, mid, '‹      ›', 14, 'ui', SUB)
        y -= 66
        lx = x + 76
        # 제목 + 꼬리표 + 오른쪽 인쇄 · 새 창
        w = text_width(doc['title'], 23)
        y = self.paragraph(doc['title'], lx, y, right - lx - 120, 23, FG, 34)
        tx = lx + min(w, right - lx - 240) + 14
        for lab in doc['labels']:
            lw = text_width(lab, 11) + 26
            if tx + lw < right - 90:
                self.round(tx, y + 10, lw, 22, 4, CHIP)
                self.text_mid(tx + 7, y + 21, lab + '  ×', 11, 'ui', FG)
                tx += lw + 6
        self.mail_icon('print', right - 84, y + 8, 22, SUB, '인쇄')
        self.mail_icon('open_new', right - 44, y + 8, 22, SUB, '창')
        y -= 18
        for t in doc['thread']:                                 # 접힌 이전 메일들 (한 줄씩)
            self.circle(x + 20, y - 34, 36, avatar_color(t['sender']))
            self.text_mid(lx, y - 12, t['sender'], 13, 'bold', FG)
            self.text_mid(lx + 150, y - 12, t['snippet'][:48], 13, 'ui', SUB)
            self.text_mid(right - 16 - text_width(t['date'], 12), y - 12, t['date'], 12, 'ui', SUB)
            self.line(lx, y - 32, right, y - 32, 1, LINE)
            y -= 46
        # 보낸 사람 줄: 둥근 프로필 · 이름 <주소> · 받는 사람 ▾ …… 날짜 · ☆ · ☺ · ↩ · ⋮
        self.circle(x + 18, y - 44, 44, avatar_color(doc['sender']))
        self.text_mid(x + 40 - text_width(doc['sender'][:1], 17, 'bold') / 2, y - 22, doc['sender'][:1], 17, 'bold', (255, 255, 255))
        nw = self.text_mid(lx, y - 12, doc['sender'], 15, 'bold', FG)
        self.text_mid(lx + nw + 8, y - 12, '<%s>' % doc['address'], 12, 'ui', SUB)
        tw = self.text_mid(lx, y - 34, '받는 사람: ' + doc['to'], 12, 'ui', SUB)
        self.line(lx + tw + 6, y - 31, lx + tw + 10, y - 36, 1, SUB)          # ▾ (글꼴에 없어 선으로)
        self.line(lx + tw + 10, y - 36, lx + tw + 14, y - 31, 1, SUB)
        dw = text_width(doc['date'], 12)
        self.text_mid(right - 160 - dw, y - 12, doc['date'], 12, 'ui', SUB)
        self.mail_icon('star', right - 140, y - 23, 22, SUB, '별')
        self.mail_icon('reply', right - 96, y - 23, 22, SUB, '답장')
        self.icon('more_vert', right - 52, y - 23, 22, SUB, len(self.items))
        y -= 72
        y = self.mail_body(doc, lx, y, right - 60)
        if doc['attachments']:                                  # 첨부 카드: 그림 + 파일 이름 띠 (둥근 모서리)
            y -= 10
            self.line(lx, y, right - 60, y, 1, LINE)
            self.mail_icon('attachment', lx, y - 30, 20, FG, None)
            self.text_mid(lx + 26, y - 20, '첨부파일 %d개 · W·E·B 메일에서 검사함' % len(doc['attachments']), 13, 'bold', FG)
            y -= 44
            for i, a in enumerate(doc['attachments']):
                ax = lx + i * 206
                self.round(ax, y - 140, 190, 140, 8, LINE)
                self.fill(ax + 1, y - 104, 188, 103, BG)
                self.image(ax + 1, y - 104, 188, 103, a['image'])
                self.corners(ax + 1, y - 104, 188, 103, 7, LINE)
                self.round(ax + 1, y - 139, 188, 34, 7, CARD)
                self.text_mid(ax + 12, y - 122, a['name'][:16], 12, 'ui', FG)
            y -= 160
        # 답장 · 전체답장 · 전달 (알약 테두리 단추) · ☺
        y -= 10
        bx = lx
        for label, name in [('답장', 'reply'), ('전체답장', 'reply_all'), ('전달', 'forward')]:
            bw = text_width(label, 15) + 70
            s = len(self.items)
            self.round(bx, y - 46, bw, 46, 23, SUB)
            self.round(bx + 1, y - 45, bw - 2, 44, 22, PANEL)
            self.mail_icon(name, bx + 22, y - 34, 22, FG, None)
            self.text_mid(bx + 52, y - 23, label, 15, 'ui', FG)
            self.round_hover(bx, y - 46, bw, 46, s)
            bx += bw + 12
        self.circle(bx, y - 46, 46, SUB)
        self.circle(bx + 1, y - 45, 44, PANEL)
        self.icon('emoji', bx + 12, y - 34, 22, FG, len(self.items))
        return y - 80

    # ── 메일 본문 템플릿 (S20) ──
    def body_text(self, doc, x, y, w, color=None, size=None, line_h=None):
        for p in doc['body']:
            if color is None:
                y = self.body_paragraph(p, x, y, w) - 12
            else:
                y = self.paragraph(p, x, y, w, size or 15, color, line_h or 25) - 10
        return y

    def mail_body(self, doc, lx, y, right):
        t = doc.get('template', 'plain')
        brand = doc.get('brand', doc['sender'])
        bc = tuple(doc.get('brand_color', (25, 103, 210)))
        cw = min(CARD_W, right - lx)
        cx = lx + (right - lx - cw) / 2                         # 카드는 읽기 칸 가운데
        if t == 'plain':
            return self.body_text(doc, lx, y, right - lx)
        start = len(self.items)
        top = y
        if t == 'notice':
            y -= 40
            self.circle(cx + cw / 2 - 26, y - 52, 52, bc)          # 브랜드 동그라미 (첫 글자)
            self.text_mid(cx + cw / 2 - text_width(brand[:1], 24, 'bold') / 2, y - 26, brand[:1], 24, 'bold', (255, 255, 255))
            y -= 84
            if doc.get('greeting'):
                y = self.paragraph(doc['greeting'], cx + 60, y, cw - 120, 16, FG, 26) - 14
            y = self.body_text(doc, cx + 60, y, cw - 120)
            y = self.card_footer(doc, brand, cx, y, cw)
        elif t == 'statement':
            self.fill(cx, y - 70, cw, 70, bc)                      # 브랜드 색 띠
            self.text_mid(cx + 30, y - 35, brand, 22, 'bold', (255, 255, 255))
            self.text_mid(cx + cw - 30 - text_width('이용대금 명세서', 14), y - 35, '이용대금 명세서', 14, 'ui', (255, 255, 255))
            y -= 100
            self.round(cx + 30, y - 90, cw - 60, 90, 10, ROW_READ)
            self.text_mid(cx + 54, y - 30, '이번 달 청구 금액', 14, 'ui', SUB)
            self.text_mid(cx + 54, y - 62, doc.get('amount', '0원'), 30, 'bold', bc)
            y -= 116
            for k, v in doc.get('rows', []):
                self.text_mid(cx + 40, y - 14, k, 14, 'ui', SUB)
                self.text_mid(cx + cw - 40 - text_width(v, 14, 'bold'), y - 14, v, 14, 'bold', FG)
                self.line(cx + 30, y - 32, cx + cw - 30, y - 32, 1, LINE)
                y -= 40
            y -= 16
            y = self.body_text(doc, cx + 40, y, cw - 80)
            y = self.card_footer(doc, brand, cx, y, cw)
        elif t == 'order':
            y -= 34
            self.text_mid(cx + 40, y - 12, brand, 20, 'bold', bc)
            y -= 50
            steps = doc.get('steps', ['주문 완료', '상품 준비', '배송 중', '도착'])
            now = doc.get('step', 2)
            sx0, sx1 = cx + 70, cx + cw - 70
            gap = (sx1 - sx0) / (len(steps) - 1)
            self.round(sx0, y - 22, sx1 - sx0, 4, 2, LINE)
            self.round(sx0, y - 22, gap * now, 4, 2, bc)
            for i, s in enumerate(steps):                           # 진행 단계: 동그라미 + 이름 (지금 단계까지 색)
                px = sx0 + i * gap
                self.circle(px - 10, y - 30, 20, bc if i <= now else LINE)
                if i <= now:                                         # ✓ (글꼴에 없어 선 두 개로)
                    self.line(px - 5, y - 20, px - 1, y - 24, 2, (255, 255, 255))
                    self.line(px - 1, y - 24, px + 5, y - 16, 2, (255, 255, 255))
                self.text_mid(px - text_width(s, 13, 'bold' if i == now else 'ui') / 2, y - 50, s, 13,
                              'bold' if i == now else 'ui', FG if i <= now else SUB)
            y -= 84
            item = doc.get('item')
            if item:
                self.round(cx + 30, y - 110, cw - 60, 110, 10, ROW_READ)
                self.round(cx + 44, y - 96, 82, 82, 8, PANEL)
                self.image(cx + 48, y - 92, 74, 74, item['image'])
                self.text_mid(cx + 146, y - 36, item['name'], 15, 'bold', FG)
                self.text_mid(cx + 146, y - 62, item.get('info', ''), 13, 'ui', SUB)
                y -= 134
            y = self.body_text(doc, cx + 40, y, cw - 80)
            y = self.card_footer(doc, brand, cx, y, cw)
        elif t == 'promo':
            band_top = y
            y -= 56
            self.circle(cx + 60, y - 84, 84, bc)
            self.text_mid(cx + 102 - text_width(brand[:1], 38, 'bold') / 2, y - 42, brand[:1], 38, 'bold', (255, 255, 255))
            y -= 120
            y = self.paragraph('**%s**' % doc.get('headline', brand), cx + 60, y, cw - 120, 30, PROMO_FG, 42) - 20
            imgs = doc.get('images', [])
            if imgs:
                iw = (cw - 120 - 12 * (len(imgs) - 1)) / len(imgs)
                for i, name in enumerate(imgs):
                    ix = cx + 60 + i * (iw + 12)
                    self.image(ix, y - iw, iw, iw, name)
                    self.corners(ix, y - iw, iw, iw, 8, PROMO_BG)
                y -= iw + 28
            if doc.get('cta'):
                bw = text_width(doc['cta'], 16, 'bold') + 60
                self.round(cx + 60, y - 50, bw, 50, 25, bc)
                self.text_mid(cx + 90, y - 25, doc['cta'], 16, 'bold', (255, 255, 255))
                y -= 80
            band_bottom = y - 10
            self.items.insert(start, ('fill', band_bottom, band_top, cx, band_bottom, cw, band_top - band_bottom, PROMO_BG))
            start += 1
            y = band_bottom - 36
            y = self.body_text(doc, cx + 60, y, cw - 120, FG, 17, 30) - 10
            self.text_mid(cx + 60, y - 20, brand.upper(), 26, 'bold', FG)       # 바닥글: 큰 브랜드 이름 + 설정 링크
            fx = cx + cw / 2
            self.text_mid(fx, y - 10, '이메일 설정', 12, 'bold', FG)
            y2 = self.paragraph('중요한 이메일을 받아 볼 수 있도록 이메일 환경 설정을 지정하세요.', fx, y - 26, cw / 2 - 60, 12, FG, 19)
            self.paragraph('[[!수신 거부]] | [[!환경 설정 업데이트]]', fx, y2 - 6, cw / 2 - 60, 12, FG, 19)
            y -= 90
            self.text_mid(cx + 60, y - 10, '© W·E·B 메일 속 가상의 회사. 모든 권리 보유.', 11, 'ui', SUB)
            y -= 40
        elif t == 'newsletter':
            y -= 30
            self.text_mid(cx + 40, y - 20, brand, 34, 'bold', FG)
            self.text_mid(cx + 40, y - 52, doc.get('issue', '제 48호 · 매주 금요일 아침'), 13, 'ui', SUB)
            self.fill(cx + 40, y - 70, cw - 80, 3, FG)
            y -= 96
            y = self.body_text(doc, cx + 40, y, cw - 80)
            self.line(cx + 40, y - 6, cx + cw - 40, y - 6, 1, LINE)
            self.paragraph('이 뉴스레터는 구독하신 분께만 보냅니다. [[!구독 해지]]', cx + 40, y - 18, cw - 80, 12, SUB, 19)
            y -= 70
        elif t == 'scam':
            y -= 30
            for k in range(7):                                       # 별 줄 (요란하게)
                self.text_mid(cx + 50 + k * ((cw - 100) / 6) - 8, y - 14, '★', 22, 'ui', SCAM_RED if k % 2 else (255, 140, 0))
            y -= 46
            y = self.paragraph('**%s**' % doc.get('headline', '축하합니다!!!'), cx + 40, y, cw - 80, 34, SCAM_RED, 46) - 18
            y = self.body_text(doc, cx + 40, y, cw - 80, (40, 30, 0), 16, 27)
            if doc.get('cta'):
                bw = cw - 160
                self.round(cx + 80, y - 60, bw, 60, 12, SCAM_RED)
                self.text_mid(cx + 80 + (bw - text_width(doc['cta'], 20, 'bold')) / 2, y - 30, doc['cta'], 20, 'bold', (255, 255, 120))
                y -= 84
            self.paragraph('수신을 원하지 않으시면 회신하지 마세요. 본 메일은 발신 전용이 아닙니다.', cx + 40, y - 6, cw - 80, 10, (120, 100, 0), 16)
            y -= 40
        if t in ('notice', 'statement', 'order'):                    # 카드 테두리 · 바탕 (글 밑에)
            self.items.insert(start, ('round', y, top, cx, y, cw, top - y, 8, CARD))
            self.items.insert(start, ('round', y - 1, top + 1, cx - 1, y - 1, cw + 2, top - y + 2, 9, LINE))
        elif t == 'scam':
            self.items.insert(start, ('fill', y, top, cx + 6, y + 6, cw - 12, top - y - 12, SCAM_BG))
            self.items.insert(start, ('fill', y, top, cx, y, cw, top - y, SCAM_RED))
        return y - 24

    def card_footer(self, doc, brand, cx, y, cw):
        # 알림 · 명세서 · 배송 메일 바닥글: 회색 띠 안에 브랜드 이름 · 회사 주소 · 안내 · 소셜 동그라미 셋
        y -= 10
        top = y
        start = len(self.items)
        y -= 30
        self.text_mid(cx + (cw - text_width(brand, 20, 'bold')) / 2, y - 10, brand, 20, 'bold', SUB)
        y -= 34
        foot = doc.get('footer', '© 2026 %s · 웹시 링크구 하이퍼로 404' % brand)
        y = self.paragraph(foot, cx + 60, y, cw - 120, 12, SUB, 19) - 4
        y = self.paragraph('계정의 중요한 변경 사항을 알려 드리기 위해 보내는 필수 안내 메일입니다.', cx + 60, y, cw - 120, 12, SUB, 19) - 14
        for k in range(3):
            self.circle(cx + cw / 2 - 66 + k * 46, y - 36, 36, SUB if k != 1 else (40, 110, 200))
        y -= 60
        self.items.insert(start, ('fill', y, top, cx + 1, y, cw - 2, top - y, ROW_READ))   # 띠는 바닥글 글 밑에
        return y

theme.register(sys.modules[__name__], PALETTE)          # 이 파일의 색 이름들 (BG, FG, …)
theme.register(MailLayout, {
    'dark': {'TEXT': (225, 227, 230), 'LINK': (138, 180, 248), 'VISITED': (190, 160, 230), 'REDLINK': (242, 139, 130),
             'ALPHA': 0.6, 'BG': PALETTE['dark']['BG'], 'HOVER': (60, 62, 66)},
    'light': {'TEXT': (31, 31, 31), 'LINK': (11, 87, 208), 'VISITED': (110, 70, 170), 'REDLINK': (200, 40, 30),
              'ALPHA': 0.85, 'BG': PALETTE['light']['BG'], 'HOVER': (228, 232, 238)},
})
