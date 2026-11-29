# 동영상 사이트 레이아웃 — 유튜브 시청 페이지의 화면 구성을 레퍼런스로, 어두운 테마로 배치한다 (PRD 10.1, S15-1).
# 이름·로고는 실제 회사가 아닌 가상의 'W·E·B 튜브'. 글 배치·링크·문단·출구는 PageLayout 공통.
#
# 시청 페이지 (data/pages/video/*.json, kind: watch)
#   title(영상 제목), image(플레이어 화면·썸네일), duration('12:40'), played(재생 위치 0~1)
#   tags: 표기 글                          제목 위 해시태그 줄 (글에 [[링크]] 가능)
#   channel: 표기 글, subs(구독자 글), views(조회수 글), date(올린 날 글), likes(좋아요 글)
#   description: [표기 글, ...]            설명란 문단
#   comments: [{user, time, text, likes}]  댓글 (text는 표기 글)
#   up_next: [{title, channel, views, image, duration}]   오른쪽 추천 동영상 (title은 [[영상 제목]] 표기)
#   shorts: [{title, image, views}]        추천 목록 중간의 쇼츠 선반 (세로 썸네일, title은 [[쇼츠]] 표기)
#
# 쇼츠 화면 (kind: shorts, S15-2) — 세로 카드가 위아래로 쌓인 피드. 화면에 카드 하나가 가운데, 재생 막대가 차면 다음 카드로
#   cards: [{image, channel, title, tags, full, likes, comments}]
#          title·tags는 표기 글 (해시태그에 [[링크]]·{{키워드 자리}} 가능), full은 '전체 동영상' 링크 표기 ([[시청 페이지|▶ 전체 동영상 보기]])
import config
from ui.draw import text_width
from world.page_layout import PageLayout

BG = (15, 15, 15)            # 유튜브 어두운 테마 바탕 (#0f0f0f)
BG2 = (39, 39, 39)           # 설명란·버튼 바탕
RULE = (63, 63, 63)
SUBTLE = (170, 170, 170)     # 조회수·시각·채널 이름
WHITE = (241, 241, 241)
RED = (255, 0, 51)           # 로고·재생 막대
BLACK = (0, 0, 0)
CHIPS = ['전체', '관련 콘텐츠', '이 채널', '최근 업로드', '감상한 동영상']
VIDEO_DEFAULTS = {
    'kind': 'watch', 'duration': '10:00', 'played': 0.3, 'tags': '', 'channel': 'W·E·B 채널',
    'subs': '구독자 1.2만명', 'views': '조회수 3.4만회', 'date': '2일 전', 'likes': '1.1천',
    'description': [], 'comments': [], 'up_next': [], 'shorts': [], 'cards': [],
}
CAPTION_H = 150              # 쇼츠 카드 아래쪽 글 상자 높이 (채널·제목·해시태그·전체 동영상)
PLAYER_W = 820               # 플레이어 폭 (16:9)
PLAYER_H = PLAYER_W * 9 // 16
SIDE_X = 24 + PLAYER_W + 28  # 오른쪽 추천 목록 시작 x
THUMB_W, THUMB_H = 168, 94   # 추천 동영상 썸네일 (16:9)


class VideoLayout(PageLayout):
    BODY_SIZE = 15
    LINE_H = 24
    TEXT = (225, 225, 225)
    LINK = (62, 166, 255)             # 유튜브 설명란 링크색 (#3ea6ff)
    VISITED = (170, 150, 220)
    REDLINK = (235, 120, 105)
    ALPHA = 0.6
    CONTENT_X = 24                    # 왼쪽 단 = 플레이어 폭
    CONTENT_W = PLAYER_W
    HEADER_H = 56

    def build(self, doc):
        doc = dict(VIDEO_DEFAULTS, **doc)
        top = self.height
        self.fill(0, 0, config.SCREEN_W, top, BG)
        y = self.header(top)
        if doc['kind'] == 'shorts':
            return self.shorts_page(doc, top)
        main = self.watch_main(doc, y - 24)
        side = self.sidebar(doc, y - 24)
        y = self.exit_box(min(main, side) - 10)
        return y - 40

    # ── 머리글 ──
    def logo(self, x, mid):
        # 빨간 재생 단추(둥근 사각형 대신 사각형 + 흰 삼각형) + 'W·E·B 튜브'
        self.fill(x, mid - 10, 30, 20, RED)
        for k in range(8):                                    # 흰 삼각형: 짧은 세로선 여러 개로
            h = 7 * (1 - k / 8)
            self.line(x + 12 + k, mid - h, x + 12 + k, mid + h, 1, WHITE)
        w = self.text_mid(x + 36, mid, 'W·E·B', 18, 'bold', WHITE)
        self.text_mid(x + 40 + w, mid, '튜브', 15, 'bold', WHITE)
        return x + 40 + w + 40

    def header(self, top):
        # ≡ · 로고 · 가운데 검색창(돋보기 단추) · 마이크 · 만들기 · 알림 · 프로필
        mid = top - self.HEADER_H / 2
        for k in range(3):
            self.line(24, mid - 6 + k * 6, 42, mid - 6 + k * 6, 2, WHITE)
        self.logo(64, mid)
        sw = 540
        sx = (config.SCREEN_W - sw) / 2 + 10
        self.fill(sx, mid - 18, sw, 36, BLACK)
        self.rect(sx, mid - 18, sw, 36, RULE)
        self.text_mid(sx + 16, mid, '검색', 15, 'ui', SUBTLE)
        self.fill(sx + sw, mid - 18, 64, 36, BG2)
        self.rect(sx + sw + 24, mid - 2, 12, 12, WHITE)       # 돋보기
        self.line(sx + sw + 36, mid - 2, sx + sw + 42, mid - 8, 2, WHITE)
        self.fill(sx + sw + 80, mid - 18, 36, 36, BG2)        # 마이크 단추
        self.fill(sx + sw + 94, mid - 6, 8, 14, WHITE)
        rx = config.SCREEN_W - 180
        self.fill(rx, mid - 16, 84, 32, BG2)
        self.text_mid(rx + 14, mid, '+ 만들기', 13, 'bold', WHITE)
        self.rect(rx + 104, mid - 8, 16, 14, WHITE)           # 알림 종
        self.fill(rx + 140, mid - 14, 28, 28, (120, 80, 200)) # 프로필
        self.text_mid(rx + 148, mid, 'W', 14, 'bold', WHITE)
        return top - self.HEADER_H

    # ── 왼쪽 단: 플레이어 · 제목 · 채널 줄 · 설명란 · 댓글 ──
    def watch_main(self, doc, y):
        x = self.left
        y = self.player(doc, x, y)
        y -= 14
        if doc['tags']:
            y = self.paragraph(doc['tags'], x, y, PLAYER_W, 13, self.LINK, 20) - 2
        y = self.paragraph('**' + doc['title'] + '**', x, y, PLAYER_W, 20, WHITE, 30) - 8
        y = self.channel_row(doc, x, y)
        y = self.description(doc, x, y - 14)
        return self.comments(doc, x, y - 24)

    def player(self, doc, x, y):
        # 검은 플레이어 + 영상 화면 + 아래 재생 막대(빨강)·조작 줄
        self.fill(x, y - PLAYER_H, PLAYER_W, PLAYER_H, BLACK)
        self.image(x, y - PLAYER_H, PLAYER_W, PLAYER_H, doc['image'])
        by = y - PLAYER_H + 44
        self.fill(x + 12, by, PLAYER_W - 24, 4, (90, 90, 90))
        self.fill(x + 12, by, (PLAYER_W - 24) * doc['played'], 4, RED)
        self.fill(x + 12 + (PLAYER_W - 24) * doc['played'] - 6, by - 4, 12, 12, RED)
        cy = y - PLAYER_H + 20
        for k in range(10):                                   # 재생 ▶ (세로선으로)
            h = 8 * (1 - k / 10)
            self.line(x + 20 + k, cy - h, x + 20 + k, cy + h, 1, WHITE)
        self.fill(x + 46, cy - 7, 3, 14, WHITE)               # 다음 ▶|
        self.line(x + 38, cy - 6, x + 44, cy, 2, WHITE)
        self.line(x + 38, cy + 6, x + 44, cy, 2, WHITE)
        total = doc['duration']
        self.text_mid(x + 70, cy, '%s / %s' % (played_time(total, doc['played']), total), 13, 'ui', WHITE)
        rx = x + PLAYER_W - 30
        for label in ['전체', '설정', '자막']:                  # 오른쪽 조작 단추 (글로 대신)
            rx -= text_width(label, 12) + 18
            self.text_mid(rx, cy, label, 12, 'ui', WHITE)
        return y - PLAYER_H

    def channel_row(self, doc, x, y):
        # 프로필 · 채널 이름(링크 가능) / 구독자 수 · 구독 단추 …… 좋아요|싫어요 · 공유 · 저장
        mid = y - 22
        self.fill(x, mid - 20, 40, 40, (60, 120, 160))
        self.text_mid(x + 12, mid, doc['channel'].strip('[]')[:1], 16, 'bold', WHITE)
        self.paragraph('**' + doc['channel'] + '**', x + 52, mid + 20, 220, 15, WHITE, 22)
        self.text_mid(x + 52, mid - 10, doc['subs'], 12, 'ui', SUBTLE)
        bx = x + 52 + max(text_width(doc['subs'], 12), 120) + 24
        self.fill(bx, mid - 18, 66, 36, WHITE)
        self.sub_spot = (bx + 33, mid)
        self.text_mid(bx + 15, mid, '구독', 14, 'bold', BLACK)
        rx = x + PLAYER_W
        for label in ['저장', '공유']:
            w = text_width(label, 14) + 32
            rx -= w + 8
            self.fill(rx, mid - 18, w, 36, BG2)
            self.text_mid(rx + 16, mid, label, 14, 'bold', WHITE)
        like = '좋아요 ' + doc['likes']
        w = text_width(like, 14) + 32 + 60
        rx -= w + 8
        self.fill(rx, mid - 18, w, 36, BG2)
        self.text_mid(rx + 16, mid, like, 14, 'bold', WHITE)
        self.line(rx + w - 60, mid - 12, rx + w - 60, mid + 12, 1, RULE)
        self.text_mid(rx + w - 46, mid, '비추천', 12, 'ui', WHITE)
        return y - 52

    def description(self, doc, x, y):
        # 설명란: 회색 상자 안에 '조회수 · 날짜' 굵게 + 문단들
        top = y
        cy = y - 12
        cy = self.paragraph('**%s  %s**' % (doc['views'], doc['date']), x + 14, cy, PLAYER_W - 28, 14, WHITE, 22) - 2
        for p in doc['description']:
            cy = self.body_paragraph(p, x + 14, cy, PLAYER_W - 28) - 8
        self.text_mid(x + 14, cy - 8, '간략히', 13, 'bold', WHITE)
        bottom = cy - 24
        self.items.insert(0, ('fill', bottom, top, x, bottom, PLAYER_W, top - bottom, BG2))   # 상자는 글 밑에 깔림
        return bottom

    def comments(self, doc, x, y):
        # '댓글 N개 · 정렬 기준' → 댓글 입력 줄 → 댓글 (프로필 · @이름 · 시각 / 글 / 좋아요 · 답글)
        n = len(doc['comments'])
        w = self.text_mid(x, y - 12, '댓글 %s개' % '{:,}'.format(n * 37 + 3), 18, 'bold', WHITE)
        self.text_mid(x + w + 30, y - 12, '정렬 기준', 14, 'bold', WHITE)
        y -= 44
        self.fill(x, y - 36, 36, 36, (120, 80, 200))
        self.text_mid(x + 52, y - 14, '댓글 추가...', 14, 'ui', SUBTLE)
        self.line(x + 52, y - 26, x + PLAYER_W, y - 26, 1, RULE)
        y -= 60
        for i, c in enumerate(doc['comments']):
            self.fill(x, y - 36, 36, 36, AVATARS[i % len(AVATARS)])
            w = self.text_mid(x + 52, y - 8, '@' + c['user'], 13, 'bold', WHITE)
            self.text_mid(x + 60 + w, y - 8, c.get('time', '1일 전'), 12, 'ui', SUBTLE)
            cy = self.body_paragraph(c['text'], x + 52, y - 20, PLAYER_W - 52) - 6
            lw = self.text_mid(x + 52, cy - 8, '좋아요 ' + c.get('likes', '12'), 12, 'ui', SUBTLE)
            self.text_mid(x + 52 + lw + 24, cy - 8, '답글', 12, 'bold', WHITE)
            y = cy - 40
        return y

    # ── 오른쪽 단: 칩 줄 · 추천 동영상 (중간에 쇼츠 선반) ──
    def sidebar(self, doc, y):
        x, w = SIDE_X, config.SCREEN_W - 24 - SIDE_X
        cx = x
        for i, chip in enumerate(CHIPS):
            cw = text_width(chip, 13) + 22
            if cx + cw > x + w:
                break
            self.fill(cx, y - 32, cw, 32, WHITE if i == 0 else BG2)
            self.text_mid(cx + 11, y - 16, chip, 13, 'bold', BLACK if i == 0 else WHITE)
            cx += cw + 8
        y -= 48
        for i, v in enumerate(doc['up_next']):
            if i == 3 and doc['shorts']:
                y = self.shorts_shelf(doc['shorts'], x, y, w)
            y = self.up_next_card(v, x, y, w)
        if len(doc['up_next']) <= 3 and doc['shorts']:
            y = self.shorts_shelf(doc['shorts'], x, y, w)
        return y

    def up_next_card(self, v, x, y, w):
        # 썸네일(오른쪽 아래 재생 시간) + 제목(굵게 두 줄까지) / 채널 / 조회수 · 날짜
        self.fill(x, y - THUMB_H, THUMB_W, THUMB_H, BG2)
        self.image(x, y - THUMB_H, THUMB_W, THUMB_H, v['image'])
        dur = v.get('duration', '8:12')
        dw = text_width(dur, 11, 'bold') + 8
        self.fill(x + THUMB_W - dw - 4, y - THUMB_H + 4, dw, 16, BLACK)
        self.text_mid(x + THUMB_W - dw, y - THUMB_H + 12, dur, 11, 'bold', WHITE)
        tx, tw = x + THUMB_W + 10, w - THUMB_W - 10
        cy = self.paragraph(v['title'], tx, y, tw, 14, WHITE, 20) - 2
        self.text_mid(tx, cy - 8, v.get('channel', 'W·E·B 채널'), 12, 'ui', SUBTLE)
        self.text_mid(tx, cy - 26, v.get('views', '조회수 1만회 · 1주 전'), 12, 'ui', SUBTLE)
        return min(y - THUMB_H, cy - 34) - 12

    def shorts_shelf(self, shorts, x, y, w):
        # 'Shorts' 머리 + 세로(9:16) 썸네일 두 칸씩 + 제목 · 조회수 — 제목을 밟으면 쇼츠 화면으로
        y -= 6
        self.fill(x, y - 22, 18, 22, RED)
        self.text_mid(x + 4, y - 11, 'S', 13, 'bold', WHITE)
        self.text_mid(x + 26, y - 11, 'Shorts', 18, 'bold', WHITE)
        y -= 38
        cols, gap = 2, 10
        cw = (w - gap) / cols
        ch = cw * 16 / 9
        row_top = y
        lowest = y
        for i, s in enumerate(shorts[:4]):
            col = i % cols
            if col == 0 and i > 0:
                row_top = lowest - 14
            sx = x + col * (cw + gap)
            self.fill(sx, row_top - ch, cw, ch, BG2)
            self.image(sx, row_top - ch, cw, ch, s['image'])
            cy = self.paragraph(s['title'], sx, row_top - ch - 8, cw, 14, WHITE, 20) - 2
            self.text_mid(sx, cy - 8, s.get('views', '조회수 12만회'), 12, 'ui', SUBTLE)
            lowest = min(lowest, cy - 20)
        self.line(x, lowest - 10, x + w, lowest - 10, 1, RULE)
        return lowest - 26


    # ── 쇼츠 화면 ──
    def shorts_page(self, doc, top):
        # 카드를 SHORT_H + SHORT_GAP 간격으로 쌓는다. 카드 k가 화면 가운데에 오도록 위·아래 여백 = (보이는 창 − 카드) / 2
        view_h = config.SCREEN_H - config.HUD_BAR_H
        pad = (view_h - config.SHORT_H) / 2
        w, h = config.SHORT_W, config.SHORT_H
        x = (config.SCREEN_W - w) / 2
        y = top - pad
        for i, card in enumerate(doc['cards']):
            self.short_card(card, x, y - h, w, h, i, len(doc['cards']))
            self.short_cards.append((x, y - h, w, h))
            y -= h + config.SHORT_GAP
        bottom = y + config.SHORT_GAP
        self.exit_box(bottom + 1)
        return bottom - (pad - config.PAGE_BOTTOM_PAD)     # 마지막 카드도 화면 가운데에 올 수 있게

    def short_card(self, card, x, y, w, h, i, n):
        # 세로 영상(그림) + 아래 글 상자(@채널 · 구독 / 제목 / 해시태그 / ▶ 전체 동영상) + 오른쪽 단추 줄 + 맨 오른쪽 위·아래 화살표
        self.fill(x, y, w, h, BLACK)
        self.image(x, y, w, h, card['image'])
        self.fill(x, y, w, CAPTION_H, (10, 10, 10))
        cx, cw = x + 12, w - 24
        cy = y + CAPTION_H - 8
        self.fill(cx, cy - 22, 22, 22, AVATARS[i % len(AVATARS)])
        nw = self.text_mid(cx + 30, cy - 11, '@' + card.get('channel', 'web'), 13, 'bold', WHITE)
        self.fill(cx + 40 + nw, cy - 22, 44, 22, WHITE)
        self.text_mid(cx + 48 + nw, cy - 11, '구독', 12, 'bold', BLACK)
        cy = self.paragraph(card['title'], cx, cy - 30, cw, 14, WHITE, 20)
        if card.get('tags'):
            cy = self.paragraph(card['tags'], cx, cy - 2, cw, 13, self.LINK, 19)
        if card.get('full'):
            self.paragraph(card['full'], cx, cy - 4, cw, 13, WHITE, 19)
        bx = x + w + 18                                       # 오른쪽 단추 줄: 좋아요 · 싫어요 · 댓글 · 공유 · 리믹스
        by = y + 8
        for label, count in reversed([('좋아요', card.get('likes', '1.2만')), ('댓글', card.get('comments', '320')),
                                      ('공유', '공유'), ('리믹스', '리믹스')]):
            self.fill(bx, by + 20, 44, 44, BG2)
            self.text_mid(bx + (44 - text_width(label[:1], 14, 'bold')) / 2, by + 42, label[:1], 14, 'bold', WHITE)
            self.text_mid(bx + (44 - text_width(count, 11)) / 2, by + 8, count, 11, 'ui', WHITE)
            by += 76
        ax = config.SCREEN_W - 80                             # 이전·다음 화살표 (꾸밈)
        mid = y + h / 2
        for k, d in enumerate((1, -1)):
            ay = mid + d * 34
            self.fill(ax, ay - 24, 48, 48, BG2)
            self.line(ax + 14, ay - d * 6, ax + 24, ay + d * 6, 2, WHITE if (i > 0 if d > 0 else i < n - 1) else RULE)
            self.line(ax + 24, ay + d * 6, ax + 34, ay - d * 6, 2, WHITE if (i > 0 if d > 0 else i < n - 1) else RULE)


AVATARS = [(200, 90, 60), (60, 150, 110), (90, 110, 200), (170, 120, 50), (150, 70, 160), (70, 140, 170)]


def played_time(total, k):
    # '12:40'과 재생 비율 k → 지금 재생 위치 글 ('3:48')
    secs = 0
    for part in total.split(':'):                       # '12:40' 또는 '1:02:18' (시:분:초)
        secs = secs * 60 + int(part)
    t = int(secs * k)
    if t >= 3600:
        return '%d:%02d:%02d' % (t // 3600, t // 60 % 60, t % 60)
    return '%d:%02d' % (t // 60, t % 60)
