# 보스 — 거대 백신 (PRD 15장, S16-3). crawl://antivirus.core 아레나(한 화면) 가운데의 백신 코어.
# 코어는 BOSS_FIRE초마다 페이즈별 공격 목록(config.BOSS_ATTACKS)을 차례로 하나씩 쓴다. 모든 공격은 경고가 먼저:
#   spread 퍼뜨리기(쏠 방향 빨간 선) · burst 조준 연사(코어 앞 주황 화살) · beam 조준 레이저(조준점이 따라오다 잠김 → 빔)
#   zone 격리 구역(크롤러 자리에 줄어드는 고리 → 펑) · vaccine 백신 프로그램 소환(흔들리다 멈춰 떨고 찌름) · 페이즈 3은 회전 나선이 계속
# 페이즈가 오를수록 공격이 늘고 탄이 빨라진다. 지금 페이즈는 화면 아래 패널(보스 이름 + 보호 단계 칸)에.
# 코어 몸통은 벽 (머리가 들어가지 못함).
# 과부하 (S16-4): 아레나 곳곳에 원형 구멍(Portal)이 생겨 커지고, 구멍 안에는 지나온 사이트의 진짜 페이지가 보인다.
#   구멍 속 파란 링크를 밟으면 먹힘(데이터). 이 아레나에서 OVERLOAD_BITS개를 먹으면 노란 과부하 링크가 생기고, 밟으면 과부하 → 다음 페이즈.
#   구멍이 겹치면 나중에 생긴 것이 위에 덮인다 (밟은 자리는 가장 위 구멍만 셈). 도망·추격은 S16-5
import math
import random

import config
from ui.draw import (fill_rect, draw_rect, draw_line, draw_circle, fill_circle, fill_rect_rotated, draw_rect_rotated,
                     draw_static_text, text_width, blend_add, new_canvas, render_into, draw_disc)
from world.page_layout import PageLayout

WHITE = (236, 240, 244)
STEEL = (150, 160, 175)
RED = (235, 60, 60)
GRID = (28, 34, 44)


class CoreLayout(PageLayout):
    # 아레나: 한 화면 높이의 어두운 기계실 바닥 (격자 + 회로 선) + 위쪽 '실시간 보호 켜짐' 띠. 링크 없음
    ALPHA = 1.0

    def build(self, doc):
        top = self.height
        self.fill(0, 0, config.SCREEN_W, top, (12, 15, 20))
        for x in range(0, config.SCREEN_W, 40):                      # 바닥 격자
            self.line(x, 0, x, top, 1, GRID)
        for y in range(0, int(top), 40):
            self.line(0, y, config.SCREEN_W, y, 1, GRID)
        cx, cy = config.SCREEN_W / 2, config.BOSS_Y
        for k in range(8):                                           # 코어에서 뻗는 회로 선
            a = k * math.pi / 4 + math.pi / 8
            x2, y2 = cx + math.cos(a) * 900, cy + math.sin(a) * 900
            self.line(cx, cy, x2, y2, 2, (40, 52, 70))
        self.fill(0, top - 40, config.SCREEN_W, 40, (40, 14, 18))
        self.text_mid(24, top - 20, 'antivirus.core', 15, 'bold', RED)
        self.text_mid(190, top - 20, '실시간 보호 켜짐 — 알 수 없는 크롤러가 감지되었습니다. 격리를 시작합니다.', 13, 'ui', (220, 180, 180))
        self.exit_box(60)
        return self.height - (config.SCREEN_H - config.HUD_BAR_H - config.PAGE_BOTTOM_PAD)   # 페이지 높이 = 한 화면


class Shot:
    # 격리 탄 하나. 종류마다 생김새·움직임이 달라 한눈에 구분됨:
    #   'lock'  퍼뜨리기 — 흰 자물쇠. 코어에서 SHOT_TURN_R까지 나가며 느려지고 → 멈칫 → 코어로 빨려 돌아옴 (부메랑)
    #   'pill'  조준 연사 — 흰·빨강 캡슐, 곧게
    #   'shard' 회전 나선 — 작은 빨간 마름모 조각, 곧게
    def __init__(self, x, y, angle, speed, kind='pill', core=None):
        self.x, self.y = x, y
        self.angle, self.speed, self.kind = angle, speed, kind
        self.core = core                     # 부메랑이 돌아갈 코어
        self.dist = 0.0                      # 코어에서 나간 거리 (부메랑)
        self.state, self.t = 'out', 0.0      # 부메랑: out 나감 → hold 멈칫 → back 돌아옴
        self.dead = False

    def update(self, dt):
        if self.kind != 'lock':
            self.x += math.cos(self.angle) * self.speed * dt
            self.y += math.sin(self.angle) * self.speed * dt
            return
        # 부메랑: 나갈 땐 끝으로 갈수록 느려지고(남은 거리 비례), 멈칫한 뒤, 돌아올 땐 점점 빨라짐 — 코어가 움직이면 그쪽으로
        self.t += dt
        cx, cy = self.core.x, self.core.y
        if self.state == 'out':
            left = config.SHOT_TURN_R - self.dist
            self.dist += max(25.0, min(self.speed, left * 3.0)) * dt
            if left <= 4:
                self.state, self.t = 'hold', 0.0
        elif self.state == 'hold' and self.t >= config.SHOT_HOLD:
            self.state, self.t = 'back', 0.0
        elif self.state == 'back':
            self.dist -= self.speed * (0.4 + 1.6 * min(1.0, self.t / 0.8)) * dt
            if self.dist <= config.BOSS_R:
                self.dead = True                                         # 코어로 돌아가 흡수됨
        self.x, self.y = cx + math.cos(self.angle) * self.dist, cy + math.sin(self.angle) * self.dist

    def gone(self, height):
        return self.dead or self.x < -60 or self.x > config.SCREEN_W + 60 or self.y < -60 or self.y > height + 60

    def draw(self, camera):
        sx, sy = self.x, self.y - camera.y
        r = config.SHOT_R
        if self.kind == 'lock':
            # 자물쇠: 고리(위) + 몸통 + 빨간 열쇠 구멍. 멈칫할 땐 빨갛게 깜빡, 돌아올 땐 꼬리
            flash = self.state == 'hold' and int(self.t * 20) % 2 == 0
            body = RED if flash else WHITE
            if self.state == 'back':
                tx, ty = math.cos(self.angle) * 14, math.sin(self.angle) * 14     # 꼬리는 바깥쪽으로
                draw_line(sx, sy, sx + tx, sy + ty, 3, RED, 0.5)
            draw_circle(sx, sy + r * 0.55, r * 0.6, 2, body)
            fill_rect(sx - r * 0.95, sy - r * 0.9, r * 1.9, r * 1.4, body)
            fill_rect(sx - 1.5, sy - r * 0.55, 3, r * 0.6, RED if not flash else WHITE)
            return
        if self.kind == 'shard':
            fill_rect_rotated(sx, sy, r * 1.3, r * 1.3, math.pi / 4 + self.angle, RED)
            fill_rect_rotated(sx, sy, r * 0.6, r * 0.6, math.pi / 4 + self.angle, WHITE)
            return
        fill_rect_rotated(sx, sy, r * 2.6, r * 1.5, self.angle, WHITE)       # 캡슐: 흰 몸 + 빨간 반쪽 (앞쪽)
        fill_rect_rotated(sx + math.cos(self.angle) * r * 0.65, sy + math.sin(self.angle) * r * 0.65,
                          r * 1.3, r * 1.5, self.angle, RED)
        draw_circle(sx, sy, r + 3, 1, RED, 0.5)


def glow_line(x1, y1, x2, y2, w, color, a):
    # 빛줄기 번짐: 굵고 옅은 겹부터 가늘고 진한 겹까지 (blend_add 안에서 그리면 가운데로 갈수록 자연스럽게 밝아짐)
    for wk, ak in config.GLOW_LINE_LAYERS:
        draw_line(x1, y1, x2, y2, max(1, w * wk), color, min(1.0, a * ak))


def glow_dot(x, y, r, color, a):
    # 둥근 빛덩이: 큰 원부터 작은 원까지 겹쳐 가운데가 가장 밝게
    for rk, ak in config.GLOW_DOT_LAYERS:
        fill_circle(x, y, max(1, r * rk), color, min(1.0, a * ak))


class PageCam:
    # 구멍 속 페이지를 텍스처에 그릴 때 쓰는 가짜 카메라 (y만 씀)
    def __init__(self, y):
        self.y = y

    def to_screen(self, x, y):
        return x, y - self.y


class Portal:
    # 아레나 바닥에 뚫린 원형 구멍: 안쪽에 진짜 페이지(page)의 (px, py) 둘레가 보인다.
    # open 벌어짐 → stay 조금씩 계속 커짐 → close 오므라듦 → done. 수명·크기는 구멍마다 무작위 (반짝 열렸다 닫히는 것부터 오래 머무는 것까지).
    # 안에 보이는 링크를 다 먹으면 일찍 닫힘. 노란 과부하 링크가 있는 구멍(keep)은 밟을 때까지 안 닫힘.
    # 페이지는 텍스처에 미리 그려 두고(링크를 먹으면 다시) 매 프레임 원 모양으로 옮겨 그린다
    def __init__(self, cx, cy, page, px, py):
        self.cx, self.cy = cx, cy
        self.page, self.px, self.py = page, px, py
        self.r, self.t = 0.0, 0.0
        self.size = random.uniform(*config.PORTAL_R)          # 벌어지는 반지름
        self.life = random.uniform(*config.PORTAL_LIFE)       # 머무는 시간 (열림 포함)
        self.state = 'open'
        self.keep = False                    # 노란 링크가 있으면 True — 안 닫힘
        self.close_from, self.close_t = 0.0, 0.0
        self.empty_t = 0.0                   # 보이는 링크를 다 먹은 뒤 지난 시간
        self.check_t = 0.0
        self.tex = None
        self.dirty = True                    # 텍스처를 다시 그려야 함
        self.redraw = 0.0                    # 먹은 링크 색이 가라앉는 동안 다시 그릴 남은 시간

    def update(self, dt):
        self.t += dt
        if self.state == 'open':                                          # 열림: 빠르게 벌어졌다가 천천히 (ease-out)
            u = min(1.0, self.t / config.PORTAL_GROW)
            self.r = self.size * (1 - (1 - u) ** 3)
            if u >= 1:
                self.state = 'stay'
        elif self.state == 'stay':                                        # 머묾: 조금씩 계속 커짐
            self.r += config.PORTAL_CREEP * dt
            self.check_t -= dt
            if self.check_t <= 0:
                self.check_t = 0.3
                self.empty_t = self.empty_t + 0.3 if not self.visible_links() else 0.0
            if not self.keep and (self.t >= self.life or self.empty_t >= config.PORTAL_EMPTY_CLOSE):
                self.state, self.close_from, self.close_t = 'close', self.r, 0.0
        elif self.state == 'close':                                       # 닫힘: 빠르게 오므라듦
            self.close_t += dt
            u = min(1.0, self.close_t / config.PORTAL_CLOSE)
            self.r = self.close_from * (1 - u * u)
            if u >= 1:
                self.state = 'done'
        self.page.update(dt)
        if self.redraw > 0:
            self.redraw -= dt
            self.dirty = True

    def visible_links(self):
        # 구멍 안에 보이는 안 먹은 링크 수
        n = 0
        for lx, ly, w, h, text, target, lid in self.page.links:
            if not self.page.groups[lid]['eaten'] and self.contains(*self.to_arena(lx + w / 2, ly + h / 2), 8):
                n += 1
        return n

    def gone(self):
        return self.state == 'done'

    def contains(self, x, y, pad=0.0):
        return math.hypot(x - self.cx, y - self.cy) < self.r - pad

    def to_page(self, x, y):
        # 아레나 자리 → 구멍 속 페이지 자리
        return self.px + (x - self.cx), self.py + (y - self.cy)

    def to_arena(self, x, y):
        return self.cx + (x - self.px), self.cy + (y - self.py)

    def render(self):
        # 페이지의 (px, py) 둘레 한 화면을 텍스처에 그림 — (px, py)가 텍스처의 (px, 화면 가운데)에 오게
        if self.tex is None:
            self.tex = new_canvas()
        cam = PageCam(self.py - config.SCREEN_H / 2)

        def paint():
            fill_rect(0, 0, config.SCREEN_W, config.SCREEN_H, config.COLOR_BG)
            self.page.draw(cam)
        render_into(self.tex, paint)
        self.dirty = False

    def draw(self, camera):
        if self.r < 2:
            return
        if self.dirty or self.tex is None:
            self.render()
        sx, sy = self.cx, self.cy - camera.y
        fill_circle(sx, sy, self.r + 6, (0, 0, 0), 0.6)                  # 가장자리 그림자
        draw_disc(self.tex, self.px, config.SCREEN_H / 2, sx, sy, self.r)
        blend_add(True)                                                   # 가장자리: 하늘색 빛 고리 + 지직거리는 조각
        for w, a in ((10, 0.08), (5, 0.18), (2, 0.6)):
            draw_circle(sx, sy, self.r + 1, w, (90, 200, 255), a)
        for k in range(6):
            ang = self.t * 1.3 + k * math.pi / 3 + math.sin(self.t * 7 + k) * 0.2
            draw_line(sx + math.cos(ang) * (self.r - 4), sy + math.sin(ang) * (self.r - 4),
                      sx + math.cos(ang + 0.15) * (self.r + 6), sy + math.sin(ang + 0.15) * (self.r + 6), 2, (180, 240, 255), 0.7)
        blend_add(False)


class CoreWall:
    # 코어 몸통 벽 (왼쪽 아래 x, y, 폭, 높이) — 머리가 들어가면 가까운 변 바깥으로 밀어냄
    def __init__(self, x, y, w, h):
        self.x, self.y, self.w, self.h = x, y, w, h

    def rect(self, camera=None):
        return self.x, self.y, self.w, self.h

    def push_dir(self, px, py):
        dx, dy = px - (self.x + self.w / 2), py - (self.y + self.h / 2)
        return (1.0 if dx > 0 else -1.0, 0.0) if abs(dx) > abs(dy) else (0.0, 1.0 if dy > 0 else -1.0)


class VaccineCore:
    # 거대 백신 코어: 가운데 고정. 바깥 고리(흰 마디 12개)가 돌고, 안쪽 방패 + 빨간 코어 + 훑는 스캔 선
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.phase = 1
        self.shots = []
        self.timer = config.BOSS_FIRST
        self.turn = 0                        # 공격 목록에서 다음 차례
        self.warn = None                     # 퍼뜨리기 경고: [남은 시간, [방향, ...]]
        self.burst = []                      # 조준 연사 대기 [남은 시간, ...]
        self.beam = None                     # 조준 레이저 {'state': aim/lock/fire, 't', 'x', 'y'(조준점)}
        self.zones = []                      # 격리 구역 [[x, y, 지난 시간], ...]
        self.vaccines = []                   # 소환한 백신 프로그램 (shop_enemies.Vaccine 재사용) [[백신, 남은 시간], ...]
        self.spin = 0.0
        self.spiral = 0.0                    # 페이즈 3: 나선 각도
        self.spiral_t = 0.0
        self.head = (x, y - 200)
        self.flash = 0.0                     # 맞거나 과부하일 때 하얗게 (S16-4)
        self.cam = [x, y, config.BOSSCAM_ZOOM]   # 카메라 초점 (월드)·배율 — 부드럽게 따라감
        self.quake = 0.0                     # 흔들림 세기 (px) — 공격마다 더해지고 점점 줄어듦
        self.glare = 0.0                     # 레이저 발사 순간 화면 번쩍임 (0~1)
        self.sparks = []                     # 기 모으기 빛 입자 [각도, 총구까지 거리, 속도]
        r = config.BOSS_R
        self.wall = CoreWall(x - r, y - r, r * 2, r * 2)
        self.home = (x, y)                   # 움직임: 집 둘레 타원 안에서 목적지를 골라 미끄러지듯
        self.goal = (x, y)
        self.move_t = config.BOSS_MOVE_FIRST
        self.portals = []                    # 원형 구멍들 (생긴 순서 — 뒤의 것이 위에)
        self.portal_t = config.PORTAL_FIRST
        self.pool = None                     # 구멍에 보여 줄 페이지 후보 (처음 필요할 때 지나온 사이트 문서로 만듦)
        self.bits = 0                        # 이번 페이즈에 구멍 속 링크를 먹은 수
        self.gold = None                     # 노란 과부하 링크 {'portal', 'dx', 'dy', 't'} (구멍 가운데에서의 자리)
        self.overload = None                 # 과부하 연출 {'t', 'x', 'y'} (노란 링크 자리 → 코어)
        self.defeated = False                # 마지막 과부하 (S16-5에서 파괴 연출)

    @classmethod
    def place(cls, page, others):
        return cls(config.SCREEN_W / 2, config.BOSS_Y)

    def active(self, camera):
        return True

    def speed(self):
        return config.SHOT_SPEED * (1 + config.BOSS_SPEEDUP * (self.phase - 1))   # 페이즈마다 빨라짐

    def watch(self, dt, body):
        head = body.segs[0]
        self.head = (head.x, head.y)
        # 카메라: 초점은 코어와 크롤러 사이(BOSSCAM_LEAN), 레이저를 겨누는 동안엔 조금 더 당겨짐 — 남은 거리의 일정 비율씩 따라감
        lean = config.BOSSCAM_LEAN
        want = [self.x + (head.x - self.x) * lean, self.y + (head.y - self.y) * lean, config.BOSSCAM_ZOOM]
        b = self.beam
        if b is not None:
            want[0] = self.x + (b['x'] - self.x) * 0.5                       # 겨누는 선 가운데로
            want[1] = self.y + (b['y'] - self.y) * 0.5
            if b['state'] == 'aim':                                          # 기를 모으는 동안 점점 다가감
                k = 1 - b['t'] / config.BEAM_AIM
                want[2] = config.BOSSCAM_ZOOM + (config.BOSSCAM_CHARGE_ZOOM - config.BOSSCAM_ZOOM) * k
            elif b['state'] == 'lock':
                want[2] = config.BOSSCAM_LOCK_ZOOM                            # 쏘기 직전: 가장 가까이
            elif b['state'] == 'fire':
                want[2] = config.BOSSCAM_FIRE_HOLD                            # 쏘는 동안: 원래 화면보다 뒤로 빠진 채
        k = min(1.0, config.BOSSCAM_SMOOTH * dt)
        for i in range(3):
            self.cam[i] += (want[i] - self.cam[i]) * k
        for v in self.vaccines:
            v[0].update(dt, head)                                    # 백신: 크롤러 둘레를 흔들흔들 → 멈춰 떨다 찌름

    # ── 매 프레임 ──
    def update(self, dt, footprints):
        self.spin += dt
        self.move(dt)
        self.update_portals(dt)
        self.flash = max(0.0, self.flash - dt)
        self.quake *= max(0.0, 1 - config.BOSSCAM_QUAKE_DECAY * dt)          # 흔들림이 잦아듦
        self.glare = max(0.0, self.glare - dt / config.BEAM_GLARE)
        for s in self.shots:
            s.update(dt)
        self.shots = [s for s in self.shots if not s.gone(config.SCREEN_H * 2)]
        self.update_spread(dt)
        self.update_beam(dt)
        for z in self.zones:
            if z[2] < config.ZONE_WARN <= z[2] + dt:
                self.shake(config.QUAKE_ZONE)                                # 격리 구역이 펑
            z[2] += dt
        self.zones = [z for z in self.zones if z[2] < config.ZONE_WARN + config.ZONE_POP + 0.3]
        for v in self.vaccines:
            v[1] -= dt
        self.vaccines = [v for v in self.vaccines if v[1] > 0]
        if self.burst:                                               # 조준 연사: 그 순간의 크롤러 쪽으로 한 발씩
            self.burst = [t - dt for t in self.burst]
            while self.burst and self.burst[0] <= 0:
                self.burst.pop(0)
                self.fire(math.atan2(self.head[1] - self.y, self.head[0] - self.x), kind='pill')
        if self.phase >= 3:                                          # 회전 나선: 두 갈래가 돌며 계속 뿜음
            self.spiral += config.BOSS_SPIRAL_TURN * dt
            self.spiral_t -= dt
            if self.spiral_t <= 0:
                self.spiral_t = config.BOSS_SPIRAL_GAP
                for k in (0, math.pi):
                    self.fire(self.spiral + k, 0.7, kind='shard')
        self.timer -= dt
        if self.timer <= 0:
            self.timer = config.BOSS_FIRE / (1 + 0.2 * (self.phase - 1))
            attacks = config.BOSS_ATTACKS[self.phase - 1]
            self.attack(attacks[self.turn % len(attacks)])
            self.turn += 1

    def move(self, dt):
        # 보스 움직임: BOSS_MOVE_GAP마다 집 둘레 타원 안의 새 목적지 → 부드럽게 미끄러짐. 레이저를 겨누는 동안은 멈춤
        if self.beam is not None:
            return
        self.move_t -= dt
        if self.move_t <= 0:
            self.move_t = config.BOSS_MOVE_GAP * random.uniform(0.8, 1.2)
            a = random.uniform(0, 2 * math.pi)
            k = random.uniform(0.4, 1.0)
            self.goal = (self.home[0] + math.cos(a) * config.BOSS_ROAM[0] * k, self.home[1] + math.sin(a) * config.BOSS_ROAM[1] * k)
        k = min(1.0, config.BOSS_GLIDE * dt)
        self.x += (self.goal[0] - self.x) * k
        self.y += (self.goal[1] - self.y) * k
        r = config.BOSS_R
        self.wall.x, self.wall.y = self.x - r, self.y - r       # 몸통 벽도 같이

    def lure(self):
        # 자물쇠 고리의 틈이 향할 곳: 노란 과부하 링크 → 없으면 가장 새 구멍 → 없으면 크롤러
        if self.gold is not None:
            return self.gold_pos()
        if self.portals:
            p = self.portals[-1]
            return p.cx, p.cy
        return self.head

    # ── 구멍 · 과부하 ──
    def make_pool(self):
        # 지나온 사이트(config.PORTAL_SITES)의 문서들을 그 사이트 모양 페이지로 — 링크가 있는 문서만
        from world.stage import Page, load_site, LAYOUTS           # 여기서 가져옴 (stage → boss 순환 import 피하기)
        self.pool = []
        for sid in config.PORTAL_SITES:
            site = load_site(sid)
            for title, doc in site['docs'].items():
                self.pool.append((doc, set(site['docs']), LAYOUTS[doc.get('layout', site['layout'])]))
        random.shuffle(self.pool)
        self.pages = {}

    def open_portal(self):
        # 새 구멍: 아레나 안 무작위 자리, 안에는 무작위 문서의 링크 하나 둘레
        if self.pool is None:
            self.make_pool()
        doc, titles, layout = random.choice(self.pool)
        if doc['title'] not in self.pages:
            from world.stage import Page
            self.pages[doc['title']] = Page(doc, titles, layout)
        page = self.pages[doc['title']]
        links = [l for l in page.links if not page.groups[l[6]]['eaten']] or page.links
        if not links:
            return
        lx, ly, lw, lh = links[random.randrange(len(links))][:4]
        cx = random.uniform(*config.PORTAL_AREA[0])
        cy = random.uniform(*config.PORTAL_AREA[1])
        self.portals.append(Portal(cx, cy, page, lx + lw / 2, ly + lh / 2))

    def update_portals(self, dt):
        self.portal_t -= dt
        if self.portal_t <= 0 and len(self.portals) < config.PORTAL_MAX and self.overload is None:
            self.portal_t = config.PORTAL_GAP * random.uniform(0.8, 1.2)
            self.open_portal()
        for p in self.portals:
            p.update(dt)
        if self.gold is not None and self.gold['portal'].gone():        # 노란 링크가 있던 구멍이 닫히면 가장 새 구멍으로 옮김
            self.place_gold()
        self.portals = [p for p in self.portals if not p.gone()]
        if self.gold is not None:
            self.gold['t'] += dt
        if self.overload is not None:
            self.overload['t'] += dt
            if self.overload['t'] >= config.OVERLOAD_TIME:
                self.overload = None

    def top_portal(self, x, y):
        # (x, y)를 덮고 있는 가장 위 구멍 (나중에 생긴 것이 위)
        for p in reversed(self.portals):
            if p.contains(x, y):
                return p
        return None

    def eat_at(self, x, y):
        # 발이 (x, y)에 착지: 가장 위 구멍 속 페이지의 링크를 먹으면 → 날아갈 글자 조각들 [(x, y, 글, 크기)] (아레나 좌표), 아니면 None
        p = self.top_portal(x, y)
        if p is None:
            return None
        group = p.page.eat_at(*p.to_page(x, y))
        if group is None:
            return None
        p.dirty, p.redraw = True, config.COLLECT_FX_TIME
        lids = [lid for lid, g in p.page.groups.items() if g is group]
        sizes = {item[7]: item[6] for item in p.page.items if item[0] == 'link'}
        pieces = [(*p.to_arena(lx, ly), text, sizes.get(lid, 15)) for lx, ly, w, h, text, target, lid in p.page.links if lid in lids]
        if not self.defeated and self.overload is None:
            self.bits += 1
            if self.bits >= self.need() and self.gold is None:
                self.place_gold()                                       # 다 모았음: 노란 과부하 링크가 생김
        return pieces

    def need(self):
        return config.OVERLOAD_BITS[min(self.phase, len(config.OVERLOAD_BITS)) - 1]

    def place_gold(self):
        # 노란 링크: 가장 새(큰) 구멍 가운데 근처에. 구멍이 없으면 새로 염
        live = [p for p in self.portals if p.state in ('open', 'stay')]
        if not live:
            self.open_portal()
            live = self.portals[-1:]
        if not live:
            self.gold = None
            return
        p = live[-1]
        p.keep = True                                               # 밟을 때까지 이 구멍은 안 닫힘
        a = random.uniform(0, 2 * math.pi)
        self.gold = {'portal': p, 'dx': math.cos(a) * 40, 'dy': math.sin(a) * 30, 't': 0.0}

    def gold_pos(self):
        g = self.gold
        return g['portal'].cx + g['dx'], g['portal'].cy + g['dy']

    def gold_rect(self):
        x, y = self.gold_pos()
        w = text_width(config.OVERLOAD_TEXT, 18, 'bold')
        return x - w / 2 - 8, y - 14, w + 16, 30

    def step_gold(self, x, y):
        # 발이 노란 링크를 밟음 → 과부하! (페이즈 +1, 탄 모두 지움, 연출) — 마지막이면 defeated
        if self.gold is None:
            return False
        rx, ry, rw, rh = self.gold_rect()
        if not (rx <= x <= rx + rw and ry <= y <= ry + rh):
            return False
        gx, gy = self.gold_pos()
        self.gold['portal'].keep = False
        self.gold = None
        self.overload = {'t': 0.0, 'x': gx, 'y': gy}
        self.shots, self.burst, self.warn, self.beam, self.zones = [], [], None, None, []
        self.flash = config.OVERLOAD_TIME
        self.shake(config.QUAKE_OVERLOAD)
        self.bits = 0
        if self.phase >= config.BOSS_PHASES:
            self.defeated = True
        else:
            self.phase += 1
        self.timer = config.OVERLOAD_TIME + 1.0                       # 연출 동안은 공격 쉼
        return True

    def attack(self, kind):
        hx, hy = self.head
        if kind == 'spread':
            # 자물쇠 고리: 노란 과부하 링크(없으면 가장 새 구멍) 쪽만 틈(GAP)을 남기고 나머지 둘레에 고르게 — 탄막이 갈 길을 열어 줌
            n = config.BOSS_SPREAD + 2 * (self.phase - 1)
            nx, ny = self.lure()
            toward = math.atan2(ny - self.y, nx - self.x)
            gap = config.SPREAD_GAP[self.phase - 1]                  # 틈 너비 (라디안) — 페이즈마다 좁아짐
            arc = 2 * math.pi - gap
            self.warn = [config.BOSS_WARN, [toward + gap / 2 + arc * (k + 0.5) / n for k in range(n)]]
        elif kind == 'burst':
            self.burst = [config.BOSS_WARN + k * config.BOSS_BURST_GAP for k in range(config.BOSS_BURST + self.phase - 2)]
        elif kind == 'beam' and self.beam is None:
            self.beam = {'state': 'aim', 't': config.BEAM_AIM, 'x': hx, 'y': hy}
        elif kind == 'zone':
            self.zones.append([hx, hy, 0.0])
        elif kind == 'vaccine' and len(self.vaccines) < config.BOSS_VACCINES * 2:
            from world.shop_enemies import Vaccine                  # 여기서 가져옴 (stage → boss → shop_enemies 순환 import 피하기)
            for k in range(config.BOSS_VACCINES):
                a = random.uniform(0, 2 * math.pi)
                self.vaccines.append([Vaccine(self.x + math.cos(a) * (config.BOSS_R + 30), self.y + math.sin(a) * (config.BOSS_R + 30)),
                                      config.BOSS_VAC_LIFE])

    def update_spread(self, dt):
        if self.warn is not None:                                    # 경고가 끝나면 그 방향들로 발사
            self.warn[0] -= dt
            if self.warn[0] <= 0:
                for a in self.warn[1]:
                    self.fire(a, kind='lock')                          # 자물쇠: 나갔다가 멈칫하고 돌아옴
                self.warn = None
                self.shake(config.QUAKE_SPREAD)

    def update_beam(self, dt):
        # 조준 레이저: aim(조준점이 크롤러를 따라감) → lock(조준점 멈춤, 가는 선 깜빡임) → fire(굵은 빔) → 끝
        b = self.beam
        if b is None:
            return
        b['t'] -= dt
        if b['state'] in ('aim', 'lock'):                                    # 기 모으기: 총구 둘레에서 빛 입자가 빨려 들어감
            rate = config.CHARGE_RATE * (2.0 if b['state'] == 'lock' else 1.0)
            b['spawn'] = b.get('spawn', 0.0) + rate * dt
            while b['spawn'] >= 1:
                b['spawn'] -= 1
                self.sparks.append([random.uniform(0, 2 * math.pi), random.uniform(*config.CHARGE_FROM), 0.0])
        for sp in self.sparks:                                               # [각도, 거리, 속도] — 점점 빨라지며 안으로
            sp[2] += config.CHARGE_ACCEL * dt
            sp[1] -= sp[2] * dt
        self.sparks = [sp for sp in self.sparks if sp[1] > 4]
        if b['state'] == 'aim':
            hx, hy = self.head
            k = min(1.0, config.BEAM_FOLLOW * dt)                    # 조준점이 크롤러를 살짝 늦게 따라감
            b['x'] += (hx - b['x']) * k
            b['y'] += (hy - b['y']) * k
            if b['t'] <= 0:
                b['state'], b['t'] = 'lock', config.BEAM_LOCK
        elif b['state'] == 'lock' and b['t'] <= 0:
            b['state'], b['t'] = 'fire', config.BEAM_FIRE
            self.shake(config.QUAKE_BEAM)                                    # 빔: 카메라가 확 뒤로 빠지며 크게 흔들리고 화면이 번쩍
            self.cam[2] = config.BOSSCAM_FIRE_ZOOM
            self.glare = 1.0
            self.sparks = []
        elif b['state'] == 'fire':
            self.shake(config.QUAKE_BEAM_HOLD)                               # 쏘는 동안 계속 웅웅 떨림
            if b['t'] <= 0:
                b['state'], b['t'] = 'fade', config.BEAM_FADE                # 깜빡이며 서서히 꺼짐 (이때는 안 맞음)
        elif b['state'] == 'fade' and b['t'] <= 0:
            self.beam = None

    def beam_end(self):
        # 빔 방향과 끝점: 코어에서 조준점을 지나 화면 끝까지
        b = self.beam
        a = math.atan2(b['y'] - self.y, b['x'] - self.x)
        return a, self.x + math.cos(a) * 1600, self.y + math.sin(a) * 1600

    def shake(self, amount):
        self.quake = max(self.quake, amount)

    def cam_view(self):
        # 보스 카메라 값: 초점 (월드 x, y) · 배율 · 흔들림 (ox, oy) — 두 sin을 다른 빠르기로 섞어 상하좌우로
        q = self.quake
        return (self.cam[0], self.cam[1], self.cam[2],
                q * math.sin(self.spin * 47), q * math.cos(self.spin * 39))

    def fire(self, angle, k=1.0, kind='pill'):
        r = config.BOSS_R + 6
        shot = Shot(self.x + math.cos(angle) * r, self.y + math.sin(angle) * r, angle, self.speed() * k, kind, self)
        shot.dist = r
        self.shots.append(shot)

    # ── 판정 ──
    def hits(self):
        # 맞히는 원들 [(x, y, r, 무엇)]: 격리 탄 · 빔(선을 따라 원을 촘촘히) · 펑 하는 격리 구역
        out = [(s.x, s.y, config.SHOT_R, s) for s in self.shots]
        if self.beam is not None and self.beam['state'] == 'fire':
            a, ex, ey = self.beam_end()
            step = config.BEAM_W * 0.8
            for k in range(int(1600 / step)):
                d = config.BOSS_R + k * step
                out.append((self.x + math.cos(a) * d, self.y + math.sin(a) * d, config.BEAM_W / 2, self))
        for x, y, t in self.zones:
            if config.ZONE_WARN <= t < config.ZONE_WARN + config.ZONE_POP:
                out.append((x, y, config.ZONE_R, self))
        return out

    def stabbing(self):
        return [v[0] for v in self.vaccines if v[0].state == 'dash']

    def walls(self):
        return [self.wall]

    # ── 그리기 ──
    def draw_portals(self, camera):
        # 구멍들 (생긴 순서대로 — 나중 것이 위에 덮임) + 노란 과부하 링크
        for p in self.portals:
            p.draw(camera)
        if self.gold is not None:
            x, y = self.gold_pos()
            rx, ry, rw, rh = self.gold_rect()
            pulse = 0.5 + 0.5 * math.sin(self.gold['t'] * 6)
            blend_add(True)
            glow_dot(x, y - camera.y, 70 + 15 * pulse, (255, 200, 40), 0.9)
            blend_add(False)
            fill_rect(rx, ry - camera.y, rw, rh, (40, 30, 0), 0.85)
            draw_rect(rx, ry - camera.y, rw, rh, 2, (255, 210, 60))
            draw_static_text(rx + 8, ry - camera.y + 6, config.OVERLOAD_TEXT, 18, (255, 220, 80), 1.0, 'bold')

    def draw_overload(self, camera):
        # 과부하 연출: 노란 링크 자리에서 코어로 노란 전류가 지그재그로 꽂히고, 코어가 하얗게 터지며 금이 감
        o = self.overload
        if o is None:
            return
        k = o['t'] / config.OVERLOAD_TIME
        sx, sy = o['x'], o['y'] - camera.y
        cx, cy = self.x, self.y - camera.y
        blend_add(True)
        if k < 0.5:
            u = k / 0.5                                                   # 전류가 코어까지 뻗어 감
            ex, ey = sx + (cx - sx) * u, sy + (cy - sy) * u
            pts = [(sx, sy)]
            for i in range(1, 9):
                t = i / 9
                px, py = sx + (ex - sx) * t, sy + (ey - sy) * t
                pts.append((px + random.uniform(-14, 14), py + random.uniform(-14, 14)))
            pts.append((ex, ey))
            for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                glow_line(x1, y1, x2, y2, 4, (255, 210, 60), 1.0)
                draw_line(x1, y1, x2, y2, 2, (255, 255, 220))
        glow_dot(cx, cy, config.BOSS_R * (1.5 + 2.5 * k), (255, 230, 150), 1.4 * (1 - k))
        blend_add(False)
        r = config.BOSS_R
        for i in range(5):                                                # 금: 코어에서 뻗는 흰 선
            ang = i * 1.256 + 0.4
            draw_line(cx, cy, cx + math.cos(ang) * r * (0.6 + 0.4 * k), cy + math.sin(ang) * r * (0.6 + 0.4 * k), 2, (40, 40, 40), 1 - k * 0.5)

    def draw(self, camera):
        self.draw_portals(camera)
        sx, sy = self.x, self.y - camera.y
        r = config.BOSS_R
        if self.warn is not None:                                    # 쏠 방향: 빨간 선이 깜빡이며 굵어짐
            k = 1 - self.warn[0] / config.BOSS_WARN
            for a in self.warn[1]:
                draw_line(sx + math.cos(a) * r, sy + math.sin(a) * r, sx + math.cos(a) * (r + 160 * k + 40),
                          sy + math.sin(a) * (r + 160 * k + 40), 2 + 3 * k, RED, 0.3 + 0.6 * k)
        if self.burst:                                               # 조준 연사 예고: 코어 앞에 크롤러 쪽 주황 화살
            a = math.atan2(self.head[1] - self.y, self.head[0] - self.x)
            for k in (1, 2):
                draw_line(sx + math.cos(a) * (r + 14 * k), sy + math.sin(a) * (r + 14 * k),
                          sx + math.cos(a) * (r + 14 * k + 8), sy + math.sin(a) * (r + 14 * k + 8), 4, (255, 180, 60))
        for k in range(12):                                          # 바깥 고리: 흰 마디 12개가 돈다
            a = self.spin * (0.6 + 0.3 * self.phase) + k * math.pi / 6
            fill_rect_rotated(sx + math.cos(a) * (r + 18), sy + math.sin(a) * (r + 18), 22, 10, a + math.pi / 2,
                              WHITE if k % 3 else RED)
        fill_rect_rotated(sx, sy, r * 1.5, r * 1.5, math.pi / 4, STEEL)         # 방패 (마름모)
        fill_rect_rotated(sx, sy, r * 1.3, r * 1.3, math.pi / 4, WHITE)
        draw_rect_rotated(sx, sy, r * 1.5, r * 1.5, math.pi / 4, 2, (90, 100, 115))
        pulse = 0.7 + 0.3 * math.sin(self.spin * (3 + self.phase))
        fill_rect(sx - r * 0.42, sy - r * 0.42, r * 0.84, r * 0.84, RED, pulse)   # 빨간 코어
        ex = sx + math.sin(self.spin * 1.7) * r * 0.32                  # 스캔 선: 좌우로 훑음
        draw_line(ex, sy - r * 0.4, ex, sy + r * 0.4, 2, WHITE, 0.9)
        if self.flash > 0:
            fill_rect_rotated(sx, sy, r * 1.6, r * 1.6, math.pi / 4, WHITE, min(1.0, self.flash / config.BOSS_FLASH))
        self.draw_attacks(camera)
        self.draw_overload(camera)

    def draw_attacks(self, camera):
        # 탄 · 빔 · 격리 구역 · 백신 (추격 페이지의 어둠 위에서도 이것만 그림)
        for x, y, t in self.zones:
            zx, zy = x, y - camera.y
            if t < config.ZONE_WARN:                                 # 고리가 줄어들며 깜빡임 + '격리'
                k = t / config.ZONE_WARN
                draw_circle(zx, zy, config.ZONE_R + 60 * (1 - k), 2, RED, 0.4 + 0.6 * k)
                draw_circle(zx, zy, config.ZONE_R, 1, RED, 0.35)
                draw_static_text(zx - text_width('격리', 13, 'bold') / 2, zy - 8, '격리', 13, RED, 0.5 + 0.5 * k, 'bold')
            else:                                                    # 펑: 하얀 원이 퍼지며 사라짐
                k = min(1.0, (t - config.ZONE_WARN) / (config.ZONE_POP + 0.3))
                fill_circle(zx, zy, config.ZONE_R * (0.8 + 0.4 * k), WHITE, 0.7 * (1 - k))
                draw_circle(zx, zy, config.ZONE_R * (0.8 + 0.4 * k), 3, RED, 1 - k)
        b = self.beam
        if b is not None:
            bx, by = b['x'], b['y'] - camera.y
            if b['state'] == 'aim':                                  # 조준점: 크롤러를 따라오는 빨간 고리 + 도는 십자
                draw_circle(bx, by, 22, 2, RED, 0.8)
                for a in range(4):
                    ang = a * math.pi / 2 + self.spin * 2
                    draw_line(bx + math.cos(ang) * 14, by + math.sin(ang) * 14, bx + math.cos(ang) * 30, by + math.sin(ang) * 30, 2, RED, 0.8)
            a, ex, ey = self.beam_end()
            cx, cy = self.x, self.y - camera.y
            mx, my = cx + math.cos(a) * config.BOSS_R, cy + math.sin(a) * config.BOSS_R   # 총구 (코어 가장자리)
            blend_add(True)                                          # 빛은 '더하기'로 — 겹칠수록 밝아짐
            if b['state'] in ('aim', 'lock'):
                # 기 모으기: 빛 입자가 꼬리를 끌며 총구로 빨려 들어가고, 총구 빛덩이가 점점 커짐
                charge = 1 - b['t'] / config.BEAM_AIM if b['state'] == 'aim' else 1.0
                for ang, dist, spd in self.sparks:
                    px, py = mx + math.cos(ang) * dist, my + math.sin(ang) * dist
                    tail = min(dist, 6 + spd * 0.05)
                    draw_line(px, py, px - math.cos(ang) * tail, py - math.sin(ang) * tail, 2, (255, 120, 110), 0.8)
                glow_dot(mx, my, 18 + 40 * charge, (255, 80, 70), 0.6 + 0.6 * charge)
            if b['state'] == 'lock':
                # 쏘기 직전: 아주 얇은 빛줄기 (1px 흰 심지 + 옅은 번짐), 살짝 떨림
                k = 1 - b['t'] / config.BEAM_LOCK
                flick = 0.75 + 0.25 * math.sin(b['t'] * 90)
                glow_line(mx, my, ex, ey - camera.y, 1.5 + 2 * k, (255, 90, 80), 0.6 * flick)
                draw_line(mx, my, ex, ey - camera.y, 1, (255, 240, 240), flick)
            elif b['state'] == 'fire':
                # 빔: 부드러운 번짐 여러 겹 + 하얀 심지, 총구 빛덩이 — 처음 0.15초에 가장 굵게 터졌다가 일렁이며 유지
                u = b['t'] / config.BEAM_FIRE                        # 1 → 0
                burst = max(0.0, (u - 0.83) / 0.17)                  # 처음 순간만 1 → 0
                wave = 1 + 0.06 * math.sin(self.spin * 40)           # 일렁임
                w = config.BEAM_W * (1 + 0.35 * burst) * wave
                glow_line(mx, my, ex, ey - camera.y, w, (255, 70, 60), 1.0)
                draw_line(mx, my, ex, ey - camera.y, w * 0.45, (255, 245, 245), 0.95)
                glow_dot(mx, my, 80 * (1 + 0.4 * burst) * wave, (255, 120, 100), 1.2)
            elif b['state'] == 'fade':
                # 꺼짐: 깜빡깜빡 끊기며 가늘어지고 흐려짐 (꺼진 프레임이 점점 많아짐)
                k = 1 - b['t'] / config.BEAM_FADE                    # 0 → 1
                if math.sin(self.spin * 70) > k * 1.6 - 0.8:          # 끝으로 갈수록 켜진 프레임이 줄어듦
                    w = config.BEAM_W * (1 - 0.8 * k)
                    glow_line(mx, my, ex, ey - camera.y, w, (255, 70, 60), 1 - k)
                    draw_line(mx, my, ex, ey - camera.y, max(1, w * 0.4), (255, 245, 245), 0.9 * (1 - k))
                    glow_dot(mx, my, 60 * (1 - 0.6 * k), (255, 120, 100), 1 - k)
            blend_add(False)
            if b['state'] == 'lock':
                draw_circle(bx, by, 22, 2, (255, 200, 200), 0.6)
        for v in self.vaccines:
            v[0].draw(camera)
        for s in self.shots:
            s.draw(camera)

    def draw_backdrop(self, dst, scale):
        # 카메라가 원래 화면보다 뒤로 빠졌을 때(scale < 1) 화면 바깥 자리: 아레나 바닥과 격자를 이어 그려 방이 넓어 보이게
        dl, dt, dw, dh = dst
        fill_rect(0, 0, config.SCREEN_W, config.SCREEN_H, (12, 15, 20))
        bottom = config.SCREEN_H - dt - dh                          # 텍스처 아래 가장자리의 화면 y (pico 기준)
        step = 40 * scale
        x = dl % step
        while x < config.SCREEN_W:
            draw_line(x, 0, x, config.SCREEN_H, 1, GRID)
            x += step
        y = bottom % step
        while y < config.SCREEN_H:
            draw_line(0, y, config.SCREEN_W, y, 1, GRID)
            y += step

    def draw_glare(self):
        # 빔 순간 화면 전체가 옅게 번쩍 (빛번짐) — 카메라 밖(화면 좌표)에 그림
        if self.glare > 0:
            fill_rect(0, 0, config.SCREEN_W, config.SCREEN_H, (255, 235, 235), config.BEAM_GLARE_ALPHA * self.glare)

    def draw_warn(self, camera):
        # 추격 페이지(암흑)에서도 공격과 경고는 보임 (S16-5)
        self.draw_attacks(camera)

    def draw_panel(self, total=3):
        # 화면 아래 가운데 보스 패널: 이름 + 보호 단계 칸 (과부하로 깨진 칸은 금 간 회색) — 탄과 헷갈리지 않게 화면에 고정
        w = 420
        x, y = (config.SCREEN_W - w) / 2, config.BOSS_PANEL_Y
        fill_rect(x, y, w, 36, (20, 8, 10), 0.85)
        draw_rect(x, y, w, 36, 1, RED, 0.8)
        draw_static_text(x + 12, y + 11, 'ANTIVIRUS.CORE', 13, RED, 1.0, 'bold')
        draw_static_text(x + 140, y + 11, '보호 단계', 12, (220, 180, 180))
        need = self.need()
        msg = '과부하 링크!' if self.gold is not None else '데이터 %d/%d' % (min(self.bits, need), need)
        mw = text_width(msg, 13, 'bold') + 20
        fill_rect(x + w + 4, y, mw, 36, (8, 12, 18), 0.85)                   # 구멍 위에서도 읽히게 어두운 바탕
        draw_static_text(x + w + 14, y + 11, msg, 13, (255, 220, 80) if self.gold is not None else (150, 230, 255), 1.0, 'bold')
        cw = (w - 220 - 8) / total
        for k in range(total):
            cx = x + 210 + k * (cw + 4)
            alive = k >= self.phase - 1                             # 지금 단계와 남은 단계는 빨강, 깨진 단계는 회색
            fill_rect(cx, y + 9, cw, 18, RED if alive else (70, 70, 75), 0.9 if alive else 0.6)
            if not alive:
                draw_line(cx + 4, y + 11, cx + cw - 4, y + 25, 2, (30, 30, 30))
