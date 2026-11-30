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
# 홈 피드 (kind: home, S20) — 왼쪽 안내 바 + 칩 줄 + 영상 카드 3열 + 쇼츠 선반
#   chips?: [글, ...]   ad?: {title, image, channel(광고주), cta}   videos: [카드]   shorts: [{title, image, views}]   more: [카드]
#   카드 = {title([[영상 제목]] — 그 문서가 있으면 파란 링크, 없으면 보통 글), image, channel(표기 글), views, date, duration}
#   guide_on: 안내 바에서 지금 화면 항목 ('홈' 등)
#
# 구독 (kind: subs, S20) — title '구독'. 구독 채널 프로필 줄 + heading?('최신순') + videos: [카드]
# 채널 (kind: channel, S20) — title = 채널 이름 (시청·피드의 channel 글과 같게 쓰면 그곳이 이 채널 링크가 됨)
#   handle('@아이디'), subs, count('동영상 48개'), about(소개 표기 글), banner {image, crop: [u, v]}(그림의 가로 띠), section?, videos: [카드]
#
# 쇼츠 화면 (kind: shorts, S15-2) — 세로 카드가 위아래로 쌓인 피드. 화면에 카드 하나가 가운데, 재생 막대가 차면 다음 카드로
#   cards: [{image, channel, title, tags, full, likes, comments, comment_list?}]
#          comment_list: [{user, time, text, likes}] 이 있으면 그 카드 오른쪽에 댓글 창이 열림 (S20, text는 표기 글)
#          title·tags는 표기 글 (해시태그에 [[링크]]·{{키워드 자리}} 가능), full은 '전체 동영상' 링크 표기 ([[시청 페이지|▶ 전체 동영상 보기]])
import sys

import config
from ui.draw import text_width
from world import theme
from world.page_layout import PageLayout

# 색 (S20 — 다크·화이트 두 모드, world/theme.py가 모드에 맞는 값으로 바꿔 끼움). 유튜브 실제 테마 색을 레퍼런스로
PALETTE = {
    'dark': {'BG': (15, 15, 15), 'SURFACE': (39, 39, 39), 'LINE': (63, 63, 63), 'SUB': (170, 170, 170),
             'FG': (241, 241, 241), 'FIELD': (18, 18, 18), 'BTN_BG': (241, 241, 241), 'BTN_FG': (15, 15, 15)},
    'light': {'BG': (255, 255, 255), 'SURFACE': (242, 242, 242), 'LINE': (204, 204, 204), 'SUB': (96, 96, 96),
              'FG': (15, 15, 15), 'FIELD': (255, 255, 255), 'BTN_BG': (15, 15, 15), 'BTN_FG': (255, 255, 255)},
}
#   BG 바탕 · SURFACE 칩·단추·설명란 · LINE 구분선·테두리 · SUB 조회수·시각 · FG 글·아이콘 · FIELD 검색칸
#   BTN_BG/BTN_FG 선택된 칩·구독 단추 (다크: 흰 바탕 검은 글, 화이트: 검은 바탕 흰 글)
ON_DARK = (241, 241, 241)    # 영상 위에 얹는 글·아이콘 (플레이어 조작 줄·재생 시간·쇼츠 글 상자) — 모드와 상관없이
PLAYER = (0, 0, 0)           # 플레이어 바탕
RED = (255, 0, 51)           # 로고·재생 막대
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
GUIDE_W = 232                # 왼쪽 안내 바 폭 (홈·구독·채널 화면, S20)
FEED_X = GUIDE_W + 16        # 홈 피드 시작 x
HOME_CHIPS = ['전체', '음악', '게임', '요리', '브이로그', '실시간', '최근에 업로드된 동영상', '새로운 맞춤 동영상']
# 안내 바 항목 (보일 글, 링크 대상 문서 제목, 아이콘) — 대상 문서가 없으면 보통 글
GUIDE = [[('홈', 'W·E·B 튜브 홈', 'home'), ('Shorts', '쇼츠: 보스전 마지막 1HP 역전', 'shorts'), ('구독', '구독', 'social')],
         [('시청 기록', '시청 기록', 'snooze'), ('나중에 볼 동영상', '나중에 볼 동영상', 'save'), ('좋아요 표시한 동영상', '좋아요 표시한 동영상', 'like')]]
CHANNEL_TABS = ['홈', '동영상', 'Shorts', '재생목록', '커뮤니티']
SUBSCRIBED = ['공략왕 게임채널', '자취요리 연구소', '미스터리 웹', '홈트레이닝 매일', '가성비 리뷰']


class VideoLayout(PageLayout):
    BODY_SIZE = 15
    LINE_H = 24
    TEXT = (225, 225, 225)            # (글색·링크색·밝기는 아래 theme.register로 모드마다 바뀜)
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
        if doc['kind'] == 'home':
            return self.home_page(doc, top)                       # 홈 피드 (S20)
        if doc['kind'] == 'subs':
            return self.subs_page(doc, top)                       # 구독 (S20)
        if doc['kind'] == 'channel':
            return self.channel_page(doc, top)                    # 채널 (S20)
        main = self.watch_main(doc, y - 24)
        side = self.sidebar(doc, y - 24)
        y = self.exit_box(min(main, side) - 10)
        return y - 40

    # ── 머리글 ──
    def logo(self, x, mid):
        # 로고 심볼(그림 icons/video_logo.png, 빨강을 입힘 — 없으면 빨간 둥근 재생 단추 + 흰 삼각형) + 'W·E·B 튜브'
        s = len(self.items)
        self.round(x, mid - 10, 30, 20, 6, RED)
        self.play_icon(x + 12, mid, 7, ON_DARK)
        self.icon('video_logo', x - 2, mid - 17, 34, RED, s)
        w = self.text_mid(x + 36, mid, 'W·E·B', 18, 'bold', FG)
        self.text_mid(x + 40 + w, mid, '튜브', 15, 'bold', FG)
        return x + 40 + w + 40

    def play_icon(self, x, mid, h, color):
        # ▶ (짧은 세로선 여러 개로) — 왼쪽 x, 세로 가운데 mid, 반높이 h
        n = int(h * 1.2)
        for k in range(n):
            hk = h * (1 - k / n)
            self.line(x + k, mid - hk, x + k, mid + hk, 1, color)

    def circle(self, x, y, d, color):
        # 지름 d인 꽉 찬 원 (프로필·둥근 단추) — 왼쪽 아래 (x, y)
        self.round(x, y, d, d, d / 2, color)

    def header(self, top):
        # ≡ · 로고 · 가운데 알약 모양 검색창(오른쪽 돋보기 단추와 이어짐) · 둥근 마이크 · 만들기 · 알림 · 둥근 프로필
        mid = top - self.HEADER_H / 2
        s = len(self.items)
        for k in range(3):
            self.line(24, mid - 6 + k * 6, 42, mid - 6 + k * 6, 2, FG)
        self.icon('menu', 21, mid - 12, 24, FG, s)
        self.logo(64, mid)
        sw, bw = 540, 64
        sx = (config.SCREEN_W - sw) / 2 + 10
        self.round(sx, mid - 18, sw + bw, 36, 18, LINE)                 # 테두리 (알약 하나)
        self.round(sx + 1, mid - 17, sw - 1, 34, 17, FIELD)            # 검색칸: 왼쪽만 둥글게
        self.fill(sx + sw - 18, mid - 17, 18, 34, FIELD)
        self.round(sx + sw, mid - 17, bw - 1, 34, 17, SURFACE)          # 돋보기 단추: 오른쪽만 둥글게
        self.fill(sx + sw, mid - 17, 18, 34, SURFACE)
        self.text_mid(sx + 18, mid, '검색', 15, 'ui', SUB)
        s = len(self.items)
        self.round(sx + sw + 22, mid - 4, 13, 13, 6.5, FG)                 # 돋보기: 동그라미 + 손잡이
        self.round(sx + sw + 24, mid - 2, 9, 9, 4.5, SURFACE)
        self.line(sx + sw + 33, mid - 4, sx + sw + 40, mid - 11, 2, FG)
        self.icon('search', sx + sw + 20, mid - 12, 24, FG, s)
        self.circle(sx + sw + bw + 14, mid - 18, 36, SURFACE)              # 마이크 단추
        s = len(self.items)
        self.round(sx + sw + bw + 28, mid - 4, 8, 13, 4, FG)
        self.line(sx + sw + bw + 32, mid - 6, sx + sw + bw + 32, mid - 10, 2, FG)
        self.icon('mic', sx + sw + bw + 20, mid - 12, 24, FG, s)
        rx = config.SCREEN_W - 180
        self.round(rx, mid - 18, 86, 36, 18, SURFACE)                      # + 만들기
        s = len(self.items)
        self.text_mid(rx + 12, mid, '+', 15, 'bold', FG)
        self.icon('create', rx + 10, mid - 10, 20, FG, s)
        self.text_mid(rx + 36, mid, '만들기', 13, 'bold', FG)
        s = len(self.items)
        self.round(rx + 104, mid - 7, 16, 15, 6, FG)                      # 알림 종
        self.fill(rx + 102, mid - 8, 20, 2, FG)
        self.icon('bell', rx + 100, mid - 12, 24, FG, s)
        self.circle(rx + 140, mid - 15, 30, (120, 80, 200))                # 프로필
        self.text_mid(rx + 149, mid, 'W', 14, 'bold', ON_DARK)
        return top - self.HEADER_H

    # ── 왼쪽 단: 플레이어 · 제목 · 채널 줄 · 설명란 · 댓글 ──
    def watch_main(self, doc, y):
        x = self.left
        y = self.player(doc, x, y)
        y -= 14
        if doc['tags']:
            y = self.paragraph(doc['tags'], x, y, PLAYER_W, 13, self.LINK, 20) - 2
        y = self.paragraph('**' + doc['title'] + '**', x, y, PLAYER_W, 20, FG, 30) - 8
        y = self.channel_row(doc, x, y)
        y = self.description(doc, x, y - 14)
        return self.comments(doc, x, y - 24)

    def player(self, doc, x, y):
        # 모서리가 둥근 검은 플레이어 + 영상 화면. 조작 줄(재생 막대·단추)은 평소엔 숨어 있다가
        # 크롤러가 화면 위에 올라가면 아래에서 올라오며 나타남 (hover 'player')
        bottom = y - PLAYER_H
        self.fill(x, bottom, PLAYER_W, PLAYER_H, PLAYER)
        self.image(x, bottom, PLAYER_W, PLAYER_H, doc['image'])
        self.corners(x, bottom, PLAYER_W, PLAYER_H, 12, BG)
        start = len(self.items)
        bw = PLAYER_W - 24
        by = bottom + 46
        played = bw * doc['played']
        self.round(x + 12, by, bw, 4, 2, (120, 120, 120))                  # 재생 막대: 회색 · 불러온 곳 · 빨강
        self.round(x + 12, by, min(bw, played + bw * 0.12), 4, 2, (200, 200, 200))
        self.round(x + 12, by, played, 4, 2, RED)
        self.circle(x + 12 + played - 7, by - 5, 14, RED)
        cy = bottom + 22
        s = len(self.items)
        self.fill(x + 18, cy - 8, 4, 16, ON_DARK)                          # ⏸
        self.fill(x + 26, cy - 8, 4, 16, ON_DARK)
        self.icon('pause', x + 12, cy - 12, 24, ON_DARK, s)
        s = len(self.items)
        self.fill(x + 48, cy - 7, 2, 14, ON_DARK)                          # ⏮
        for k in range(8):
            self.line(x + 58 - k, cy - 7 * (1 - k / 8), x + 58 - k, cy + 7 * (1 - k / 8), 1, ON_DARK)
        self.icon('prev', x + 50, cy - 12, 24, ON_DARK, s)
        s = len(self.items)
        self.play_icon(x + 70, cy, 7, ON_DARK)                             # ⏭
        self.fill(x + 79, cy - 7, 2, 14, ON_DARK)
        self.icon('next', x + 82, cy - 12, 24, ON_DARK, s)
        s = len(self.items)
        self.fill(x + 96, cy - 4, 5, 8, ON_DARK)                           # 🔈
        for k in range(6):
            self.line(x + 101 + k, cy - 4 - k, x + 101 + k, cy + 4 + k, 1, ON_DARK)
        self.icon('volume', x + 118, cy - 12, 24, ON_DARK, s)
        total = doc['duration']
        tw = self.text_mid(x + 154, cy, '%s / %s' % (played_time(total, doc['played']), total), 13, 'ui', ON_DARK)
        if doc.get('chapter'):
            self.text_mid(x + 154 + tw + 18, cy, doc['chapter'] + '  ›', 13, 'bold', ON_DARK)
        rx = x + PLAYER_W - 34                                             # 오른쪽: 전체 화면 · 극장 · 설정 · 자막
        s = len(self.items)
        for k, (dx, dy) in enumerate(((0, 0), (16, 0), (0, 12), (16, 12))):   # 전체 화면 ⛶: 모서리 넷
            ex, ey = rx + dx, cy - 6 + dy
            self.line(ex, ey, ex + (4 if dx == 0 else -4), ey, 2, ON_DARK)
            self.line(ex, ey, ex, ey + (4 if dy == 0 else -4), 2, ON_DARK)
        self.icon('fullscreen', rx - 4, cy - 12, 24, ON_DARK, s)
        rx -= 40
        s = len(self.items)
        self.rect(rx, cy - 7, 22, 14, ON_DARK)                             # 극장 모드
        self.icon('theater', rx - 1, cy - 12, 24, ON_DARK, s)
        rx -= 38
        s = len(self.items)
        self.circle(rx, cy - 9, 18, ON_DARK)                               # 설정 (톱니 대신 고리)
        self.circle(rx + 5, cy - 4, 8, PLAYER)
        self.icon('settings', rx - 3, cy - 12, 24, ON_DARK, s)
        self.round(rx + 15, cy + 5, 10, 7, 2, RED)                          # HD 딱지 (톱니 오른쪽 위)
        rx -= 40
        s = len(self.items)
        self.round(rx, cy - 8, 24, 16, 3, ON_DARK)                         # 자막 CC
        self.text_mid(rx + 4, cy, 'CC', 9, 'bold', PLAYER)
        self.icon('cc', rx, cy - 12, 24, ON_DARK, s)
        overlay = self.items[start:]
        del self.items[start:]
        self.hover('player', x, bottom, PLAYER_W, PLAYER_H, len(self.items), overlay)
        return bottom

    def channel_row(self, doc, x, y):
        # 둥근 프로필 · 채널 이름(링크 가능) / 구독자 수 · 알약 구독 단추 …… 좋아요|싫어요 · 공유 · 저장 (모두 알약)
        mid = y - 22
        self.circle(x, mid - 20, 40, (60, 120, 160))
        self.text_mid(x + 12, mid, doc['channel'].strip('[]')[:1], 16, 'bold', ON_DARK)
        ch = doc['channel']
        if '[[' not in ch and ch in self.titles:
            ch = '[[%s]]' % ch                                             # 채널 문서가 있으면 채널 이름이 링크 (S20)
        self.paragraph(ch if '[[' in ch else '**' + ch + '**', x + 52, mid + 20, 220, 15, FG, 22)
        self.text_mid(x + 52, mid - 10, doc['subs'], 12, 'ui', SUB)
        bx = x + 52 + max(text_width(doc['subs'], 12), 120) + 24
        self.round(bx, mid - 18, 66, 36, 18, BTN_BG)
        self.sub_spot = (bx + 33, mid)
        self.text_mid(bx + 18, mid, '구독', 14, 'bold', BTN_FG)
        rx = x + PLAYER_W - 36                                # ··· 더보기 (둥근 단추)
        self.circle(rx, mid - 18, 36, SURFACE)
        s = len(self.items)
        self.text_mid(rx + 8, mid, '···', 14, 'bold', FG)
        self.icon('more_horiz', rx + 8, mid - 10, 20, FG, s)
        for label, name in [('저장', 'save'), ('공유', 'share')]:   # [아이콘 글] 알약
            w = text_width(label, 14) + 54
            rx -= w + 8
            self.round(rx, mid - 18, w, 36, 18, SURFACE)
            self.icon(name, rx + 14, mid - 10, 20, FG, len(self.items))
            self.text_mid(rx + 40, mid, label, 14, 'bold', FG)
        w = text_width(doc['likes'], 14) + 44 + 52                # [좋아요 수 | 싫어요] 하나로 이어진 알약
        rx -= w + 8
        self.round(rx, mid - 18, w, 36, 18, SURFACE)
        s = len(self.items)
        self.text_mid(rx + 14, mid, '▲', 13, 'bold', FG)
        self.icon('like', rx + 12, mid - 10, 20, FG, s)
        self.text_mid(rx + 38, mid, doc['likes'], 14, 'bold', FG)
        self.line(rx + w - 50, mid - 12, rx + w - 50, mid + 12, 1, LINE)
        s = len(self.items)
        self.text_mid(rx + w - 32, mid, '▼', 13, 'bold', FG)
        self.icon('dislike', rx + w - 35, mid - 10, 20, FG, s)
        return y - 52

    def description(self, doc, x, y):
        # 설명란: 모서리가 둥근 회색 상자 안에 '조회수 · 날짜' 굵게 + 문단들
        top = y
        cy = y - 12
        cy = self.paragraph('**%s  %s**' % (doc['views'], doc['date']), x + 14, cy, PLAYER_W - 28, 14, FG, 22) - 2
        for p in doc['description']:
            cy = self.body_paragraph(p, x + 14, cy, PLAYER_W - 28) - 8
        self.text_mid(x + 14, cy - 8, '간략히', 13, 'bold', FG)
        bottom = cy - 24
        self.items.insert(0, ('round', bottom, top, x, bottom, PLAYER_W, top - bottom, 12, SURFACE))   # 상자는 글 밑에 깔림
        return bottom

    def comments(self, doc, x, y):
        # '댓글 N개 · 정렬 기준' → 댓글 입력 줄 → 댓글 (둥근 프로필 · @이름 · 시각 / 글 / 좋아요 · 답글)
        n = len(doc['comments'])
        w = self.text_mid(x, y - 12, '댓글 %s개' % '{:,}'.format(n * 37 + 3), 18, 'bold', FG)
        self.icon('sort', x + w + 30, y - 22, 20, FG, len(self.items))
        self.text_mid(x + w + 56, y - 12, '정렬 기준', 14, 'bold', FG)
        y -= 44
        self.circle(x, y - 36, 36, (120, 80, 200))
        self.text_mid(x + 52, y - 14, '댓글 추가...', 14, 'ui', SUB)
        self.line(x + 52, y - 26, x + PLAYER_W, y - 26, 1, LINE)
        y -= 60
        for i, c in enumerate(doc['comments']):
            self.circle(x, y - 36, 36, AVATARS[i % len(AVATARS)])
            w = self.text_mid(x + 52, y - 8, '@' + c['user'], 13, 'bold', FG)
            self.text_mid(x + 60 + w, y - 8, c.get('time', '1일 전'), 12, 'ui', SUB)
            cy = self.body_paragraph(c['text'], x + 52, y - 20, PLAYER_W - 52) - 6
            lw = self.text_mid(x + 52, cy - 8, '좋아요 ' + c.get('likes', '12'), 12, 'ui', SUB)
            self.text_mid(x + 52 + lw + 24, cy - 8, '답글', 12, 'bold', FG)
            y = cy - 40
        return y

    # ── 오른쪽 단: 칩 줄 · 추천 동영상 (중간에 쇼츠 선반) ──
    def sidebar(self, doc, y):
        x, w = SIDE_X, config.SCREEN_W - 24 - SIDE_X
        cx = x
        for i, chip in enumerate(CHIPS):
            cw = text_width(chip, 13) + 24
            if cx + cw > x + w:
                break
            self.round(cx, y - 32, cw, 32, 8, BTN_BG if i == 0 else SURFACE)
            self.text_mid(cx + 12, y - 16, chip, 13, 'bold', BTN_FG if i == 0 else FG)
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
        # 둥근 썸네일(오른쪽 아래 재생 시간) + 제목(굵게 두 줄까지) / 채널 / 조회수 · 날짜
        # 크롤러가 올라가면 카드 둘레가 옅게 밝아지고 오른쪽에 ⋮ 단추가 보임 (hover 'card')
        start = len(self.items)
        self.fill(x, y - THUMB_H, THUMB_W, THUMB_H, SURFACE)
        self.image(x, y - THUMB_H, THUMB_W, THUMB_H, v['image'])
        self.corners(x, y - THUMB_H, THUMB_W, THUMB_H, 8, BG)
        dur = v.get('duration', '8:12')
        dw = text_width(dur, 11, 'bold') + 8
        self.round(x + THUMB_W - dw - 4, y - THUMB_H + 4, dw, 16, 4, PLAYER)
        self.text_mid(x + THUMB_W - dw, y - THUMB_H + 12, dur, 11, 'bold', ON_DARK)
        tx, tw = x + THUMB_W + 10, w - THUMB_W - 26
        cy = self.paragraph(v['title'], tx, y, tw, 14, FG, 20) - 2
        self.text_mid(tx, cy - 8, v.get('channel', 'W·E·B 채널'), 12, 'ui', SUB)
        self.text_mid(tx, cy - 26, v.get('views', '조회수 1만회 · 1주 전'), 12, 'ui', SUB)
        bottom = min(y - THUMB_H, cy - 34)
        self.hover_card(x, bottom, w, y - bottom, start)
        return bottom - 12

    def hover_card(self, x, bottom, w, h, start):
        # 카드 강조 + 오른쪽 위 ⋮ (점 셋) — ⋮은 호버할 때만 보이는 조작 줄로
        mark = len(self.items)
        for k in range(3):
            self.circle(x + w - 8, bottom + h - 8 - k * 6, 4, FG)
        self.icon('more_vert', x + w - 16, bottom + h - 24, 20, FG, mark)
        overlay = self.items[mark:]
        del self.items[mark:]
        self.hover('card', x, bottom, w, h, start, overlay)

    def shorts_shelf(self, shorts, x, y, w):
        # 'Shorts' 머리 + 둥근 세로(9:16) 썸네일 두 칸씩 + 제목 · 조회수 — 제목을 밟으면 쇼츠 화면으로
        y -= 6
        s = len(self.items)
        self.round(x, y - 22, 18, 22, 5, RED)
        self.play_icon(x + 6, y - 11, 5, ON_DARK)
        self.icon('shorts', x - 2, y - 23, 24, RED, s)
        self.text_mid(x + 26, y - 11, 'Shorts', 18, 'bold', FG)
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
            start = len(self.items)
            self.fill(sx, row_top - ch, cw, ch, SURFACE)
            self.image(sx, row_top - ch, cw, ch, s['image'])
            self.corners(sx, row_top - ch, cw, ch, 10, BG)
            cy = self.paragraph(s['title'], sx, row_top - ch - 8, cw, 14, FG, 20) - 2
            self.text_mid(sx, cy - 8, s.get('views', '조회수 12만회'), 12, 'ui', SUB)
            self.hover_card(sx, cy - 18, cw, row_top - (cy - 18), start)
            lowest = min(lowest, cy - 20)
        self.line(x, lowest - 10, x + w, lowest - 10, 1, LINE)
        return lowest - 26


    # ── 왼쪽 안내 바 (S20 — 홈·구독·채널 화면) ──
    def guide(self, doc, top):
        # 홈 · Shorts · 구독 / 내 페이지 / 구독 채널(둥근 프로필) — 항목은 문서가 있으면 파란 링크, 없으면 보통 글.
        # 지금 화면의 항목은 둥근 회색 띠
        x, w = 12, GUIDE_W - 24
        y = top - self.HEADER_H - 8
        here = doc.get('guide_on', '')
        for group in GUIDE:
            for label, target, icon in group:
                on = label == here
                start = len(self.items)
                if on:
                    self.round(x, y - 40, w, 40, 10, SURFACE)
                self.guide_icon(icon, x + 14, y - 32, FG)
                text = label if on else self.guide_link(target, label)
                self.paragraph(('**%s**' % text) if on else text, x + 56, y - 8, w - 60, 14, FG, 22)
                if not on:
                    self.hover('card', x, y - 40, w, 40, start, r=10, pad=0)
                y -= 42
            y -= 10
            self.line(x + 10, y + 4, x + w, y + 4, 1, LINE)
            y -= 14
        self.text_mid(x + 14, y - 12, '구독', 16, 'bold', FG)
        y -= 34
        for i, name in enumerate(SUBSCRIBED):
            start = len(self.items)
            self.circle(x + 14, y - 32, 26, avatar_color(name))           # 채널마다 늘 같은 색 (피드 카드와 같게)
            self.text_mid(x + 27 - text_width(name[:1], 12, 'bold') / 2, y - 19, name[:1], 12, 'bold', ON_DARK)
            self.paragraph(self.guide_link(name, name), x + 56, y - 8, w - 60, 14, FG, 22)
            self.hover('card', x, y - 40, w, 40, start, r=10, pad=0)
            y -= 42
        return y

    def guide_link(self, target, label):
        return '[[%s|%s]]' % (target, label) if target in self.titles else label

    def guide_icon(self, icon, x, y, color):
        # 안내 바 아이콘 (그림 아이콘이 없으면 작은 도형) — 홈은 집 모양을 선으로
        if icon == 'home':
            self.line(x + 2, y + 10, x + 12, y + 19, 2, color)
            self.line(x + 12, y + 19, x + 22, y + 10, 2, color)
            self.rect(x + 5, y + 2, 14, 10, color)
        else:
            self.icon(icon, x, y, 24, color, len(self.items))

    # ── 홈 피드 (kind: home, S20) ──
    def home_page(self, doc, top):
        # 왼쪽 안내 바 + 칩 줄 → 영상 카드 3열(맨 앞 광고 카드) → 쇼츠 선반 → 영상 카드
        side = self.guide(doc, top)
        x0, w = FEED_X, config.SCREEN_W - FEED_X - 24
        y = self.chips(doc.get('chips', HOME_CHIPS), x0, top - self.HEADER_H - 12, w)
        cards = list(doc.get('videos', []))
        if doc.get('ad'):
            cards.insert(0, dict(doc['ad'], ad=True))
        y = self.video_grid(cards, x0, y, w)
        if doc.get('shorts'):
            y = self.shorts_row(doc['shorts'], x0, y - 10, w)
        y = self.video_grid(doc.get('more', []), x0, y - 10, w)
        return self.exit_box(min(y, side) - 10) - 40

    def chips(self, chips, x, y, w):
        # 칩 줄 (첫 칩이 선택됨) — 크롤러가 올라가면 진해짐
        cx = x
        for i, chip in enumerate(chips):
            cw = text_width(chip, 14) + 26
            if cx + cw > x + w:
                break
            start = len(self.items)
            self.round(cx, y - 34, cw, 34, 8, BTN_BG if i == 0 else SURFACE)
            self.text_mid(cx + 13, y - 17, chip, 14, 'bold', BTN_FG if i == 0 else FG)
            if i:
                self.hover('card', cx, y - 34, cw, 34, start, r=8, pad=0)
            cx += cw + 12
        return y - 56

    def video_grid(self, cards, x, y, w, cols=3):
        # 영상 카드 격자 (3열) — 줄마다 가장 긴 카드 아래로
        if not cards:
            return y
        gap = 18
        cw = (w - gap * (cols - 1)) / cols
        for row in range(0, len(cards), cols):
            lowest = y
            for i, card in enumerate(cards[row:row + cols]):
                lowest = min(lowest, self.feed_card(card, x + i * (cw + gap), y, cw))
            y = lowest - 26
        return y

    def feed_card(self, c, x, y, w):
        # 영상 카드: 둥근 썸네일(재생 시간) · 둥근 프로필 · 제목(두 줄) · 채널 · 조회수 · 날짜
        # 광고 카드(ad): 썸네일 · 제목 · '스폰서 · 광고주' · 파란 '자세히 알아보기' 단추
        # 제목은 그 영상 문서가 있으면 파란 링크, 없으면 보통 글 (뉴스 메인과 같음). 크롤러가 올라가면 카드 둘레가 밝아지고 ⋮
        start = len(self.items)
        th = w * 9 / 16
        self.fill(x, y - th, w, th, SURFACE)
        self.image(x, y - th, w, th, c['image'])
        self.corners(x, y - th, w, th, 12, BG)
        if not c.get('ad'):
            dur = c.get('duration', '10:00')
            dw = text_width(dur, 12, 'bold') + 10
            self.round(x + w - dw - 8, y - th + 8, dw, 20, 4, PLAYER)
            self.text_mid(x + w - dw - 3, y - th + 18, dur, 12, 'bold', ON_DARK)
        cy = y - th - 12
        title = self.link_or_plain(c['title'])
        if c.get('ad'):
            ty = self.paragraph('**%s**' % title if '[[' not in title else title, x, cy, w, 15, FG, 22) - 4
            ty = self.paragraph('**스폰서** · ' + c.get('channel', '광고주'), x, ty, w, 13, SUB, 20) - 10
            self.round(x, ty - 36, w, 36, 18, (62, 166, 255) if not theme.light() else (6, 95, 212))
            label = c.get('cta', '자세히 알아보기')
            self.text_mid(x + (w - text_width(label, 14, 'bold')) / 2, ty - 18, label, 14, 'bold', (15, 15, 15) if not theme.light() else (255, 255, 255))
            bottom = ty - 36
        else:
            name = c.get('channel', 'W·E·B 채널')
            if '[[' not in name and name in self.titles:
                name = '[[%s]]' % name                                       # 채널 문서가 있으면 채널 이름이 링크
            shown = name.split('|')[-1].strip('[]')
            self.circle(x, cy - 36, 36, avatar_color(shown))
            self.text_mid(x + 18 - text_width(shown[:1], 14, 'bold') / 2, cy - 18, shown[:1], 14, 'bold', ON_DARK)
            tx, tw = x + 48, w - 48 - 20
            ty = self.paragraph(title if '[[' in title else '**%s**' % title, tx, cy, tw, 15, FG, 22) - 2
            ty = self.paragraph(name if '[[' in name else name, tx, ty, tw, 13, SUB, 20)
            self.text_mid(tx, ty - 9, '%s · %s' % (c.get('views', '조회수 1만회'), c.get('date', '1일 전')), 13, 'ui', SUB)
            bottom = ty - 20
        self.hover_card(x, bottom, w, y - bottom, start)
        return bottom

    def link_or_plain(self, title):
        # '[[영상 제목]]': 그 문서가 사이트에 있으면 링크 그대로, 없으면 보일 글만 (빨간 링크 대신 — 피드가 빨갛게 덮이지 않게)
        if title.startswith('[[') and title.endswith(']]') and title[2:-2].split('|')[0] not in self.titles:
            return title[2:-2].split('|')[-1]
        return title

    def shorts_row(self, shorts, x, y, w):
        # 'Shorts' 머리 + 세로(9:16) 카드 한 줄 (5칸) — 제목이 쇼츠 화면 링크
        s = len(self.items)
        self.round(x, y - 24, 20, 24, 5, RED)
        self.play_icon(x + 7, y - 12, 5, ON_DARK)
        self.icon('shorts', x - 2, y - 25, 26, RED, s)
        self.text_mid(x + 32, y - 12, 'Shorts', 20, 'bold', FG)
        y -= 44
        n, gap = 5, 14
        cw = (w - gap * (n - 1)) / n
        ch = cw * 16 / 9
        lowest = y
        for i, c in enumerate(shorts[:n]):
            sx = x + i * (cw + gap)
            start = len(self.items)
            self.fill(sx, y - ch, cw, ch, SURFACE)
            self.image(sx, y - ch, cw, ch, c['image'])
            self.corners(sx, y - ch, cw, ch, 12, BG)
            title = self.link_or_plain(c['title'])
            ty = self.paragraph(title if '[[' in title else '**%s**' % title, sx, y - ch - 10, cw - 16, 15, FG, 22) - 2
            self.text_mid(sx, ty - 9, c.get('views', '조회수 12만회'), 13, 'ui', SUB)
            self.hover_card(sx, ty - 20, cw, y - (ty - 20), start)
            lowest = min(lowest, ty - 20)
        self.line(x, lowest - 16, x + w, lowest - 16, 1, LINE)
        return lowest - 36


    # ── 구독 (kind: subs, S20) ──
    def subs_page(self, doc, top):
        # 왼쪽 안내 바 + 구독 채널 프로필 줄(채널 문서가 있으면 이름이 링크) → '최신순' 머리 → 영상 카드 3열
        side = self.guide(doc, top)
        x0, w = FEED_X, config.SCREEN_W - FEED_X - 24
        y = top - self.HEADER_H - 24
        cx = x0
        for name in SUBSCRIBED:
            start = len(self.items)
            self.circle(cx + 22, y - 76, 76, avatar_color(name))
            self.text_mid(cx + 60 - text_width(name[:1], 26, 'bold') / 2, y - 38, name[:1], 26, 'bold', ON_DARK)
            label = self.guide_link(name, name)
            self.paragraph(label, cx + (120 - min(120, text_width(name, 13))) / 2, y - 88, 120, 13, FG, 20)
            self.hover('card', cx, y - 112, 120, 112, start, r=12, pad=4)
            cx += 140
        self.text_mid(x0 + w - 40, y - 40, '전체', 14, 'bold', self.LINK)
        y -= 140
        self.text_mid(x0, y - 14, doc.get('heading', '최신순'), 20, 'bold', FG)
        self.round(x0 + w - 70, y - 30, 70, 32, 16, SURFACE)
        self.text_mid(x0 + w - 52, y - 14, '관리', 14, 'bold', FG)
        y = self.video_grid(doc.get('videos', []), x0, y - 46, w)
        return self.exit_box(min(y, side) - 10) - 40

    # ── 채널 (kind: channel, S20) ──
    def channel_page(self, doc, top):
        # 왼쪽 안내 바 + 배너(채널 영상 그림의 가로 띠) · 큰 프로필 · 이름 · '@아이디 · 구독자 · 동영상 수' · 소개 · 구독 단추
        # · 탭 줄(지금 탭 밑줄) · 영상 카드 3열
        side = self.guide(doc, top)
        x0, w = FEED_X, config.SCREEN_W - FEED_X - 24
        y = top - self.HEADER_H - 12
        b = doc.get('banner')
        if b:
            bh = 150
            self.fill(x0, y - bh, w, bh, SURFACE)
            u, v = b.get('crop', [0.0, 0.3])[:2]
            self.crop(x0, y - bh, w, bh, b['image'], u, v, 1.0 - u, (1.0 - u) * (bh / w) * 16 / 9)   # 16:9 그림에서 같은 비율의 가로 띠
            self.corners(x0, y - bh, w, bh, 14, BG)
            y -= bh + 20
        name = doc['title']
        self.circle(x0, y - 140, 140, avatar_color(name))
        self.text_mid(x0 + 70 - text_width(name[:1], 52, 'bold') / 2, y - 70, name[:1], 52, 'bold', ON_DARK)
        tx = x0 + 168
        self.text_mid(tx, y - 22, name, 30, 'bold', FG)
        self.text_mid(tx, y - 58, '%s · %s · %s' % (doc.get('handle', '@web'), doc.get('subs', '구독자 1만명'), doc.get('count', '동영상 100개')),
                      14, 'ui', SUB)
        ty = self.paragraph(doc.get('about', ''), tx, y - 72, w - 200, 14, SUB, 22) if doc.get('about') else y - 80
        start = len(self.items)
        self.round(tx, ty - 46, 70, 36, 18, BTN_BG)
        self.text_mid(tx + 18, ty - 28, '구독', 14, 'bold', BTN_FG)
        self.hover('card', tx, ty - 46, 70, 36, start, r=18, pad=2)
        y = min(y - 160, ty - 70)
        cx = x0
        for i, tab in enumerate(CHANNEL_TABS):                            # 탭 줄: 지금 탭(홈)은 굵게 + 밑줄
            tw = text_width(tab, 15, 'bold')
            start = len(self.items)
            self.text_mid(cx, y - 18, tab, 15, 'bold', FG if i == 0 else SUB)
            if i == 0:
                self.fill(cx, y - 40, tw, 3, FG)
            else:
                self.hover('card', cx - 8, y - 34, tw + 16, 32, start, r=8, pad=0)
            cx += tw + 40
        self.line(x0, y - 40, x0 + w, y - 40, 1, LINE)
        y -= 64
        self.text_mid(x0, y - 12, doc.get('section', '동영상'), 20, 'bold', FG)
        y = self.video_grid(doc.get('videos', []), x0, y - 40, w)
        return self.exit_box(min(y, side) - 10) - 40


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

    def short_comments(self, card, x, y, w, h):
        # 쇼츠 댓글 창 (S20): 단추 줄 오른쪽에 둥근 판 — '댓글 N' · 정렬 · × / 댓글(둥근 프로필 · @이름 · 시각 / 글 / 좋아요 · 답글)
        # / 맨 아래 '댓글 추가...' 칸. 댓글 글에 [[링크]]를 쓰면 먹을 수 있음 (다른 쇼츠·영상으로)
        self.round(x, y, w, h, 14, SURFACE)
        top = y + h
        count = card.get('comments', str(len(card['comment_list'])))
        self.text_mid(x + 18, top - 28, '댓글', 17, 'bold', FG)
        self.text_mid(x + 18 + text_width('댓글', 17, 'bold') + 8, top - 28, count, 14, 'ui', SUB)
        self.icon('sort', x + w - 70, top - 38, 20, FG, len(self.items))
        self.line(x + w - 32, top - 20, x + w - 18, top - 34, 2, FG)          # ×
        self.line(x + w - 32, top - 34, x + w - 18, top - 20, 2, FG)
        self.line(x, top - 54, x + w, top - 54, 1, LINE)
        cy = top - 70
        floor = y + 64                                                     # 입력 칸 위까지만 (넘치는 댓글은 안 보임)
        for c in card['comment_list']:
            if cy < floor + 50:
                break
            self.circle(x + 16, cy - 30, 30, avatar_color(c['user']))
            self.text_mid(x + 31 - text_width(c['user'][:1], 12, 'bold') / 2, cy - 15, c['user'][:1], 12, 'bold', ON_DARK)
            nw = self.text_mid(x + 56, cy - 8, '@' + c['user'], 12, 'bold', FG)
            self.text_mid(x + 64 + nw, cy - 8, c.get('time', '1일 전'), 11, 'ui', SUB)
            ty = self.paragraph(c['text'], x + 56, cy - 18, w - 74, 13, FG, 19) - 4
            s = len(self.items)
            self.text_mid(x + 56, ty - 8, '▲', 10, 'ui', SUB)
            self.icon('like', x + 54, ty - 16, 16, SUB, s)
            lw = self.text_mid(x + 76, ty - 8, c.get('likes', '12'), 11, 'ui', SUB)
            self.text_mid(x + 96 + lw, ty - 8, '답글', 11, 'bold', FG)
            cy = ty - 30
        self.line(x, y + 60, x + w, y + 60, 1, LINE)
        self.circle(x + 16, y + 16, 30, (120, 80, 200))
        self.round(x + 56, y + 14, w - 74, 34, 17, BG)
        self.text_mid(x + 72, y + 31, '댓글 추가...', 13, 'ui', SUB)

    def short_card(self, card, x, y, w, h, i, n):
        # 모서리가 둥근 세로 영상(그림) + 아래 글 상자(@채널 · 구독 / 제목 / 해시태그 / ▶ 전체 동영상)
        # + 오른쪽 둥근 단추 줄 + 맨 오른쪽 위·아래 둥근 화살표
        self.fill(x, y, w, h, PLAYER)
        self.image(x, y, w, h, card['image'])
        self.fill(x, y, w, CAPTION_H, (10, 10, 10))
        self.corners(x, y, w, h, 14, BG)
        cx, cw = x + 12, w - 24
        cy = y + CAPTION_H - 8
        self.circle(cx, cy - 22, 22, AVATARS[i % len(AVATARS)])
        nw = self.text_mid(cx + 30, cy - 11, '@' + card.get('channel', 'web'), 13, 'bold', ON_DARK)
        self.round(cx + 40 + nw, cy - 23, 48, 24, 12, ON_DARK)
        self.text_mid(cx + 50 + nw, cy - 11, '구독', 12, 'bold', PLAYER)
        cy = self.paragraph(card['title'], cx, cy - 30, cw, 14, ON_DARK, 20)
        if card.get('tags'):
            cy = self.paragraph(card['tags'], cx, cy - 2, cw, 13, self.LINK, 19)
        if card.get('full'):
            self.paragraph(card['full'], cx, cy - 4, cw, 13, ON_DARK, 19)
        bx = x + w + 18                                       # 오른쪽 단추 줄: 좋아요 · 싫어요 · 댓글 · 공유 · 리믹스
        by = y + 8
        for label, name, count in reversed([('좋아요', 'like', card.get('likes', '1.2만')), ('싫어요', 'dislike', '싫어요'),
                                            ('댓글', 'comment', card.get('comments', '320')),
                                            ('공유', 'share', '공유'), ('리믹스', 'remix', '리믹스')]):
            self.circle(bx, by + 20, 46, SURFACE)
            s = len(self.items)
            self.text_mid(bx + (46 - text_width(label[:1], 14, 'bold')) / 2, by + 43, label[:1], 14, 'bold', FG)
            self.icon(name, bx + 11, by + 31, 24, FG, s)
            self.text_mid(bx + (46 - text_width(count, 11)) / 2, by + 8, count, 11, 'ui', FG)
            by += 70
        if card.get('comment_list'):                          # 댓글 창이 열린 카드: 단추 줄 오른쪽에 (S20)
            self.short_comments(card, bx + 64, y, config.SCREEN_W - 96 - (bx + 64), h)
            return
        ax = config.SCREEN_W - 80                             # 이전·다음 화살표 (꾸밈)
        mid = y + h / 2
        for k, d in enumerate((1, -1)):
            ay = mid + d * 34
            self.circle(ax, ay - 24, 48, SURFACE)
            self.line(ax + 14, ay - d * 6, ax + 24, ay + d * 6, 2, FG if (i > 0 if d > 0 else i < n - 1) else LINE)
            self.line(ax + 24, ay + d * 6, ax + 34, ay - d * 6, 2, FG if (i > 0 if d > 0 else i < n - 1) else LINE)


AVATARS = [(200, 90, 60), (60, 150, 110), (90, 110, 200), (170, 120, 50), (150, 70, 160), (70, 140, 170)]


def avatar_color(name):
    # 채널 이름마다 늘 같은 프로필 색
    return AVATARS[sum(map(ord, name)) % len(AVATARS)]


def played_time(total, k):
    # '12:40'과 재생 비율 k → 지금 재생 위치 글 ('3:48')
    secs = 0
    for part in total.split(':'):                       # '12:40' 또는 '1:02:18' (시:분:초)
        secs = secs * 60 + int(part)
    t = int(secs * k)
    if t >= 3600:
        return '%d:%02d:%02d' % (t // 3600, t // 60 % 60, t % 60)
    return '%d:%02d' % (t // 60, t % 60)


theme.register(sys.modules[__name__], PALETTE)          # 이 파일의 색 이름들 (BG, FG, …)
theme.register(VideoLayout, {
    'dark': {'TEXT': (225, 225, 225), 'LINK': (62, 166, 255), 'VISITED': (170, 150, 220), 'REDLINK': (235, 120, 105), 'ALPHA': 0.6,
             'BG': PALETTE['dark']['BG'], 'HOVER': PALETTE['dark']['SURFACE']},
    'light': {'TEXT': (15, 15, 15), 'LINK': (6, 95, 212), 'VISITED': (110, 70, 170), 'REDLINK': (200, 40, 30), 'ALPHA': 0.85,
              'BG': PALETTE['light']['BG'], 'HOVER': PALETTE['light']['SURFACE']},
})
