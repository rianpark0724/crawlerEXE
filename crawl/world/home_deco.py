# 홈 화면 꾸밈 (S19) — 페이지 위에 그때그때 그리는 두 가지 (페이지 글줄과 달리 움직임):
#  HomeTitle  왼쪽 위 'CRAWL .EXE' 블록 글자. 발로 디디면 블록이 갉아 먹혀 부스러기가 튀고, 몇 초 뒤 다시 자람.
#             빛줄기가 글자 위를 천천히 지나감
#  SiteStack  오른쪽, 이번 판에 지나갈 사이트들의 실제 첫 페이지를 띄운 창 더미. 맨 앞 창은 천천히 스크롤되고
#             몇 초마다 맨 앞 창이 빠지고 다음 사이트가 앞으로 옴. 뒤쪽 창의 제목줄을 디디면 그 사이트가 앞으로
import math
import random
import sys

import config
from world import theme
from ui.draw import (fill_rect, draw_rect, draw_static_text, text_width, new_canvas, render_into, copy_texture,
                     draw_line, fill_circle)

ORANGE = (255, 150, 40)
ORANGE_TOP = (255, 196, 120)
ORANGE_DIM = (120, 64, 18)
BLUE = (110, 190, 255)
BLUE_TOP = (190, 228, 255)
BLUE_DIM = (40, 70, 100)


def mix(c, k):
    # 홈 바탕색(COLOR_BG)에 검정을 k만큼 섞은 색 — 그림자를 반투명 대신 불투명으로 (웹에서 반투명은 비쌈)
    return tuple(int(v * (1 - k)) for v in c)


SHADOW_LOGO = mix(config.COLOR_BG, 0.35)
SHADOW_WIN = mix(config.COLOR_BG, 0.4)
# 사이트 창 더미의 창틀 색 (화면 모드에 따라 바뀜 — 맨 아래 theme.register)
WIN_BAR, WIN_BAR_BACK = (34, 37, 46), (26, 28, 35)     # 제목줄 (맨 앞 창 / 뒤 창)
WIN_LABEL, WIN_URL, WIN_EDGE = (190, 196, 206), (120, 128, 140), (70, 76, 90)
# 5×7 블록 글꼴 (로고 글자만) — 줄마다 '#'이 블록
GLYPHS = {
    'C': ['.####', '#....', '#....', '#....', '#....', '#....', '.####'],
    'R': ['####.', '#...#', '#...#', '####.', '#.#..', '#..#.', '#...#'],
    'A': ['.###.', '#...#', '#...#', '#####', '#...#', '#...#', '#...#'],
    'W': ['#...#', '#...#', '#...#', '#.#.#', '#.#.#', '#.#.#', '.#.#.'],
    'L': ['#....', '#....', '#....', '#....', '#....', '#....', '#####'],
    '.': ['.....', '.....', '.....', '.....', '.....', '##...', '##...'],
    'E': ['#####', '#....', '#....', '####.', '#....', '#....', '#####'],
    'X': ['#...#', '#...#', '.#.#.', '..#..', '.#.#.', '#...#', '#...#'],
}


def glyph_blocks(word, x0, top, size, gap):
    # 글자들을 블록 (x, y) 목록으로 — 글자 사이 한 칸
    cell = size + gap
    out = []
    for i, ch in enumerate(word):
        for r, row in enumerate(GLYPHS[ch]):
            for c, on in enumerate(row):
                if on == '#':
                    out.append((x0 + (i * 6 + c) * cell, top - (r + 1) * cell))
    return out


def word_width(word, size, gap):
    return len(word) * 6 * (size + gap) - (size + gap)


class HomeTitle:
    def __init__(self, page_top):
        rng = random.Random(4)
        self.blocks = []                 # {x, y, s 크기, color, top 윗면색, dim, gone 남은 자람 시간(0이면 멀쩡), grow 자라는 중 0~1, kick 흔들림}
        top = page_top - config.HOME_TITLE_TOP
        b, g = config.HOME_BLOCK, config.HOME_BLOCK_GAP
        for x, y in glyph_blocks('CRAWL', config.HOME_LEFT, top, b, g):
            self.blocks.append(self.block(x, y, b, ORANGE, ORANGE_TOP, ORANGE_DIM, rng))
        eb = config.HOME_EXE_BLOCK
        ex = config.HOME_LEFT + word_width('CRAWL', b, g) - word_width('.EXE', eb, g)    # '.EXE'는 오른쪽 끝을 맞춰 아래 줄에
        etop = top - 7 * (b + g) - 10
        for x, y in glyph_blocks('.EXE', ex, etop, eb, g):
            self.blocks.append(self.block(x, y, eb, BLUE, BLUE_TOP, BLUE_DIM, rng))
        self.left, self.right = config.HOME_LEFT, config.HOME_LEFT + word_width('CRAWL', b, g)
        self.bottom = etop - 7 * (eb + g)        # 블록 글자 맨 아래 (이 아래로 본문)
        self.crumbs = []                         # 부스러기 [x, y, vx, vy, 남은 시간, 색]
        self.t = 0.0

    def block(self, x, y, s, color, top, dim, rng):
        gone = rng.uniform(*config.HOME_REGROW) if rng.random() < config.HOME_BITTEN else 0.0   # 처음부터 몇 개는 먹힌 채로
        return {'x': x, 'y': y, 's': s, 'color': color, 'top': top, 'dim': dim, 'gone': gone, 'grow': 1.0, 'kick': 0.0}

    def step(self, fx, fy):
        # 발이 디딘 자리 (fx, fy): 그 블록을 갉아 먹고 부스러기를 튀김, 둘레 블록은 흔들림. 먹었으면 True
        hit = None
        for k in self.blocks:
            pad = 3
            if k['gone'] <= 0 and k['x'] - pad <= fx <= k['x'] + k['s'] + pad and k['y'] - pad <= fy <= k['y'] + k['s'] + pad:
                hit = k
                break
        if hit is None:
            return False
        hit['gone'] = random.uniform(*config.HOME_REGROW)
        cx, cy = hit['x'] + hit['s'] / 2, hit['y'] + hit['s'] / 2
        for _ in range(config.HOME_CRUMBS):
            a = random.uniform(0, math.tau)
            v = random.uniform(60, 220)
            self.crumbs.append([cx, cy, math.cos(a) * v, math.sin(a) * v + 120, random.uniform(0.4, 0.9), hit['color']])
        for k in self.blocks:                         # 둘레 블록이 움찔
            d = math.hypot(k['x'] - hit['x'], k['y'] - hit['y'])
            if d < config.HOME_KICK_R:
                k['kick'] = max(k['kick'], 1 - d / config.HOME_KICK_R)
        return True

    def update(self, dt):
        self.t += dt
        for k in self.blocks:
            if k['gone'] > 0:
                k['gone'] -= dt
                if k['gone'] <= 0:
                    k['grow'] = 0.0                    # 다시 자라기 시작
            elif k['grow'] < 1:
                k['grow'] = min(1.0, k['grow'] + dt / config.HOME_GROW_TIME)
            k['kick'] = max(0.0, k['kick'] - dt * 3)
        for c in self.crumbs:
            c[0] += c[2] * dt
            c[1] += c[3] * dt
            c[3] -= 900 * dt                          # 부스러기는 떨어짐
            c[4] -= dt
        self.crumbs = [c for c in self.crumbs if c[4] > 0]

    def draw(self, camera):
        # 빛줄기: HOME_SWEEP초마다 글자 왼쪽에서 오른쪽으로 지나감 (그 자리 블록 윗면이 밝아짐)
        span = self.right - self.left + 200
        sweep = self.left - 100 + span * ((self.t % config.HOME_SWEEP) / config.HOME_SWEEP)
        for k in self.blocks:
            x, y, s = k['x'], k['y'] - camera.y, k['s']
            if k['gone'] > 0:
                draw_rect(x + 1, y + 1, s - 2, s - 2, 1, k['dim'])        # 먹힌 자리: 흐린 테두리만
                continue
            g = k['grow']
            g = 1 + 2.7 * (g - 1) ** 3 + 1.7 * (g - 1) ** 2 if g < 1 else 1.0   # 다시 자랄 때 톡 튀어나옴 (ease-out-back)
            jx = math.sin(self.t * 60 + x) * 2 * k['kick']                 # 움찔
            w = s * g
            bx, by = x + (s - w) / 2 + jx, y + (s - w) / 2
            fill_rect(bx + 3, by - 3, w, w, SHADOW_LOGO)                      # 그림자 (바탕과 미리 섞은 불투명 색 — 빠름)
            fill_rect(bx, by, w, w, k['color'])
            shine = max(0.0, 1 - abs(x - sweep) / 60)                       # 빛줄기와 가까울수록 밝게
            fill_rect(bx, by + w * 0.72, w, w * 0.28, k['top'])             # 윗면 밝게 (블록 느낌)
            if shine > 0:
                fill_rect(bx, by, w, w, (255, 255, 255), 0.3 * shine)
        for x, y, vx, vy, life, color in self.crumbs:
            fill_rect(x - 2, y - camera.y - 2, 4, 4, color, min(1.0, life * 2))


class SiteStack:
    # 사이트 창 더미. sites: [(사이트 이름, 주소, Page)]
    def __init__(self, sites, page_top):
        self.sites = sites
        self.texs = [None] * len(sites)          # 사이트마다 첫 페이지를 그려 둔 텍스처 (한 프레임에 하나씩 만듦)
        self.painted = {}                        # 사이트 번호 → 그려 둔 스크롤 위치 (같으면 다시 안 그림)
        self.front = 0                            # 맨 앞 창의 사이트 번호
        self.t = 0.0                              # 맨 앞 창이 된 뒤 지난 시간
        self.top = page_top
        self.scale = config.HOME_STACK_W / config.SCREEN_W
        self.view_h = (config.SCREEN_H - config.HUD_BAR_H) * self.scale    # 창 속 페이지 높이
        self.win_h = self.view_h + config.HOME_BAR_H

    def slot_rect(self, k):
        # k번째 자리 (0 = 맨 앞, 아래쪽) 창의 (x, 아래 y, w, h) — 뒤로 갈수록 위·오른쪽으로
        n = config.HOME_STACK_SLOTS - 1
        top = self.top - config.HOME_STACK_TOP - (n - k) * config.HOME_STACK_STEP
        return config.HOME_STACK_X + k * 6, top - self.win_h, config.HOME_STACK_W, self.win_h

    def swap_u(self):
        # 앞 창이 빠지는 중이면 0~1 (마지막 HOME_SWAP초 동안), 아니면 0
        u = (self.t - (config.HOME_CYCLE - config.HOME_SWAP)) / config.HOME_SWAP
        u = max(0.0, min(1.0, u))
        return u * u * (3 - 2 * u)

    def update(self, dt):
        self.t += dt
        if self.t >= config.HOME_CYCLE:
            self.t = 0.0
            self.front = (self.front + 1) % len(self.sites)
        if None in self.texs:                                # 아직 안 그린 사이트를 한 프레임에 하나씩
            i = self.texs.index(None)
            self.texs[i] = new_canvas()
            self.paint(i, 0.0)
        s = self.scroll()
        if s != self.painted.get(self.front):                # 맨 앞 창은 천천히 스크롤 — 위치가 바뀔 때만 다시 그림
            self.paint(self.front, s)

    def scroll(self):
        page = self.sites[self.front][2]
        room = max(0.0, page.height - (config.SCREEN_H - config.HUD_BAR_H))
        return min(room, max(0.0, self.t - 0.6) * config.HOME_SCROLL)

    def paint(self, i, scroll):
        self.painted[i] = scroll
        page = self.sites[i][2]

        class Cam:                                           # 창 속 페이지를 그릴 가짜 카메라 (y만 씀)
            y = page.height - (config.SCREEN_H - config.HUD_BAR_H) - scroll

            def to_screen(self, x, y):
                return x, y - self.y

        def fn():
            fill_rect(0, 0, config.SCREEN_W, config.SCREEN_H, getattr(page.style, 'BG', config.COLOR_BG))
            page.draw(Cam())
        render_into(self.texs[i], fn)

    def poke(self, fx, fy):
        # 발이 디딘 자리: 뒤쪽 창(보이는 제목줄)을 디디면 그 사이트가 앞으로. 바뀌었으면 True
        for k in range(1, config.HOME_STACK_SLOTS):
            x, y, w, h = self.slot_rect(k)
            if x <= fx <= x + w and y + h - config.HOME_STACK_STEP <= fy <= y + h:
                self.front = (self.front + k) % len(self.sites)
                self.t = 0.0
                return True
        return False

    def draw(self, camera):
        u = self.swap_u()
        n = len(self.sites)
        for k in range(config.HOME_STACK_SLOTS, -1, -1):          # 뒤에서 앞으로
            i = (self.front + k) % n
            if k == config.HOME_STACK_SLOTS:                     # 맨 뒤에 새로 들어오는 창 (빠지는 동안 나타남)
                if u <= 0:
                    continue
                x, y, w, h = self.slot_rect(k - 1)
                self.window(i, x, y + config.HOME_STACK_STEP * (1 - u), u, camera, False)
            elif k == 0:                                         # 맨 앞 창: 빠질 때 아래로 내려가며 사라짐
                x, y, w, h = self.slot_rect(0)
                self.window(i, x, y - 40 * u, 1 - u, camera, True)
            else:                                                # 가운데: 한 자리씩 앞으로
                x0, y0, w, h = self.slot_rect(k)
                x1, y1, w, h = self.slot_rect(k - 1)
                self.window(i, x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, 1.0, camera, False)

    def window(self, i, x, y, alpha, camera, front):
        name, url, page = self.sites[i]
        w, h = config.HOME_STACK_W, self.win_h
        y -= camera.y
        if alpha <= 0:
            return
        if alpha >= 1:
            fill_rect(x + 8, y - 8, w, h, SHADOW_WIN)                             # 그림자 (미리 섞은 불투명 색)
        else:
            fill_rect(x + 8, y - 8, w, h, (0, 0, 0), 0.4 * alpha)                 # 나타나거나 사라지는 중
        if self.texs[i] is not None:
            copy_texture(self.texs[i], 0, config.HUD_BAR_H, config.SCREEN_W, config.SCREEN_H - config.HUD_BAR_H,
                         x, y, w, self.view_h, alpha, 0.0 if front else 0.45)     # 뒤 창은 어둡게
        else:
            fill_rect(x, y, w, self.view_h, config.COLOR_BG, alpha)
        bh = config.HOME_BAR_H
        by = y + self.view_h
        fill_rect(x, by, w, bh, WIN_BAR if front else WIN_BAR_BACK, alpha)   # 제목줄
        for j, c in enumerate(((255, 95, 87), (254, 188, 46), (40, 200, 64))):   # 창 단추 셋
            fill_circle(x + 12 + j * 14, by + bh / 2, 4, c, alpha)
        label = '%02d  %s' % (i + 1, name)
        draw_static_text(x + 62, by + bh / 2 - 8, label, 14, ORANGE if front else WIN_LABEL, alpha, 'bold')
        ux = x + 62 + text_width(label, 14, 'bold') + 12
        url = 'crawl:/' + url
        while url and ux + text_width(url + '…', 12) > x + w - 10:          # 긴 주소(기사 제목)는 끝을 …로
            url = url[:-1]
        if url != 'crawl:/' + self.sites[i][1]:
            url += '…'
        draw_static_text(ux, by + bh / 2 - 7, url, 12, WIN_URL, alpha, 'ui')
        draw_rect(x, y, w, h, 1, WIN_EDGE, alpha)
        if front:                                                # 맨 앞 창: 아래쪽 진행 막대 (다음 창까지)
            fill_rect(x, y, w * min(1.0, self.t / config.HOME_CYCLE), 2, ORANGE, alpha)


theme.register(sys.modules[__name__], {
    'dark': {'SHADOW_LOGO': mix(theme.GLOBAL['dark']['COLOR_BG'], 0.35), 'SHADOW_WIN': mix(theme.GLOBAL['dark']['COLOR_BG'], 0.4),
             'WIN_BAR': (34, 37, 46), 'WIN_BAR_BACK': (26, 28, 35), 'WIN_LABEL': (190, 196, 206), 'WIN_URL': (120, 128, 140),
             'WIN_EDGE': (70, 76, 90)},
    'light': {'SHADOW_LOGO': mix(theme.GLOBAL['light']['COLOR_BG'], 0.2), 'SHADOW_WIN': mix(theme.GLOBAL['light']['COLOR_BG'], 0.12),
              'WIN_BAR': (236, 238, 242), 'WIN_BAR_BACK': (224, 227, 232), 'WIN_LABEL': (70, 76, 88), 'WIN_URL': (110, 116, 128),
              'WIN_EDGE': (196, 200, 208)},
})
