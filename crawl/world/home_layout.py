# 홈 레이아웃 (S19) — crawl://home. 버튼 상자 대신 '먹을 수 있는 페이지 한 장'.
# 왼쪽 칸: (블록 글자 로고 자리) · 한 줄 소개 · 본문 — 글 속 파란 링크가 곧 메뉴 · 작은 안내 · 최고 기록
# 오른쪽: 사이트 창 더미 (둘 다 world/home_deco.py가 그때그때 그림 — 여기서는 자리만 비워 둠)
# 링크를 밟아 먹고 그 껍데기를 갉으면 그 일을 한다 (play_mode: 대상이 '@'로 시작하면 문서 대신 할 일).
#
# 문서 (play_mode.open_home이 만듦): lines [표기 글, ...] 본문 줄 · hint 작은 안내 · best 최고 기록 줄
import sys

import config
from world import theme
from world.page_layout import PageLayout

SUBTLE = (130, 138, 150)     # (화면 모드에 따라 바뀜 — 맨 아래 theme.register)


def title_height():
    # 블록 글자 로고가 차지하는 높이 (CRAWL 7칸 + 사이 10 + .EXE 7칸)
    return 7 * (config.HOME_BLOCK + config.HOME_BLOCK_GAP) + 10 + 7 * (config.HOME_EXE_BLOCK + config.HOME_BLOCK_GAP)


class HomeLayout(PageLayout):
    BODY_SIZE = 23
    LINE_H = 37
    TEXT = (210, 214, 222)
    LINK = (110, 190, 255)
    VISITED = (170, 150, 220)
    ALPHA = 1.0
    CONTENT_X = config.HOME_LEFT
    CONTENT_W = config.HOME_LEFT_W

    def plain_size(self, size):
        # 메뉴 문장: 하얀 보통 글은 작게, 파란 링크(메뉴)는 크게
        return config.HOME_PLAIN_SIZE if size == self.BODY_SIZE else size

    def build(self, doc):
        y = self.height - config.HOME_TITLE_TOP - title_height()
        self.text(self.left, y - 34, '웹페이지 위를 기어 다니며 링크를 먹고 사는 것', 15, 'ui', SUBTLE)
        if doc.get('best'):
            self.text(self.left, y - 58, doc['best'], 14, 'bold', config.COLOR_GOLD)   # 최고 기록: 소개 바로 아래
        y -= 96
        for line in doc.get('lines', []):                       # 본문: 문장 속 파란 링크가 메뉴
            y = self.paragraph(line, self.left, y, self.CONTENT_W) - config.HOME_MENU_GAP
        y -= 16 - config.HOME_MENU_GAP
        y = self.paragraph(doc.get('hint', ''), self.left, y, self.CONTENT_W, 13, SUBTLE, 22)
        self.exit_box(y - 10)
        return self.height - (config.SCREEN_H - config.HUD_BAR_H - config.PAGE_BOTTOM_PAD)   # 한 화면


theme.register(sys.modules[__name__], {'dark': {'SUBTLE': (130, 138, 150)}, 'light': {'SUBTLE': (95, 99, 104)}})
theme.register(HomeLayout, {
    'dark': {'TEXT': (210, 214, 222), 'LINK': (110, 190, 255), 'VISITED': (170, 150, 220)},
    'light': {'TEXT': (60, 64, 72), 'LINK': (26, 115, 232), 'VISITED': (121, 90, 180)},
})
