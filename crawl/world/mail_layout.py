# 메일 사이트 레이아웃 — 지메일 화면 구성을 레퍼런스로, 어두운 테마로 배치한다 (PRD 10.1, S15-4).
# 이름·로고는 실제 회사가 아닌 가상의 'W·E·B 메일'. 글 배치·링크·문단·출구는 PageLayout 공통.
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
#
# 왼쪽 폴더 목록의 글은 사이트 설정 없이 레이아웃이 그린다. 폴더 이름이 문서 제목과 같으면 그 폴더 화면으로 가는 링크
import re

import config
from ui.draw import text_width
from world.page_layout import PageLayout

BG = (31, 31, 31)            # 지메일 어두운 테마 바탕
PANEL = (40, 40, 40)         # 가운데 메일 판
ROW_READ = (36, 36, 36)      # 읽은 메일 줄
RULE = (60, 60, 60)
SUBTLE = (160, 160, 160)
WHITE = (232, 234, 237)
COMPOSE = (194, 231, 255)    # 편지 쓰기 단추 (연한 하늘색)
SELECT = (65, 69, 75)        # 선택된 폴더 줄
STAR = (247, 203, 77)
FOLDERS = ['받은편지함', '별표편지함', '다시 알림', '보낸편지함', '임시보관함', '프로모션', '스팸함', '휴지통']
LABELS = [('학교', (90, 160, 110)), ('동아리', (200, 120, 70)), ('알바', (110, 140, 220)), ('영수증', (170, 120, 200))]
TABS = ['기본', '프로모션', '소셜']
MAIL_DEFAULTS = {
    'kind': 'mail', 'folder': '받은편지함', 'tab': None, 'count': '1–50 / 1,284', 'rows': [],
    'labels': ['받은편지함'], 'sender': '보낸 사람', 'address': 'someone@web.mail', 'to': '나에게', 'date': '오후 3:12',
    'body': [], 'attachments': [], 'thread': [],
}
SIDE_W = 240                 # 왼쪽 폴더 목록 폭
ROW_H = 40                   # 메일 목록 한 줄 높이
SHOWN = re.compile(r'\[\[[!~]?(?:[^\]|]+\|)?([^\]]+)\]\]')   # [[대상|보일 글]] → 보일 글 (폭 계산용)


def shown(markup):
    return SHOWN.sub(r'\1', markup).replace('**', '')


class MailLayout(PageLayout):
    BODY_SIZE = 15
    LINE_H = 25
    TEXT = (225, 227, 230)
    LINK = (138, 180, 248)            # 지메일 어두운 테마 링크색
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
        px = SIDE_W + 16                                   # 가운데 판 (둥근 모서리 대신 사각형)
        if doc['kind'] == 'list':
            bottom = self.list_page(doc, px, y - 8)
        else:
            bottom = self.mail_page(doc, px, y - 8)
        bottom = min(bottom, side)
        self.items.insert(1, ('fill', bottom, y - 8, px, bottom, config.SCREEN_W - px - 16, y - 8 - bottom, PANEL))   # 판은 글 밑에
        y = self.exit_box(bottom - 10)
        return y - 40

    # ── 머리글 ──
    def logo(self, x, mid):
        # 봉투 (사각형 + V자 덮개) + 'W·E·B 메일' (가상의 메일 서비스)
        self.rect(x, mid - 12, 34, 24, WHITE)
        self.line(x, mid + 12, x + 17, mid - 2, 2, (234, 67, 53))
        self.line(x + 17, mid - 2, x + 34, mid + 12, 2, (234, 67, 53))
        w = self.text_mid(x + 44, mid, 'W·E·B', 19, 'bold', WHITE)
        self.text_mid(x + 50 + w, mid, '메일', 17, 'ui', SUBTLE)
        return x + 50 + w + 60

    def header(self, top):
        # ≡ · 로고 · 넓은 검색창 · 오른쪽 도움말·설정·앱·프로필
        mid = top - self.HEADER_H / 2
        for k in range(3):
            self.line(24, mid - 6 + k * 6, 42, mid - 6 + k * 6, 2, WHITE)
        self.logo(68, mid)
        sx, sw = SIDE_W + 16, 720
        self.fill(sx, mid - 23, sw, 46, (52, 53, 56))
        self.rect(sx + 18, mid - 4, 12, 12, SUBTLE)             # 돋보기
        self.line(sx + 30, mid - 4, sx + 36, mid - 10, 2, SUBTLE)
        self.text_mid(sx + 52, mid, '메일 검색', 16, 'ui', SUBTLE)
        rx = config.SCREEN_W - 200
        for k in range(3):                                      # 도움말 · 설정 · 앱 (작은 동그라미 자리)
            self.rect(rx + k * 44, mid - 10, 20, 20, SUBTLE)
        self.fill(rx + 140, mid - 16, 32, 32, (60, 130, 110))
        self.text_mid(rx + 150, mid, '나', 14, 'bold', WHITE)
        return top - self.HEADER_H

    # ── 왼쪽: 편지 쓰기 · 폴더 · 라벨 ──
    def sidebar(self, doc, y):
        x = 12
        y -= 8
        self.fill(x, y - 56, 140, 56, COMPOSE)
        self.text_mid(x + 22, y - 28, '+  편지 쓰기', 15, 'bold', (20, 30, 40))
        y -= 76
        for name in FOLDERS:
            on = name == doc['folder']
            if on:
                self.fill(0, y - 32, SIDE_W - 8, 32, SELECT)
            label = '[[%s]]' % name if name in self.titles and not on else ('**%s**' % name if on else name)
            self.paragraph(label, x + 30, y - 4, 150, 14, WHITE, 24)
            if name == '받은편지함':
                self.text_mid(SIDE_W - 56, y - 16, '1,284', 12, 'bold' if on else 'ui', WHITE)
            y -= 34
        y -= 16
        self.text_mid(x + 14, y - 10, '라벨', 15, 'bold', WHITE)
        y -= 30
        for name, color in LABELS:
            self.fill(x + 30, y - 22, 12, 12, color)
            self.text_mid(x + 52, y - 16, name, 14, 'ui', WHITE)
            y -= 32
        return y

    # ── 메일 목록 ──
    def list_page(self, doc, x, y):
        right = config.SCREEN_W - 32
        # 도구 줄: 선택 · 새로고침 · 더보기 …… 1–50 / 1,284 ‹ ›
        mid = y - 24
        self.rect(x + 20, mid - 8, 16, 16, SUBTLE)
        self.text_mid(x + 56, mid, '새로고침', 12, 'ui', SUBTLE)
        cw = text_width(doc['count'], 12)
        self.text_mid(right - cw - 70, mid, doc['count'], 12, 'ui', SUBTLE)
        self.text_mid(right - 50, mid, '‹   ›', 14, 'ui', SUBTLE)
        y -= 48
        if doc['tab']:                                          # 탭 줄: 기본 · 프로모션 · 소셜 (선택된 탭 밑줄)
            tw = (right - x) / 4
            for i, tab in enumerate(TABS):
                tx = x + i * tw
                on = tab == doc['tab']
                target = '받은편지함' if tab == '기본' else tab          # '기본' 탭 = 받은편지함 화면
                label = '[[%s|%s]]' % (target, tab) if target in self.titles and not on else tab
                self.paragraph(('**%s**' % label) if on else label, tx + 24, y - 12, tw - 30, 14, WHITE if on else SUBTLE, 24)
                if on:
                    self.fill(tx, y - 52, tw, 3, self.LINK)
            self.line(x, y - 53, right, y - 53, 1, RULE)
            y -= 56
        for r in doc['rows']:
            y = self.mail_row(r, x, y, right)
        return y - 20

    def mail_row(self, r, x, y, right):
        # 한 줄: □ ☆ 보낸 사람 | 제목 - 미리보기 …… (첨부) 날짜. 안 읽은 메일은 밝은 바탕·굵게
        unread = r.get('unread', False)
        if not unread:
            self.fill(x, y - ROW_H, right - x, ROW_H, ROW_READ)
        self.line(x, y - ROW_H, right, y - ROW_H, 1, RULE)
        mid = y - ROW_H / 2
        self.rect(x + 20, mid - 7, 14, 14, SUBTLE)
        self.text_mid(x + 48, mid, '★' if r.get('star') else '☆', 15, 'ui', STAR if r.get('star') else SUBTLE)
        kind = 'bold' if unread else 'ui'
        self.text_mid(x + 80, mid, r['sender'], 14, kind, WHITE)
        sx = x + 260
        date_w = text_width(r['date'], 12, kind)
        limit = right - 30 - date_w - (90 if r.get('attach') else 0)
        subject = r['subject'] if not unread or '[[' in r['subject'] else '**%s**' % r['subject']
        self.paragraph(subject, sx, y - (ROW_H - 22) / 2 + 1, limit - sx, 14, WHITE, 22)
        used = text_width(shown(r['subject']), 14, kind)
        snippet = ' - ' + r.get('snippet', '')
        while snippet and sx + used + text_width(snippet + '…', 14) > limit:
            snippet = snippet[:-1]                          # 미리보기는 줄 끝에서 잘림
        if len(snippet) > 3:
            self.text_mid(sx + used, mid, snippet + '…', 14, 'ui', SUBTLE)
        if r.get('attach'):
            ax = limit + 10
            self.rect(ax, mid - 11, 80, 22, RULE)
            self.text_mid(ax + 8, mid, r['attach'][:7], 11, 'ui', SUBTLE)
        self.text_mid(right - 16 - date_w, mid, r['date'], 12, kind, WHITE if unread else SUBTLE)
        return y - ROW_H

    # ── 메일 읽기 ──
    def mail_page(self, doc, x, y):
        right = config.SCREEN_W - 32
        mid = y - 24
        cx = x + 20
        for icon in ['←', '보관', '스팸', '삭제', '읽지 않음', '다시 알림', '...']:   # 도구 줄
            cx += self.text_mid(cx, mid, icon, 13, 'ui', SUBTLE) + 26
        y -= 60
        lx = x + 70
        # 제목 + 꼬리표
        w = text_width(doc['title'], 22, 'bold')
        y = self.paragraph('**' + doc['title'] + '**', lx, y, right - lx - 40, 22, WHITE, 32)
        tx = lx + min(w, right - lx - 200) + 14
        for lab in doc['labels']:
            lw = text_width(lab, 11) + 14
            if tx + lw < right:
                self.fill(tx, y + 8, lw, 20, (70, 70, 70))
                self.text_mid(tx + 7, y + 18, lab, 11, 'ui', WHITE)
                tx += lw + 6
        y -= 16
        for t in doc['thread']:                                 # 접힌 이전 메일들 (한 줄씩)
            self.fill(x + 16, y - 26, 30, 30, (90, 110, 150))
            self.text_mid(lx, y - 10, t['sender'], 13, 'bold', WHITE)
            self.text_mid(lx + 150, y - 10, t['snippet'][:48], 13, 'ui', SUBTLE)
            self.text_mid(right - 16 - text_width(t['date'], 12), y - 10, t['date'], 12, 'ui', SUBTLE)
            self.line(lx, y - 30, right, y - 30, 1, RULE)
            y -= 42
        # 보낸 사람 줄
        self.fill(x + 16, y - 40, 40, 40, (60, 130, 110))
        self.text_mid(x + 28, y - 20, doc['sender'][:1], 16, 'bold', WHITE)
        nw = self.text_mid(lx, y - 10, doc['sender'], 15, 'bold', WHITE)
        self.text_mid(lx + nw + 8, y - 10, '<%s>' % doc['address'], 12, 'ui', SUBTLE)
        self.text_mid(lx, y - 30, '받는 사람: ' + doc['to'], 12, 'ui', SUBTLE)
        dw = text_width(doc['date'], 12)
        self.text_mid(right - 120 - dw, y - 10, doc['date'], 12, 'ui', SUBTLE)
        self.text_mid(right - 110, y - 10, '☆   답장   ...', 14, 'ui', SUBTLE)
        y -= 64
        for p in doc['body']:
            y = self.body_paragraph(p, lx, y, right - lx - 60) - 12
        if doc['attachments']:                                  # 첨부 카드: 그림 + 파일 이름 띠
            y -= 10
            self.line(lx, y, right - 60, y, 1, RULE)
            self.text_mid(lx, y - 18, '첨부파일 %d개' % len(doc['attachments']), 13, 'bold', WHITE)
            y -= 36
            for i, a in enumerate(doc['attachments']):
                ax = lx + i * 196
                self.fill(ax, y - 130, 180, 130, (50, 50, 50))
                self.image(ax, y - 96, 180, 96, a['image'])
                self.fill(ax, y - 130, 180, 34, (30, 30, 30))
                self.text_mid(ax + 10, y - 113, a['name'][:16], 12, 'ui', WHITE)
            y -= 150
        # 답장 · 전체답장 · 전달
        y -= 10
        bx = lx
        for label in ['← 답장', '← 전체답장', '→ 전달']:
            bw = text_width(label, 14) + 40
            self.rect(bx, y - 40, bw, 40, (120, 120, 120))
            self.text_mid(bx + 20, y - 20, label, 14, 'ui', WHITE)
            bx += bw + 12
        return y - 70
