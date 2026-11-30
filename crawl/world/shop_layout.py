# 쇼핑몰 레이아웃 — 대형 온라인 쇼핑몰 화면 구성을 레퍼런스로 배치한다 (PRD 10.1, S10-5, S20 다시 짬).
# 이름·로고는 실제 회사가 아닌 가상의 'W·E·B 마켓'. 글 배치·링크·문단·출구는 PageLayout 공통.
# 색은 레퍼런스의 주황·노랑 대신 검정·회색 무채색 (빨강은 할인 표시만). 로고는 그림 심볼 + 글자.
# 다크·화이트 두 모드 (색 이름은 맨 아래 theme.register). 호버(S20): 상품 카드는 이름에 밑줄 + 사진이 밝아짐,
# 단추·칩은 뒤에 회색, 상품 상세의 큰 사진은 크롤러가 올라간 곳을 옆 창에 확대.
# 문서는 두 종류 (data/pages/shop/*.json의 kind):
#
# 검색 결과 (kind: search)
#   title(문서 이름, 예: '검색: 텀블러'), query(검색어), count(결과 수 글), banner?(위 딜 띠 글), chips?([분류, ...])
#   filters: [[제목, [글, ...]], ...]        왼쪽 거르기 칸 (글에 [[링크]] 가능)
#   results: [{name, image, rating, reviews, price, list_price?, badge?, sponsored?, delivery?, soldout?}, ...]
#            name은 표기 글 — 보통 [[상품 제목]] (그 상품 페이지로 가는 링크). 품절(soldout) 상품은 링크 없이 흐리게
#
# 상품 상세 (kind: product)
#   title(상품 이름), brand(표기 글), path([분류, ...] — 맨 위 경로), image
#   rating, reviews, price, list_price?, options?([글, ...]), bought?('지난달 구매 1천 회 이상')
#   bullets: [표기 글, ...]                   '이 상품 정보' 점 목록
#   also_viewed: [{name, image, rating, price}, ...]   관련 상품 카드 (name은 [[상품]])
#   tagline?: 상품 설명 맨 위 큰 문구
#   features?: [{title, text, crop: [u, v, s]}, ...]   특징 카드 3장 (사진은 상품 사진의 일부를 확대 — 왼쪽 위 비율 u, v, 한 변 s)
#   specs?: [[항목, 값], ...]                 제품 사양 표
#   description: [표기 글, ...]               상품 설명 문단
#   review_list: [{user, stars, head, text, date}, ...]  고객 리뷰 (text는 표기 글)
import sys

import config
from ui.draw import text_width
from world import theme
from world.page_layout import PageLayout

# 색 (S20 — 다크·화이트 두 모드, world/theme.py가 모드에 맞는 값으로 바꿔 끼움)
# 검정·회색 무채색 (S20 — 레퍼런스의 주황·노랑 대신 W·E·B 마켓만의 색). 빨강은 할인 표시에만
PALETTE = {
    'dark': {'BG': (16, 16, 18), 'SURFACE': (30, 30, 33), 'FG': (234, 234, 236), 'SUB': (150, 150, 156),
             'LINE': (54, 54, 59), 'EDGE': (92, 92, 98), 'HEAD': (8, 8, 10), 'HEAD2': (32, 32, 36),
             'HEAD_HOVER': (62, 62, 68), 'GREEN': (110, 200, 140), 'SEL': (234, 234, 236), 'INFO': (28, 28, 32),
             'FOOT': (8, 8, 10), 'BTN1': (236, 236, 238), 'BTN1_FG': (16, 16, 18), 'BTN2': (62, 62, 68),
             'BTN2_FG': (240, 240, 242), 'BANNER': (36, 36, 40)},
    'light': {'BG': (255, 255, 255), 'SURFACE': (245, 245, 246), 'FG': (17, 17, 19), 'SUB': (98, 98, 104),
              'LINE': (226, 226, 229), 'EDGE': (168, 168, 174), 'HEAD': (17, 17, 19), 'HEAD2': (44, 44, 48),
              'HEAD_HOVER': (72, 72, 78), 'GREEN': (0, 120, 64), 'SEL': (17, 17, 19), 'INFO': (245, 245, 246),
              'FOOT': (17, 17, 19), 'BTN1': (17, 17, 19), 'BTN1_FG': (255, 255, 255), 'BTN2': (226, 226, 229),
              'BTN2_FG': (17, 17, 19), 'BANNER': (17, 17, 19)},
}
#   BG 바탕 · SURFACE 사진 상자·표 머리 · FG 글·별·리뷰 막대 · SUB 흐린 글 · LINE 구분선 · EDGE 단추 테두리
#   HEAD/HEAD2 검은 머리글·메뉴 줄 · HEAD_HOVER 머리글 위 호버 · GREEN 재고 있음 · SEL 고른 옵션 테두리 · INFO 안내 상자
#   FOOT 바닥글 · BTN1/BTN1_FG 주 단추(장바구니·+·딱지) · BTN2/BTN2_FG 보조 단추(바로 구매) · BANNER 딜 띠
HEAD_FG = (255, 255, 255)    # 머리글 글 (검은 머리글 위라 모드와 상관없이)
DEAL = (214, 32, 52)         # 할인 딱지 · 할인율 (빨강은 여기만)
SEARCH_BTN = (214, 214, 218) # 머리글 검색창의 돋보기 단추
DARK_TXT = (17, 17, 19)      # 밝은 바탕 단추 위 글
LOGO_MARK = 'shop_logo'     # 로고 심볼 assets/images/icons/shop_logo.png (흰 그림, 그릴 때 색을 입힘 — docs/IMAGE_PROMPTS_SHOP_BRAND.md)
MENU = ['모두', '오늘의 딜', '베스트셀러', '신상품', '고객센터', '선물하기', '쿠폰', '판매하기']
CHIPS = ['인기 상품', '오늘의 딜', '새로 나온 것', '주방', '생활', '가전', '반려동물', '사무용품', '캠핑']
SHOP_DEFAULTS = {
    'kind': 'product', 'brand': 'W·E·B 베이직', 'path': ['홈'], 'rating': 4.0, 'reviews': 0, 'price': 10000,
    'options': [], 'bullets': [], 'also_viewed': [], 'description': [], 'review_list': [],
    'features': [], 'specs': [], 'tagline': '',
    'query': '', 'count': '', 'filters': [], 'results': [],
}
OPTION_CROPS = [(0.0, 0.0, 1.0), (0.15, 0.1, 0.7), (0.25, 0.25, 0.5), (0.05, 0.4, 0.55)]   # 옵션 카드·작은 사진 줄 (같은 사진 다른 부분)


def won(n):
    return '{:,}'.format(n)


class ShopLayout(PageLayout):
    BODY_SIZE = 15
    LINE_H = 25
    TEXT = (220, 222, 226)            # (글색·링크색·밝기는 맨 아래 theme.register로 모드마다 바뀜)
    LINK = (90, 170, 240)
    VISITED = (170, 150, 220)
    REDLINK = (235, 120, 105)
    ALPHA = 0.6
    CONTENT_X = 40                    # 화면 폭을 거의 다 씀
    CONTENT_W = config.SCREEN_W - 80
    LINK_UNDERLINE = False
    HEADER_H = 60
    MENU_H = 38

    def build(self, doc):
        doc = dict(SHOP_DEFAULTS, **doc)
        top = self.height
        self.fill(0, 0, config.SCREEN_W, top, BG)
        y = self.header(top, doc)
        if doc['kind'] == 'search':
            y = self.search_page(doc, y)
        else:
            y = self.product_page(doc, y)
        y = self.exit_box(y)
        return self.footer(y)

    # ── 공통: 머리글·바닥글·별점·값·단추 ──
    def logo(self, x, mid):
        # 로고 심볼(그림, 없으면 둥근 네모 안 점 셋) + 'W·E·B 마켓' (가상의 쇼핑몰)
        s = len(self.items)
        self.round(x + 2, mid - 15, 30, 30, 9, HEAD_FG)
        for k in range(3):
            self.round(x + 8 + k * 7, mid - 3, 5, 5, 2.5, HEAD)
        self.icon(LOGO_MARK, x, mid - 17, 34, HEAD_FG, s)   # 그림이 있으면 위 도형 대신
        w = self.text_mid(x + 42, mid + 1, 'W·E·B', 21, 'bold', HEAD_FG)
        self.text_mid(x + 48 + w, mid + 1, '마켓', 15, 'ui', HEAD_FG)
        return x + 48 + w + 70

    def gray_hover(self, x, y, w, h, start, r=4, pad=3, color=None):
        # 단추·메뉴·칩: 크롤러가 올라가면 뒤에 회색 (hover 'card') — 검은 머리글 위에서는 밝은 회색(color)
        self.hover('card', x, y, w, h, start, r=r, pad=pad, color=color)

    def header(self, top, doc):
        # 검은 머리글: 로고 · 배송지 · 검색창(분류 · 글 · 돋보기 단추) · 언어 · 계정 · 주문 · 장바구니 / 아래 메뉴 줄
        h = self.HEADER_H
        mid = top - h / 2
        self.fill(0, top - h, config.SCREEN_W, h, HEAD)
        cx = self.logo(20, mid)
        self.text_mid(cx, mid + 8, '배송처', 11, 'ui', HEAD_FG)
        self.text_mid(cx, mid - 8, '서울 웹동', 13, 'bold', HEAD_FG)
        sx = cx + 90
        sw = config.SCREEN_W - sx - 380
        self.round(sx, mid - 20, sw, 40, 6, (255, 255, 255))
        self.round(sx, mid - 20, 58, 40, 6, (230, 230, 230))
        self.fill(sx + 50, mid - 20, 8, 40, (230, 230, 230))
        self.caret(sx + 12 + self.text_mid(sx + 12, mid, '전체', 12, 'ui', (60, 60, 60)) + 6, mid, (60, 60, 60))
        self.text_mid(sx + 70, mid, doc['query'] or 'W·E·B 마켓 검색', 15, 'ui', DARK_TXT if doc['query'] else (110, 110, 110))
        self.round(sx + sw - 52, mid - 20, 52, 40, 6, SEARCH_BTN)
        self.fill(sx + sw - 52, mid - 20, 8, 40, SEARCH_BTN)
        self.icon('search', sx + sw - 37, mid - 11, 22, DARK_TXT, len(self.items))
        rx = sx + sw + 22
        s = len(self.items)
        w = self.text_mid(rx, mid, 'KO', 13, 'bold', HEAD_FG) + 16
        self.caret(rx + w - 10, mid, HEAD_FG)
        self.gray_hover(rx, mid - 10, w, 20, s, color=HEAD_HOVER)
        rx += w + 22
        for small, big in [('안녕하세요, 로그인', '계정 및 목록'), ('반품', '& 주문')]:
            s = len(self.items)
            self.text_mid(rx, mid + 8, small, 11, 'ui', HEAD_FG)
            bw = self.text_mid(rx, mid - 8, big, 13, 'bold', HEAD_FG)
            if big == '계정 및 목록':
                self.caret(rx + bw + 6, mid - 8, HEAD_FG)
                bw += 16
            bw = max(bw, text_width(small, 11))
            self.gray_hover(rx, mid - 18, bw, 36, s, color=HEAD_HOVER)
            rx += bw + 22
        s = len(self.items)
        self.rect(rx, mid - 10, 26, 18, HEAD_FG)               # 장바구니
        self.text_mid(rx + 9, mid - 1, '0', 12, 'bold', HEAD_FG)
        self.text_mid(rx + 30, mid - 4, '장바구니', 13, 'bold', HEAD_FG)
        self.gray_hover(rx, mid - 14, 92, 28, s, color=HEAD_HOVER)
        # 메뉴 줄
        y = top - h
        m = self.MENU_H
        self.fill(0, y - m, config.SCREEN_W, m, HEAD2)
        cx = 20
        for i, item in enumerate(MENU):
            s = len(self.items)
            x0 = cx
            if i == 0:
                self.icon('menu', cx, y - m / 2 - 10, 20, HEAD_FG, len(self.items))
                cx += 26
            cx += self.text_mid(cx, y - m / 2, item, 14, 'bold' if i == 0 else 'ui', HEAD_FG)
            self.gray_hover(x0, y - m + 6, cx - x0, m - 12, s, r=2, pad=6, color=HEAD_HOVER)
            cx += 26
        return y - m

    def stars(self, x, mid, rating, size=15):
        # 별 다섯 개: 점수만큼(반올림) 주황 ★, 나머지는 ☆. 별 줄 폭을 돌려준다
        full = int(rating + 0.5)
        cx = x
        for i in range(5):
            cx += self.text_mid(cx, mid, '★' if i < full else '☆', size, 'ui', FG if i < full else SUB) + 1
        return cx - x

    def rating_line(self, x, mid, rating, reviews, size=13):
        # '4.6 ★★★★☆ (1.2만)' 줄
        w = self.text_mid(x, mid, '%.1f' % rating, size, 'ui', FG) + 4
        w += self.stars(x + w, mid, rating, size) + 4
        w += self.text_mid(x + w, mid, '(%s)' % '{:,}'.format(reviews), size, 'ui', self.LINK)
        return w

    def price_tag(self, x, mid, price, big=22):
        # '원' 작게 + 큰 가격. 폭을 돌려준다
        w = self.text_mid(x, mid + big * 0.2, '₩', int(big * 0.5), 'ui', FG)
        return w + self.text_mid(x + w + 1, mid, won(price), big, 'ui', FG) + 1

    def strike(self, x, mid, label, price, size=12):
        # '일반: ₩25,000' 취소선
        w = self.text_mid(x, mid, label, size, 'ui', SUB)
        pw = self.text_mid(x + w, mid, '₩' + won(price), size, 'ui', SUB)
        self.line(x + w, mid, x + w + pw, mid, 1, SUB)
        return w + pw

    def deal_badge(self, x, mid, price, list_price, size=13):
        # 빨간 'N% 할인' 딱지 + 'W·E·B 딜' 글
        off = round(100 * (1 - price / list_price))
        label = '%d%% 할인' % off
        bw = text_width(label, size, 'bold') + 14
        self.round(x, mid - size + 2, bw, size * 2 - 4, 3, DEAL)
        self.text_mid(x + 7, mid, label, size, 'bold', (255, 255, 255))
        self.text_mid(x + bw + 8, mid, 'W·E·B 딜', size, 'bold', DEAL)

    def pill(self, x, y, w, h, label, bg, fg, size=14, edge=None):
        # 알약 단추 (장바구니·구매·구매 옵션) — 크롤러가 올라가면 조금 진해짐
        s = len(self.items)
        if edge:
            self.round(x, y, w, h, h / 2, edge)
            self.round(x + 1, y + 1, w - 2, h - 2, h / 2 - 1, bg)
        else:
            self.round(x, y, w, h, h / 2, bg)
        self.text_mid(x + (w - text_width(label, size)) / 2, y + h / 2, label, size, 'ui', fg)
        self.gray_hover(x, y, w, h, s, r=h / 2, pad=2)

    def arrow_button(self, x, mid, d):
        # 둥근 ‹ › 단추 (칩 줄 · 관련 상품 줄 양끝)
        self.round(x, mid - 22, 44, 44, 10, EDGE)
        self.round(x + 1, mid - 21, 42, 42, 9, BG)
        tip, back = (x + 18, x + 26) if d < 0 else (x + 26, x + 18)   # ‹ 는 뾰족한 끝이 왼쪽
        self.line(back, mid + 8, tip, mid, 2, FG)
        self.line(tip, mid, back, mid - 8, 2, FG)

    def caret(self, x, mid, color):
        # 작은 아래 꺾쇠 (펼침 표시 — 글꼴에 ▾가 없어 선 두 개로)
        self.line(x, mid + 3, x + 4, mid - 2, 1, color)
        self.line(x + 4, mid - 2, x + 8, mid + 3, 1, color)

    def heading(self, x, y, text, size=20):
        self.text_mid(x, y - size * 0.7, text, size, 'bold', FG)
        return y - size * 1.4 - 12

    def rule(self, y):
        self.line(self.left, y, self.right, y, 1, LINE)
        return y - 26

    # ── 검색 결과 ──
    def search_page(self, doc, y):
        # 딜 띠 → 분류 칩 줄 → 왼쪽 거르기 칸 + 오른쪽 상품 카드 격자 (4칸)
        y -= 12
        bh = 96
        self.round(self.left - 28, y - bh, self.right - self.left + 56, bh, 10, BANNER)
        label = doc.get('banner') or '오늘의 딜: %s' % doc['query']
        self.text_mid((config.SCREEN_W - text_width(label, 34, 'bold')) / 2, y - bh / 2, label, 34, 'bold', (255, 255, 255))
        y -= bh + 26
        # 칩 줄
        mid = y - 24
        self.arrow_button(self.left, mid, -1)
        cx = self.left + 56
        for chip in doc.get('chips') or CHIPS:
            cw = text_width(chip, 15) + 30
            if cx + cw > self.right - 56:
                break
            s = len(self.items)
            self.round(cx, mid - 24, cw, 48, 8, EDGE)
            self.round(cx + 1, mid - 23, cw - 2, 46, 7, BG)
            self.text_mid(cx + 15, mid, chip, 15, 'ui', FG)
            self.gray_hover(cx, mid - 24, cw, 48, s, r=8, pad=0)
            cx += cw + 8
        self.arrow_button(self.right - 44, mid, 1)
        y -= 76
        self.text_mid(self.left, y - 8, '%s 결과: ' % doc['count'], 13, 'ui', SUB)
        self.text_mid(self.left + text_width('%s 결과: ' % doc['count'], 13), y - 8, '"%s"' % doc['query'], 13, 'bold', FG)
        y -= 36
        # 왼쪽 거르기 칸: 머리 + 동그라미(첫 묶음) 또는 네모 칸 + 글
        fx, fw = self.left, 200
        fy = y
        for g, (title, items) in enumerate(doc['filters']):
            fy = self.paragraph('**' + title + '**', fx, fy, fw, 16, FG, 26) - 6
            for k, item in enumerate(items):
                if g == 0:
                    self.round(fx, fy - 20, 18, 18, 9, EDGE)
                    self.round(fx + 2, fy - 18, 14, 14, 7, BG)
                    if k == 0:
                        self.round(fx + 5, fy - 15, 8, 8, 4, SEL)
                else:
                    self.round(fx, fy - 20, 17, 17, 3, EDGE)
                    self.round(fx + 1, fy - 19, 15, 15, 2, BG)
                fy = self.paragraph(item, fx + 28, fy - 1, fw - 28, 15, self.TEXT, 30)
            fy -= 22
        # 상품 카드
        gx = self.left + fw + 30
        cols, gap = 4, 22
        cw = (self.right - gx - gap * (cols - 1)) / cols
        row_top = y
        row_bottom = y
        for i, r in enumerate(doc['results']):
            col = i % cols
            if col == 0 and i > 0:
                row_top = row_bottom - 34
            if col == 0:
                row_bottom = row_top
            bottom = self.result_card(r, gx + col * (cw + gap), row_top, cw)
            row_bottom = min(row_bottom, bottom)
        y = min(fy, row_bottom if doc['results'] else y)
        return y - 30

    def result_card(self, r, x, y, w):
        # 상품 카드: 둥근 회색 사진 상자(+ 노란 + 단추) → 할인 딱지 → 가격 · 일반 가격 → 이름(두 줄) → 별점 → 배송
        # 크롤러가 올라가면 이름에 밑줄 + 사진이 조금 밝아짐 (hover 'link')
        if not r.get('soldout'):
            self.reco_items.append(r)                         # 추천 상품 카드 후보
        top = y
        self.round(x, y - w, w, w, 8, SURFACE)
        self.image(x + 14, y - w + 14, w - 28, w - 28, r['image'])
        if r.get('badge'):
            bw = text_width(r['badge'], 11, 'bold') + 14
            self.round(x + 6, y - 28, bw, 22, 4, BTN1)
            self.text_mid(x + 13, y - 17, r['badge'], 11, 'bold', BTN1_FG)
        if not r.get('soldout'):
            self.round(x + w - 46, y - w + 8, 38, 38, 19, BTN1)       # + 단추
            self.fill(x + w - 36, y - w + 26, 18, 2, BTN1_FG)
            self.fill(x + w - 28, y - w + 18, 2, 18, BTN1_FG)
        y -= w + 12
        if r.get('list_price') and not r.get('soldout'):
            self.deal_badge(x, y - 12, r['price'], r['list_price'], 12)
            y -= 34
        if r.get('sponsored'):
            self.text_mid(x, y - 7, '스폰서', 11, 'ui', SUB)
            y -= 20
        pw = self.price_tag(x, y - 11, r['price'], 20)
        if r.get('list_price'):
            self.strike(x + pw + 8, y - 11, '일반: ', r['list_price'], 11)
        y -= 32
        start = len(self.items)
        y = self.paragraph(r['name'], x, y, w, 15, SUB if r.get('soldout') else FG, 22) - 4
        lines = self.underlines(start, self.LINK)
        self.rating_line(x, y - 9, r['rating'], r['reviews'], 13)
        if r['rating'] <= 3.0:
            self.review_spots.append((x + 30, y - 9))         # 별점 낮은 상품 — 별을 던지는 자리
        y -= 26
        if r.get('soldout'):
            self.text_mid(x, y - 7, '일시 품절', 13, 'bold', DEAL)
        else:
            self.text_mid(x, y - 7, r.get('delivery', '무료 배송 내일 도착 보장'), 12, 'ui', SUB)
        y -= 18
        self.hover('link', x, y, w, top - y, len(self.items), lines, shine=(x, top - w, w, w))
        return y

    # ── 상품 상세 ──
    def product_page(self, doc, y):
        # 경로 → [작은 사진 줄 · 큰 사진(확대) | 이름·가격·옵션·상품 정보 | 구매 상자] → 관련 상품 → 상품 설명 → 고객 리뷰
        y -= 16
        cx = self.left
        for k, p in enumerate(doc['path']):
            if k:
                cx += self.text_mid(cx, y - 8, '  ›  ', 12, 'ui', SUB)
            w = self.text_mid(cx, y - 8, p, 12, 'ui', SUB)
            if k == len(doc['path']) - 1:
                self.line(cx, y - 16, cx + w, y - 16, 1, SUB)
            cx += w
        y -= 40
        top = y
        # 왼쪽: 작은 사진 줄 (같은 사진의 다른 부분) + 큰 사진
        tx, ix, isz = self.left, self.left + 70, 430
        for k, (u, v, s) in enumerate(OPTION_CROPS + [(0.3, 0.05, 0.45)]):
            ty = y - k * 64 - 56
            self.round(tx, ty, 56, 56, 9, SEL if k == 0 else EDGE)
            self.round(tx + 2, ty + 2, 52, 52, 7, BG)
            self.crop(tx + 6, ty + 6, 44, 44, doc['image'], u, v, s)
        self.round(tx + 3, y - 5 * 64 - 54, 50, 50, 25, (60, 60, 60))   # 동영상 동그라미
        self.icon('play', tx + 16, y - 5 * 64 - 41, 24, (255, 255, 255), len(self.items))
        self.text_mid(tx + 4, y - 5 * 64 - 66, '1 동영상', 11, 'ui', SUB)
        self.image(ix, y - isz, isz, isz, doc['image'])
        self.icon('share', ix + isz - 34, y - 34, 26, FG, len(self.items))
        left_bottom = y - isz - 20
        # 가운데: 이름 · 스토어 · 별점 · 초이스 · 구매 수 · 딜 · 가격 · 옵션 · 이 상품 정보
        cx, cw = ix + isz + 34, 400
        self.zoom(ix, y - isz, isz, isz, doc['image'], (cx, y - isz - 40, isz + 40, isz + 40))   # 확대 창: 정사각형, 가운데 칸 위에
        cy = self.paragraph(doc['title'], cx, y, cw, 24, FG, 34) - 2
        cy = self.paragraph(doc['brand'], cx, cy, cw, 14, self.TEXT, 22) - 4
        self.rating_line(cx, cy - 10, doc['rating'], doc['reviews'], 14)
        cy -= 30
        self.round(cx, cy - 22, text_width('W·E·B 초이스', 13, 'bold') + 16, 24, 4, BTN1)
        self.text_mid(cx + 8, cy - 10, 'W·E·B 초이스', 13, 'bold', BTN1_FG)
        cy -= 36
        self.text_mid(cx, cy - 8, doc.get('bought', '지난달 구매 1천 회 이상'), 13, 'bold', FG)
        cy -= 26
        self.line(cx, cy, cx + cw, cy, 1, LINE)
        cy -= 18
        if doc.get('list_price'):
            dw = text_width('W·E·B 딜', 14, 'bold') + 20
            self.round(cx, cy - 30, dw, 30, 4, DEAL)
            self.text_mid(cx + 10, cy - 15, 'W·E·B 딜', 14, 'bold', (255, 255, 255))
            cy -= 46
            off = round(100 * (1 - doc['price'] / doc['list_price']))
            w = self.text_mid(cx, cy - 16, '-%d%%' % off, 28, 'ui', DEAL) + 12
            self.price_tag(cx + w, cy - 16, doc['price'], 30)
            cy -= 44
            self.strike(cx, cy - 6, '일반 가격: ', doc['list_price'], 13)
            cy -= 28
        else:
            self.price_tag(cx, cy - 16, doc['price'], 30)
            cy -= 44
        if doc['options']:
            self.text_mid(cx, cy - 8, '색상: ', 14, 'ui', FG)
            self.text_mid(cx + text_width('색상: ', 14), cy - 8, doc['options'][0], 14, 'bold', FG)
            cy -= 24
            ox = cx
            for k, opt in enumerate(doc['options'][:4]):           # 옵션 카드: 사진(다른 부분) + 이름 + 값
                s = len(self.items)
                self.round(ox, cy - 120, 92, 120, 8, SEL if k == 0 else EDGE)
                self.round(ox + (2 if k == 0 else 1), cy - 120 + (2 if k == 0 else 1), 92 - (4 if k == 0 else 2),
                           120 - (4 if k == 0 else 2), 7, BG)
                u, v, sz = OPTION_CROPS[k % len(OPTION_CROPS)]
                self.crop(ox + 10, cy - 78, 72, 70, doc['image'], u, v, sz)
                self.text_mid(ox + 8, cy - 92, opt, 12, 'ui', FG)
                self.text_mid(ox + 8, cy - 110, '₩' + won(doc['price'] + k * 2000), 11, 'ui', SUB)
                if k:
                    self.gray_hover(ox, cy - 120, 92, 120, s, r=8, pad=0)
                ox += 100
            cy -= 138
        self.line(cx, cy, cx + cw, cy, 1, LINE)
        cy = self.heading(cx, cy - 14, '이 상품 정보', 16)
        for b in doc['bullets']:
            self.text_mid(cx, cy - 12, '•', 15, 'bold', FG)
            cy = self.body_paragraph(b, cx + 16, cy, cw - 16) - 6
        # 오른쪽: 둥근 구매 상자
        bx = cx + cw + 26
        bw = self.right - bx
        by = y
        bh = 430
        self.round(bx, by - bh, bw, bh, 8, LINE)
        self.round(bx + 1, by - bh + 1, bw - 2, bh - 2, 7, BG)
        px, pw = bx + 18, bw - 36
        self.price_tag(px, by - 34, doc['price'], 26)
        py = self.paragraph('무료 배송 **내일(화) 도착** 보장. 오늘 밤 11시 안에 주문하면', px, by - 62, pw, 13, FG, 21)
        py = self.paragraph('주문 기한: 4시간 55분', px, py - 4, pw, 13, FG, 21)
        self.text_mid(px, py - 30, '재고 있음', 18, 'ui', GREEN)
        py -= 62
        self.round(px, py - 34, pw, 34, 8, EDGE)
        self.round(px + 1, py - 33, pw - 2, 32, 7, SURFACE)
        self.text_mid(px + 14, py - 17, '수량: 1', 13, 'ui', FG)
        self.caret(px + pw - 24, py - 17, FG)
        py -= 50
        self.pill(px, py - 38, pw, 38, '장바구니에 담기', BTN1, BTN1_FG)
        py -= 48
        self.pill(px, py - 38, pw, 38, '바로 구매', BTN2, BTN2_FG)
        py -= 60
        for label, value in [('배송', 'W·E·B 마켓'), ('판매', 'W·E·B 베이직'), ('반품', '30일 안에 무료 반품')]:
            self.text_mid(px, py - 8, label, 12, 'ui', SUB)
            py = self.paragraph(value, px + 54, py, pw - 54, 12, FG, 19) - 6
        y = min(left_bottom, cy, by - bh) - 30
        y = self.rule(y)
        y = self.also_viewed(doc, y)
        y = self.description(doc, y)
        return self.reviews(doc, y)

    def also_viewed(self, doc, y):
        # 이 상품과 관련된 상품: 양끝 ‹ › 단추 + 카드 5장 한 줄 (사진 · 이름 링크 · 별점 · 가격)
        if not doc['also_viewed']:
            return y
        self.text_mid(self.right - text_width('페이지 1 / 3', 13), y - 14, '페이지 1 / 3', 13, 'ui', FG)
        y = self.heading(self.left, y, '이 상품과 관련된 상품')
        cols, gap = 5, 24
        inner_l, inner_r = self.left + 60, self.right - 60
        cw = (inner_r - inner_l - gap * (cols - 1)) / cols
        lowest = y
        for i, card in enumerate(doc['also_viewed'][:cols]):
            x = inner_l + i * (cw + gap)
            self.reco_items.append(card)
            size = cw * 0.85
            self.image(x + (cw - size) / 2, y - size, size, size, card['image'])
            start = len(self.items)
            cy = self.paragraph(card['name'], x, y - size - 10, cw, 14, FG, 21) - 2
            lines = self.underlines(start, self.LINK)
            self.stars(x, cy - 8, card.get('rating', 4), 13)
            self.price_tag(x, cy - 32, card['price'], 18)
            bottom = cy - 46
            self.hover('link', x, bottom, cw, y - bottom, len(self.items), lines,
                       shine=(x + (cw - size) / 2, y - size, size, size))
            lowest = min(lowest, bottom)
        mid = y - cw * 0.42
        self.arrow_button(self.left, mid, -1)
        self.arrow_button(self.right - 44, mid, 1)
        return self.rule(lowest - 14)

    def description(self, doc, y):
        # 상품 설명: 큰 문구 → 특징 카드 3장(사진은 상품 사진 일부 확대 · 굵은 제목 · 글) → 설명 문단 → 제품 사양 표
        if not (doc['description'] or doc['features'] or doc['specs']):
            return y
        y = self.heading(self.left, y, '상품 설명')
        if doc['tagline']:
            y -= 10
            y = self.paragraph('**' + doc['tagline'] + '**', 200, y, config.SCREEN_W - 400, 28, FG, 40) - 26
        if doc['features']:
            fx0, fw = 200, (config.SCREEN_W - 400 - 2 * 36) / 3
            lowest = y
            for i, f in enumerate(doc['features'][:3]):
                fx = fx0 + i * (fw + 36)
                u, v, s = f.get('crop', (0.2, 0.2, 0.6))
                self.fill(fx, y - fw, fw, fw, SURFACE)
                self.crop(fx, y - fw, fw, fw, doc['image'], u, v, s)
                fy = self.paragraph('**' + f['title'] + '**', fx, y - fw - 16, fw, 16, FG, 24) - 4
                fy = self.paragraph(f['text'], fx, fy, fw, 14, FG, 22)
                lowest = min(lowest, fy)
            y = lowest - 30
        for p in doc['description']:
            y = self.body_paragraph(p, 200, y, config.SCREEN_W - 400) - 14
        if doc['specs']:
            y = self.heading(self.left, y - 10, '제품 사양')
            lw, rh = 260, 40
            for k, (label, value) in enumerate(doc['specs']):
                self.fill(self.left, y - rh, lw, rh, SURFACE)
                self.line(self.left, y - rh, self.right, y - rh, 1, LINE)
                self.text_mid(self.left + 16, y - rh / 2, label, 14, 'bold', FG)
                self.text_mid(self.left + lw + 20, y - rh / 2, value, 14, 'ui', FG)
                y -= rh
            self.line(self.left, y + rh * len(doc['specs']), self.right, y + rh * len(doc['specs']), 1, LINE)
            y -= 20
        return self.rule(y - 6)

    def reviews(self, doc, y):
        # 고객 리뷰: 왼쪽 별점 요약(주황 막대) + 오른쪽 안내 상자 · 리뷰 목록
        y = self.heading(self.left, y, '고객 리뷰', 24)
        x = self.left
        sw = self.stars(x, y - 10, doc['rating'], 20)
        self.text_mid(x + sw + 10, y - 10, '5개 중 %.1f개' % doc['rating'], 17, 'ui', FG)
        self.text_mid(x, y - 40, '전체 평가 {:,}개'.format(doc['reviews']), 13, 'ui', SUB)
        shares = review_shares(doc['rating'])
        for k, share in enumerate(shares):                   # 별 5개 ~ 1개 막대
            my = y - 78 - k * 42
            self.text_mid(x, my, '별 %d개' % (5 - k), 14, 'ui', self.LINK)
            self.round(x + 62, my - 12, 236, 24, 5, EDGE)
            self.round(x + 63, my - 11, 234, 22, 4, BG)
            if share > 0.02:
                self.round(x + 63, my - 11, 234 * share, 22, 4, FG)
            self.text_mid(x + 310, my, '%d%%' % round(share * 100), 14, 'ui', self.LINK)
        left_bottom = y - 78 - 5 * 42
        rx, rw = self.left + 400, 760
        self.round(rx, y - 60, rw, 60, 8, SEL)                # 안내 상자: 파란 테두리 + 왼쪽 굵은 띠
        self.round(rx + 2, y - 58, rw - 4, 56, 6, INFO)
        self.fill(rx, y - 60, 8, 60, SEL)
        self.round(rx + 26, y - 40, 20, 20, 10, SEL)
        self.text_mid(rx + 33, y - 30, 'i', 13, 'bold', (255, 255, 255))
        self.paragraph('[[!로그인]] 하면 모든 고객 리뷰를 볼 수 있습니다. 아래는 최근 리뷰입니다.', rx + 58, y - 18, rw - 80, 14, FG, 22)
        y -= 90
        for r in doc['review_list']:
            self.round(rx, y - 30, 30, 30, 15, EDGE)          # 프로필 동그라미
            self.text_mid(rx + 40, y - 15, r['user'], 14, 'ui', FG)
            y -= 42
            sw = self.stars(rx, y - 9, r['stars'], 14)
            self.text_mid(rx + sw + 8, y - 9, r['head'], 14, 'bold', FG)
            if r['stars'] <= 2:
                self.review_spots.append((rx + 20, y - 9))    # 화난 리뷰 — 별을 던지는 자리
            y -= 24
            self.text_mid(rx, y - 8, '%s 대한민국에서 작성' % r.get('date', '2026년 11월 3일'), 12, 'ui', SUB)
            self.text_mid(rx, y - 28, '구매 확인', 12, 'bold', GREEN)
            y -= 44
            y = self.body_paragraph(r['text'], rx, y, rw) - 8
            s = len(self.items)
            self.round(rx, y - 30, 96, 30, 15, EDGE)
            self.round(rx + 1, y - 29, 94, 28, 14, BG)
            self.text_mid(rx + 20, y - 15, '도움이 됨', 12, 'ui', FG)
            self.gray_hover(rx, y - 30, 96, 30, s, r=15, pad=0)
            y -= 58
        return min(y, left_bottom) - 10

    def footer(self, y):
        # '맨 위로' 띠 + 짙은 바닥글 (가상 쇼핑몰 안내)
        top = y - 10
        self.fill(0, top - 44, config.SCREEN_W, 44, HEAD2)
        s = len(self.items)
        tw = text_width('맨 위로', 13)
        self.text_mid((config.SCREEN_W - tw) / 2, top - 22, '맨 위로', 13, 'ui', (255, 255, 255))
        self.gray_hover((config.SCREEN_W - tw) / 2, top - 32, tw, 20, s)
        top -= 44
        h = 130
        self.fill(0, 0, config.SCREEN_W, top, FOOT)                  # 페이지 맨 아래까지
        cx = 120
        for name in ['회사 소개', '판매자 되기', '고객센터', '배송 안내', '반품 및 교환', '이용 약관']:
            s = len(self.items)
            w = self.text_mid(cx, top - 40, name, 13, 'ui', (230, 230, 230))
            self.gray_hover(cx, top - 50, w, 20, s)
            cx += w + 34
        self.text_mid(120, top - 90, '© 2026 W·E·B 마켓. 이 사이트는 CRAWL.EXE 속 가상의 쇼핑몰이며 실제 회사가 아닙니다.', 12, 'ui',
                      (170, 175, 182))
        return top - h


def review_shares(rating):
    # 평균 점수로 5점~1점 비율을 그럴듯하게 (높을수록 5점이 많음). 합이 1
    raw = [max(0.02, 1 - abs(star - rating) / 2.2) ** 2 for star in (5, 4, 3, 2, 1)]
    total = sum(raw)
    return [v / total for v in raw]


theme.register(sys.modules[__name__], PALETTE)          # 이 파일의 색 이름들 (BG, FG, …)
theme.register(ShopLayout, {
    'dark': {'TEXT': (220, 222, 226), 'LINK': (90, 170, 240), 'VISITED': (170, 150, 220), 'REDLINK': (235, 120, 105),
             'ALPHA': 0.6, 'BG': PALETTE['dark']['BG'], 'HOVER': (52, 55, 60)},
    'light': {'TEXT': (15, 17, 17), 'LINK': (0, 102, 192), 'VISITED': (110, 70, 170), 'REDLINK': (200, 40, 30),
              'ALPHA': 0.85, 'BG': PALETTE['light']['BG'], 'HOVER': (234, 236, 236)},
})
