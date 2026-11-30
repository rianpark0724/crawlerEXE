# 동영상 사이트 적 (S15-3) — 건너뛸 수 없는 광고 바 · 미니 플레이어 · 자동재생 · 버퍼링
# 카트(쇼핑몰)처럼 '경고 → 실제' 순서. 크롤러를 보고 움직이는 watch(dt, body)를 play_mode가 부른다.
import math
import random

import config
import sound
from world import theme
from world import texts
LIKE_LIGHT = (232, 40, 80)       # 화이트 모드의 더블탭 하트
from ui.draw import draw_icon, fill_rect, draw_rect, draw_line, draw_circle, fill_circle, draw_static_text, text_width, get_image

YELLOW = (255, 204, 0)       # 광고 구간 표시 (유튜브 광고 노란 막대)


class AdWall:
    # 광고 바 하나: warn(노란 점선·'광고' 깜빡임) → slam(딱 생기는 순간, 겹치면 맞음) → wall(벽, 초 세기) → 사라짐
    def __init__(self, y):
        self.x, self.w = 0, config.SCREEN_W
        self.h = config.ADBAR_H
        self.y = y - self.h / 2              # 아래쪽 y
        self.state, self.t = 'warn', 0.0

    def update(self, dt):
        self.t += dt
        if self.state == 'warn' and self.t >= config.ADBAR_WARN:
            self.state, self.t = 'slam', 0.0
        elif self.state == 'slam' and self.t >= config.ADBAR_SLAM:
            self.state, self.t = 'wall', 0.0

    def gone(self):
        return self.state == 'wall' and self.t >= config.ADBAR_TIME

    def is_wall(self):
        return self.state in ('slam', 'wall')

    def rect(self, camera=None):
        return self.x, self.y, self.w, self.h

    def push_dir(self, px, py):
        # 가로로 긴 벽: 머리를 위아래 가까운 쪽으로만 밀어냄
        return (0.0, 1.0) if py >= self.y + self.h / 2 else (0.0, -1.0)

    def draw(self, camera):
        sy = self.y - camera.y
        if sy < -60 or sy > config.SCREEN_H + 60:
            return
        if self.state == 'warn':
            blink = 0.35 + 0.65 * (math.sin(self.t * 26) > 0)
            for x in range(0, config.SCREEN_W, 34):
                fill_rect(x, sy + self.h / 2 - 2, 18, 4, YELLOW, 0.7 * blink)
            draw_static_text(24, sy + self.h / 2 + 8, '광고', 14, YELLOW, blink, 'bold')
            return
        # 노란 띠: 검은 바탕 + 위아래 노란 줄 + '광고 · 건너뛸 수 없음 0:0N' + 줄어드는 노란 막대
        k = 1.0 if self.state == 'slam' else 1 - self.t / config.ADBAR_TIME
        fill_rect(0, sy, config.SCREEN_W, self.h, (18, 18, 18), 0.95)
        fill_rect(0, sy, config.SCREEN_W * k, 4, YELLOW)
        fill_rect(0, sy + self.h - 2, config.SCREEN_W, 2, YELLOW)
        left = config.ADBAR_TIME - (self.t if self.state == 'wall' else 0)
        label = texts.get('video', 'ad_bar', '광고 · 건너뛸 수 없음  0:%02d') % math.ceil(left)
        for x in range(40, config.SCREEN_W, 420):
            fill_rect(x, sy + 9, 34, 16, YELLOW)
            draw_static_text(x + 4, sy + 10, 'AD', 12, (0, 0, 0), 1.0, 'bold')
            draw_static_text(x + 44, sy + 10, label, 13, (240, 240, 240))
        if self.state == 'slam':
            draw_rect(0, sy - 3, config.SCREEN_W, self.h + 6, 3, YELLOW, 1 - self.t / config.ADBAR_SLAM)


class AdBar:
    # 광고 바 보내는 곳 (한 문서에 하나). ADBAR_PERIOD마다 크롤러 바로 아래(가려는 쪽) 줄을 가로로 막는다
    def __init__(self):
        self.bars = []
        self.timer = config.ADBAR_FIRST

    @classmethod
    def place(cls, page, others):
        return cls()

    def active(self, camera):
        return True

    def update(self, dt, footprints):
        for b in self.bars:
            b.update(dt)
        self.bars = [b for b in self.bars if not b.gone()]

    def watch(self, dt, body):
        self.timer -= dt
        if self.timer <= 0:
            self.timer = config.ADBAR_PERIOD * random.uniform(0.8, 1.2)
            self.bars.append(AdWall(body.segs[0].y - random.uniform(*config.ADBAR_BELOW)))
            sound.play('warn')                                       # 광고 바 경고

    def slamming(self):
        return [b for b in self.bars if b.state == 'slam']

    def walls(self):
        return [b for b in self.bars if b.is_wall()]

    def draw(self, camera):
        for b in self.bars:
            b.draw(camera)

    def draw_warn(self, camera):
        # 암흑 모드: 노란 점선 경고만 어둠 위에
        for b in self.bars:
            if b.state == 'warn':
                b.draw(camera)


def page_images(page):
    # 문서에 놓인 그림 [(가운데 x, 가운데 y, 파일 이름)] — 첫 번째가 플레이어 화면
    return [(it[3] + it[5] / 2, it[4] + it[6] / 2, it[7]) for it in page.items if it[0] == 'image']


def draw_thumb(name, x, y, w, h, a=1.0):
    image = get_image(name)
    if image is not None:
        image.opacify(a)
        image.draw_to_origin(x, y, w, h)
    else:
        fill_rect(x, y, w, h, (60, 60, 60), a)


def cut_text(text, size, width):
    # 글이 width보다 길면 뒤를 잘라 '…' (카드 제목이 카운트다운 원을 덮지 않게)
    while text_width(text + '…', size, 'bold') > width and len(text) > 1:
        text = text[:-1]
    return text if text_width(text, size, 'bold') <= width else text + '…'


class MiniWindow:
    # 미니 플레이어 창 하나: 화면 좌표로 떠다니며 화면 가장자리에 튕김 (DVD 로고처럼). 나타나는 동안은 안 맞음
    def __init__(self, image, avoid_x, avoid_y):
        # (avoid_x, avoid_y): 크롤러 머리의 화면 좌표 — 후보 자리 몇 개 중 가장 먼 곳에 나타남 (들어오자마자 맞지 않게)
        self.w, self.h = config.MINI_W, config.MINI_H
        spots = [(random.uniform(40, config.SCREEN_W - self.w - 40),
                  random.uniform(40, config.SCREEN_H - config.HUD_BAR_H - self.h - 40)) for _ in range(12)]
        self.x, self.y = max(spots, key=lambda p: math.hypot(p[0] + self.w / 2 - avoid_x, p[1] + self.h / 2 - avoid_y))
        a = random.choice((0.6, 2.5, 3.8, 5.5))                 # 비스듬한 방향 (라디안)
        self.vx, self.vy = math.cos(a) * config.MINI_SPEED, math.sin(a) * config.MINI_SPEED
        self.image, self.t = image, 0.0

    def ready(self):
        return self.t >= config.MINI_APPEAR

    def update(self, dt):
        self.t += dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        top = config.SCREEN_H - config.HUD_BAR_H
        if self.x < 0 or self.x + self.w > config.SCREEN_W:      # 가장자리에 닿으면 그 방향만 뒤집음 (입사각 = 반사각)
            self.vx = abs(self.vx) if self.x < 0 else -abs(self.vx)
        if self.y < 0 or self.y + self.h > top:
            self.vy = abs(self.vy) if self.y < 0 else -abs(self.vy)

    def rect(self, camera):
        return self.x, self.y + camera.y, self.w, self.h          # 화면 → 월드

    def hit(self, hx, hy, camera):
        # 크롤러를 친 뒤 크롤러 반대쪽으로 튕겨 나감
        cx, cy = self.x + self.w / 2, self.y + camera.y + self.h / 2
        if (cx - hx) * self.vx < 0:
            self.vx = -self.vx
        if (cy - hy) * self.vy < 0:
            self.vy = -self.vy

    def draw(self, camera):
        a = min(1.0, self.t / config.MINI_APPEAR)
        if not self.ready() and int(self.t * 12) % 2:
            a *= 0.4                                              # 나타나는 중: 깜빡임 (아직 안 맞음)
        x, y, w, h = self.x, self.y, self.w, self.h
        fill_rect(x - 3, y - 3, w + 6, h + 6, (0, 0, 0), 0.5 * a)
        fill_rect(x, y, w, h, (20, 20, 20), a)
        draw_thumb(self.image, x, y, w, h - 24, a)
        fill_rect(x, y + h - 24, w, 24, (33, 33, 33), a)
        draw_static_text(x + 8, y + h - 19, texts.get('video', 'mini_player', '미니 플레이어'), 12, (240, 240, 240), a, 'bold')
        draw_line(x + w - 18, y + h - 18, x + w - 8, y + h - 8, 2, (240, 240, 240), a)   # ×
        draw_line(x + w - 18, y + h - 8, x + w - 8, y + h - 18, 2, (240, 240, 240), a)
        fill_rect(x, y, w * (0.3 + 0.1 * math.sin(self.t)), 3, config.SHORT_BAR_COLOR, a)
        draw_rect(x, y, w, h, 2, (90, 90, 90), a)


class MiniPlayer:
    # 미니 플레이어 (한 문서에 하나): MINI_FIRST초 뒤 한 개, MINI_SECOND초 뒤 하나 더. 화면 안을 떠다니며 부딪히면 맞음
    def __init__(self, image):
        self.image = image
        self.wins, self.t = [], 0.0
        self.head = (config.SCREEN_W / 2, config.SCREEN_H / 2)   # 크롤러 머리 (화면 좌표, view가 매 프레임 갱신)
        self.body = None

    @classmethod
    def place(cls, page, others):
        imgs = page_images(page)
        return cls(imgs[0][2] if imgs else '')

    def active(self, camera):
        return True

    def watch(self, dt, body):
        self.body = body

    def view(self, camera):
        # 화면 좌표로 움직이는 적이라 크롤러 위치도 화면 좌표로 알아 둔다
        if self.body is not None:
            self.head = self.body.segs[0].x, self.body.segs[0].y - camera.y

    def update(self, dt, footprints):
        self.t += dt
        if (len(self.wins) < 1 and self.t >= config.MINI_FIRST) or (len(self.wins) < 2 and self.t >= config.MINI_SECOND):
            self.wins.append(MiniWindow(self.image, *self.head))
        for w in self.wins:
            w.update(dt)

    def flying(self):
        return [w for w in self.wins if w.ready()]

    def draw(self, camera):
        for w in self.wins:
            w.draw(camera)


class Autoplay:
    # 자동재생 (한 문서에 하나): 링크를 먹으면 가끔 크롤러 옆에 '다음 동영상 N초 후 재생' 카드.
    # 0이 되면 엉뚱한 영상으로 끌려감 (play_mode가 fired()를 보고 옮김). 머리를 '취소' 칸에 AUTO_CANCEL초 올려 두면 막음
    def __init__(self, page):
        self.page = page
        self.card = None                     # {'x', 'y', 't', 'hold', 'title'} — 월드 좌표 (왼쪽 아래)
        self.seen = page.eaten_count()
        self.cool = 0.0
        self.go = False                      # 카운트다운 끝 → 끌려가야 함

    @classmethod
    def place(cls, page, others):
        return cls(page)

    def active(self, camera):
        return True

    def update(self, dt, footprints):
        self.cool = max(0.0, self.cool - dt)

    def cancel_rect(self):
        c = self.card
        return c['x'] + 14, c['y'] + 12, 110, 32

    def watch(self, dt, body):
        head = body.segs[0]
        eaten = self.page.eaten_count()
        if eaten > self.seen and self.card is None and self.cool <= 0 and random.random() < config.AUTO_CHANCE:
            w, h = config.AUTO_W, config.AUTO_H
            right = head.x < config.SCREEN_W - w - 160                  # 크롤러 오른쪽에 (화면 끝이면 왼쪽)
            x = head.x + 70 if right else head.x - 70 - w
            self.card = {'x': max(20, x), 'y': head.y - h / 2, 't': config.AUTO_TIME, 'hold': 0.0, 'title': ''}
        self.seen = eaten
        if self.card is None:
            return
        c = self.card
        x, y, w, h = self.cancel_rect()
        if x <= head.x <= x + w and y - 10 <= head.y <= y + h + 10:
            c['hold'] += dt                   # 머리가 '취소' 위에 있음
            if c['hold'] >= config.AUTO_CANCEL:
                self.card, self.cool = None, config.AUTO_COOL
                return
        else:
            c['hold'] = max(0.0, c['hold'] - dt * 1.5)
        c['t'] -= dt
        if c['t'] <= 0:
            self.go = True

    def fired(self):
        # 카운트다운이 끝났으면 한 번 True (카드는 사라짐)
        if not self.go:
            return False
        self.go, self.card, self.cool = False, None, config.AUTO_COOL
        return True

    def draw(self, camera):
        c = self.card
        if c is None:
            return
        x, y = c['x'], c['y'] - camera.y
        w, h = config.AUTO_W, config.AUTO_H
        fill_rect(x - 3, y - 3, w + 6, h + 6, (0, 0, 0), 0.5)
        fill_rect(x, y, w, h, (33, 33, 33), 0.96)
        draw_static_text(x + 14, y + h - 24, texts.get('video', 'autoplay_next', '다음 동영상'), 12, (170, 170, 170))
        draw_static_text(x + 14, y + h - 46, cut_text(c['title'] or texts.get('video', 'autoplay_default', '추천 동영상'), 14, w - 100), 14,
                         (241, 241, 241), 1.0, 'bold')
        # 남은 시간 원: 가운데 숫자, 둘레가 시계 방향으로 줄어듦
        cx, cy, r = x + w - 44, y + h - 40, 24
        draw_circle(cx, cy, r, 3, (90, 90, 90))
        k = max(0.0, c['t'] / config.AUTO_TIME)
        n = 24
        for i in range(int(n * k)):
            a1, a2 = math.pi / 2 - i / n * 2 * math.pi, math.pi / 2 - (i + 1) / n * 2 * math.pi
            draw_line(cx + math.cos(a1) * r, cy + math.sin(a1) * r, cx + math.cos(a2) * r, cy + math.sin(a2) * r, 4, (241, 241, 241))
        num = str(math.ceil(c['t']))
        draw_static_text(cx - text_width(num, 18, 'bold') / 2, cy - 11, num, 18, (241, 241, 241), 1.0, 'bold')
        # '취소' 칸 (머리를 올려 두면 차오름) · '지금 재생' (꾸밈)
        bx, by, bw, bh = self.cancel_rect()
        fill_rect(bx, by - camera.y, bw, bh, (63, 63, 63))
        fill_rect(bx, by - camera.y, bw * min(1.0, c['hold'] / config.AUTO_CANCEL), bh, (120, 120, 120))
        draw_static_text(bx + 38, by - camera.y + 8, texts.get('video', 'autoplay_cancel', '취소'), 14, (241, 241, 241), 1.0, 'bold')
        fill_rect(bx + bw + 10, by - camera.y, 110, bh, (241, 241, 241))
        draw_static_text(bx + bw + 30, by - camera.y + 8, texts.get('video', 'autoplay_now', '지금 재생'), 14, (15, 15, 15), 1.0, 'bold')


class Buffering:
    # 버퍼링 (한 문서에 하나): 쉬었다가 크롤러 근처 그림(플레이어·썸네일) 위에 로딩 원이 커짐 → 머묾 → 줄어듦.
    # 원 안에서는 크롤러가 끈적하게 느려지고(play_mode), 링크를 디뎌도 안 먹힘
    def __init__(self, spots):
        self.spots = spots or [(config.SCREEN_W / 2, 400)]
        self.state, self.t = 'rest', config.BUF_FIRST
        self.x = self.y = 0.0
        self.spin = 0.0

    @classmethod
    def place(cls, page, others):
        return cls([(x, y) for x, y, name in page_images(page)])

    def active(self, camera):
        return True

    def radius(self):
        if self.state == 'grow':
            return config.BUF_R * (1 - self.t / config.BUF_GROW)
        if self.state == 'hold':
            return config.BUF_R
        if self.state == 'shrink':
            return config.BUF_R * self.t / config.BUF_SHRINK
        return 0.0

    def update(self, dt, footprints):
        self.spin += dt
        self.t -= dt
        if self.t > 0:
            return
        nxt = {'rest': ('grow', config.BUF_GROW), 'grow': ('hold', config.BUF_HOLD), 'hold': ('shrink', config.BUF_SHRINK),
               'shrink': ('rest', config.BUF_REST * random.uniform(0.7, 1.3))}
        self.state, self.t = nxt[self.state]

    def watch(self, dt, body):
        if self.state == 'rest' and self.t <= dt:
            # 곧 생김: 크롤러에서 BUF_NEAR 안의 그림 중 하나 (없으면 크롤러 조금 앞)
            head = body.segs[0]
            near = [(x, y) for x, y in self.spots if math.hypot(x - head.x, y - head.y) < config.BUF_NEAR]
            self.x, self.y = random.choice(near) if near else (head.x, head.y - 90)

    def inside(self, x, y):
        r = self.radius()
        return r > 0 and math.hypot(x - self.x, y - self.y) < r

    def draw(self, camera):
        r = self.radius()
        if r <= 0:
            return
        sx, sy = self.x, self.y - camera.y
        fill_circle(sx, sy, r, (0, 0, 0), 0.45)
        draw_circle(sx, sy, r, 2, (120, 120, 120), 0.6)
        k = r / config.BUF_R
        for i in range(8):                                  # 로딩 점 8개가 돌며 앞쪽일수록 밝음
            a = self.spin * 6 - i * math.pi / 4
            fill_circle(sx + math.cos(a) * 26 * k, sy + math.sin(a) * 26 * k, 4 * k, (240, 240, 240), 1 - i / 9)
        if self.state == 'hold':
            buf = texts.get('video', 'buffering', '버퍼링 중...')
            draw_static_text(sx - text_width(buf, 12) / 2, sy - 50, buf, 12, config.WIKI_TEXT)   # 페이지 위 글 (모드 글색)


class Heart:
    # 더블탭 좋아요 하나: 크롤러가 있던 자리에 줄어드는 고리(경고) → 펑 커다란 하트 (그 순간 원 안이면 맞음)
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.state, self.t = 'warn', 0.0

    def update(self, dt):
        self.t += dt
        if self.state == 'warn' and self.t >= config.LIKE_WARN:
            self.state, self.t = 'pop', 0.0
        elif self.state == 'pop' and self.t >= config.LIKE_POP:
            self.state, self.t = 'fade', 0.0

    def gone(self):
        return self.state == 'fade' and self.t >= config.LIKE_FADE

    def draw(self, camera):
        sx, sy = self.x, self.y - camera.y
        r = config.LIKE_R
        ink = LIKE_LIGHT if theme.light() else (255, 255, 255)        # 흰 하트는 흰 바탕에서 안 보임 → 화이트 모드는 분홍빛 빨강 (S20)
        if self.state == 'warn':
            k = 1 - self.t / config.LIKE_WARN                 # 고리가 하트 크기까지 줄어듦
            draw_circle(sx, sy, r + 40 * k, 2, ink, 0.5 + 0.5 * (1 - k))
            draw_heart(sx, sy, 8 + 6 * (1 - k), ink, 0.7)
            return
        if self.state == 'pop':
            k = self.t / config.LIKE_POP
            draw_heart(sx, sy, r * (0.6 + 0.6 * k), ink, 1.0)
            return
        k = self.t / config.LIKE_FADE                         # 위로 떠오르며 흐려짐
        draw_heart(sx, sy + 30 * k, r * 1.2, ink, 1 - k)


def draw_heart(x, y, size, color, alpha):
    # 하트: 그림 한 장(icons/heart_fill.png)으로 한 번에 — 도형 여러 개를 겹쳐 그리면 반투명일 때 겹친 곳만 진해짐.
    # 그림이 없으면 위쪽 원 두 개 + 아래로 뾰족한 역삼각형 (가로줄을 쌓아 채움)
    side = size * 2.2
    if draw_icon('icons/heart_fill.png', x - side / 2, y - size * 0.1 - side / 2, side, side, color, alpha):
        return
    fill_circle(x - size * 0.5, y + size * 0.25, size * 0.55, color, alpha)
    fill_circle(x + size * 0.5, y + size * 0.25, size * 0.55, color, alpha)
    rows = max(4, int(size / 2))
    for i in range(rows):
        k = i / rows                                          # 0 = 위(넓음) → 1 = 아래 끝(뾰족)
        half = size * 1.05 * (1 - k)
        fill_rect(x - half, y + size * 0.2 - k * size * 1.2, half * 2, size * 1.2 / rows + 1, color, alpha)


class DoubleTap:
    # 쇼츠 적: 누군가 화면을 더블탭해 좋아요 — LIKE_PERIOD마다 크롤러가 지금 있는 자리에 하트가 펑. 경고 고리를 보고 자리를 뜸
    def __init__(self):
        self.hearts = []
        self.timer = config.LIKE_FIRST

    @classmethod
    def place(cls, page, others):
        return cls()

    def active(self, camera):
        return True

    def update(self, dt, footprints):
        for h in self.hearts:
            h.update(dt)
        self.hearts = [h for h in self.hearts if not h.gone()]

    def watch(self, dt, body):
        self.timer -= dt
        if self.timer <= 0:
            self.timer = config.LIKE_PERIOD * random.uniform(0.8, 1.2)
            head = body.segs[0]
            self.hearts.append(Heart(head.x, head.y))

    def popping(self):
        return [h for h in self.hearts if h.state == 'pop']

    def draw(self, camera):
        for h in self.hearts:
            h.draw(camera)


class SubscribeButton:
    # 시청 페이지 적: '구독' 단추가 채널 줄에서 튀어나와 크롤러를 쫓아 깡충깡충 뛰어옴.
    # 뛰기 전에 떨어질 자리(그림자)가 보이고, 내려찍는 순간 그 원 안이면 맞음. SPIKE로 멈출 수 있음
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.state, self.t = 'rest', config.SUB_FIRST
        self.fx = self.fy = self.tx = self.ty = 0.0           # 뛰는 출발·도착 자리
        self.z = 0.0                                          # 뛰는 높이 (그리기용)

    @classmethod
    def place(cls, page, others):
        spot = page.sub_spot if getattr(page, 'sub_spot', None) else (config.SCREEN_W / 2, page.height - 700)
        return cls(*spot)

    def active(self, camera):
        return True

    def update(self, dt, footprints):
        self.t -= dt
        if self.state == 'hop':
            u = 1 - max(0.0, self.t) / config.SUB_HOP
            self.x = self.fx + (self.tx - self.fx) * u
            self.y = self.fy + (self.ty - self.fy) * u
            self.z = config.SUB_HOP_H * math.sin(math.pi * u)  # 포물선 높이
            if self.t <= 0:
                self.state, self.t, self.z = 'slam', config.SUB_SLAM, 0.0
        elif self.state == 'slam' and self.t <= 0:
            self.state, self.t = 'rest', config.SUB_REST

    def watch(self, dt, body):
        if self.state == 'aim' and self.t <= 0:
            self.state, self.t = 'hop', config.SUB_HOP
        elif self.state == 'rest' and self.t <= 0:
            # 다음 착지 자리: 크롤러 쪽으로 최대 SUB_REACH만큼 (멀면 그만큼만 다가감)
            head = body.segs[0]
            dx, dy = head.x - self.x, head.y - self.y
            d = math.hypot(dx, dy)
            k = min(1.0, config.SUB_REACH / d) if d > 0 else 0.0
            self.fx, self.fy = self.x, self.y
            self.tx, self.ty = self.x + dx * k, self.y + dy * k
            self.state, self.t = 'aim', config.SUB_AIM

    def draw_warn(self, camera):
        # 암흑 모드: 떨어질 자리(빨간 원)는 어둠 속에서도 보임
        if self.state in ('aim', 'hop'):
            k = 0.4 if self.state == 'aim' else 0.4 + 0.6 * (1 - self.t / config.SUB_HOP)
            draw_circle(self.tx, self.ty - camera.y, config.SUB_R, 2, config.COLOR_RED, k)

    def stun(self, time):
        # SPIKE: 멈칫 (뛰던 중이면 그 자리에 내려앉음)
        self.z = 0.0
        self.state, self.t = 'rest', time

    def slamming(self):
        return self.state == 'slam'

    def draw(self, camera):
        w, h = 76, 32
        sx, sy = self.x, self.y - camera.y
        if self.state in ('aim', 'hop'):                      # 떨어질 자리: 빨간 원 (가까워질수록 진해짐)
            k = 0.4 if self.state == 'aim' else 0.4 + 0.6 * (1 - self.t / config.SUB_HOP)
            draw_circle(self.tx, self.ty - camera.y, config.SUB_R, 2, config.COLOR_RED, k)
        fill_rect(sx - w * 0.4, sy - 6, w * 0.8, 10, (0, 0, 0), 0.35)   # 그림자
        if self.state == 'slam':
            draw_circle(sx, sy, config.SUB_R, 3, config.WIKI_TEXT, self.t / config.SUB_SLAM)   # 쾅 고리 (모드 글색)
        by = sy + self.z
        squash = 1.25 if self.state == 'slam' else 1.0
        fill_rect(sx - w * squash / 2, by - h / 2 / squash, w * squash, h / squash, (255, 0, 51))
        draw_rect(sx - w * squash / 2, by - h / 2 / squash, w * squash, h / squash, 2, (255, 255, 255), 0.6)
        draw_static_text(sx - text_width('구독', 15, 'bold') / 2, by - 9, '구독', 15, (255, 255, 255), 1.0, 'bold')
