# 메일 사이트 적 (S15-5) — 스팸 봇 무리(뱀처럼 쫓아오는 봉투 행렬) · 첨부파일 폭탄(퍼지는 충격파)
# 피싱 링크는 낚시 링크 표기([[~주소|글]])를 그대로 쓰고, 물렸을 때 동작(낚싯줄에 끌려다님)만 play_mode에서 다르게 한다.
import math
import random

import config
import sound
from world import texts
from ui.draw import fill_rect, draw_rect, draw_line, draw_circle, fill_circle, draw_static_text, text_width

ENV = (236, 236, 236)        # 봉투
SPAM_RED = (234, 67, 53)
NAMES = ['당첨안내', 'No-Reply', '부자되기', '무료쿠폰', '긴급알림', '대출상담', '특가마감', '본인확인']


class SpamTrain:
    # 봉투 행렬 하나: 화면 가장자리 경고(화살표) → 맨 앞 봉투가 크롤러 쪽으로 천천히 방향을 틀며 쫓음,
    # 뒤 봉투들은 맨 앞이 지나간 길을 그대로 따라감 → SPAM_CHASE초 뒤엔 곧장 나가 버림
    def __init__(self, x, y, heading, n):
        self.x, self.y, self.heading = x, y, heading        # 맨 앞 봉투 (월드 좌표), 진행 방향 (라디안)
        self.n = n
        self.path = [(x, y)]                                # 맨 앞이 지나간 자리 (최근 것이 끝)
        self.state, self.t = 'warn', 0.0
        self.stop = 0.0                                     # SPIKE로 멈춘 시간

    def update(self, dt, head_x, head_y):
        self.t += dt
        if self.state == 'warn':
            if self.t >= config.SPAM_WARN:
                self.state, self.t = 'chase', 0.0
            return
        if self.stop > 0:
            self.stop -= dt
            return
        if self.state == 'chase':
            want = math.atan2(head_y - self.y, head_x - self.x)
            diff = (want - self.heading + math.pi) % (2 * math.pi) - math.pi   # -π ~ π 로 맞춘 각도 차
            turn = config.SPAM_TURN * dt
            self.heading += max(-turn, min(turn, diff))         # 한 프레임에 SPAM_TURN·dt 까지만 돎 → 급하게 못 꺾음
            if self.t >= config.SPAM_CHASE:
                self.state, self.t = 'leave', 0.0
        self.x += math.cos(self.heading) * config.SPAM_SPEED * dt
        self.y += math.sin(self.heading) * config.SPAM_SPEED * dt
        self.path.append((self.x, self.y))
        need = int(self.n * config.SPAM_GAP / max(1.0, config.SPAM_SPEED * dt)) + 4
        if len(self.path) > need:
            del self.path[:len(self.path) - need]

    def bodies(self):
        # 봉투 n개의 자리: 맨 앞에서 길을 따라 SPAM_GAP 간격으로 거슬러 올라감
        pts, want, walked = [(self.x, self.y)], config.SPAM_GAP, 0.0
        for (x1, y1), (x2, y2) in zip(reversed(self.path[:-1]), reversed(self.path[1:])):
            walked += math.hypot(x2 - x1, y2 - y1)
            if walked >= want:
                pts.append((x1, y1))
                want += config.SPAM_GAP
                if len(pts) == self.n:
                    break
        return pts

    def gone(self, cam_y):
        # 나가는 중에 봉투가 모두 화면 밖 (여유 120px)
        if self.state != 'leave' or self.t < 0.5:
            return False
        view_h = config.SCREEN_H - config.HUD_BAR_H
        return all(x < -120 or x > config.SCREEN_W + 120 or y < cam_y - 120 or y > cam_y + view_h + 120 for x, y in self.bodies())

    def draw(self, camera):
        if self.state == 'warn':
            # 들어올 가장자리에 빨간 봉투 표시 + 들어오는 쪽 화살표 (깜빡임)
            blink = 0.35 + 0.65 * (math.sin(self.t * 26) > 0)
            sx = max(24, min(config.SCREEN_W - 24, self.x))
            sy = max(24, min(config.SCREEN_H - config.HUD_BAR_H - 24, self.y - camera.y))
            draw_envelope(sx, sy, 1.2, SPAM_RED, blink)
            ax, ay = math.cos(self.heading), math.sin(self.heading)
            for k in (1, 2):
                draw_line(sx + ax * 20 * k, sy + ay * 20 * k, sx + ax * (20 * k + 10), sy + ay * (20 * k + 10), 3, SPAM_RED, blink)
            return
        pts = self.bodies()
        for i, (x, y) in enumerate(reversed(pts)):           # 뒤에서부터 그려 맨 앞이 위로
            draw_envelope(x, y - camera.y, 1.0, ENV, 1.0 if self.stop <= 0 else 0.6)
        x, y = pts[0]
        draw_static_text(x - 14, y - camera.y + 14, 'SPAM', 10, SPAM_RED, 1.0, 'bold')


def draw_envelope(x, y, k, color, a):
    # 봉투: 사각형 + V자 덮개 (가운데 (x, y), 크기 배율 k)
    w, h = 28 * k, 19 * k
    fill_rect(x - w / 2, y - h / 2, w, h, color, a)
    draw_rect(x - w / 2, y - h / 2, w, h, 1, (80, 80, 80), a)
    draw_line(x - w / 2, y + h / 2, x, y - 1, 2, SPAM_RED, a)
    draw_line(x, y - 1, x + w / 2, y + h / 2, 2, SPAM_RED, a)


class SpamSwarm:
    # 스팸 봇 무리 (한 문서에 n개 = 동시에 오는 행렬 수). SPAM_PERIOD마다 화면 가장자리 한 곳에서 행렬 하나
    def __init__(self, count):
        self.count = count
        self.trains = []
        self.timer = config.SPAM_FIRST
        self.cam_y = 0.0
        self.head = (config.SCREEN_W / 2, 0.0)

    @classmethod
    def place(cls, page, others):
        for e in others:
            if isinstance(e, SpamSwarm):
                e.count += 1                                 # 두 번째부터는 같은 무리에 행렬 수만 더함
                return None
        return cls(1)

    def active(self, camera):
        return True

    def view(self, camera):
        self.cam_y = camera.y

    def watch(self, dt, body):
        head = body.segs[0]
        self.head = (head.x, head.y)
        self.timer -= dt
        alive = [t for t in self.trains if t.state != 'leave']
        if self.timer <= 0 and len(alive) < self.count:
            self.timer = config.SPAM_PERIOD * random.uniform(0.8, 1.2)
            self.trains.append(self.spawn(head.x, head.y))
            sound.play('warn')                                       # 스팸 행렬 경고
        for t in self.trains:
            t.update(dt, head.x, head.y)
        self.trains = [t for t in self.trains if not t.gone(self.cam_y)]

    def spawn(self, hx, hy):
        # 화면 왼쪽·오른쪽·아래 가장자리 중 한 곳, 크롤러를 향한 방향으로 들어옴
        view_h = config.SCREEN_H - config.HUD_BAR_H
        side = random.choice(('left', 'right', 'bottom', 'top'))
        if side == 'left':
            x, y = -20, self.cam_y + random.uniform(80, view_h - 80)
        elif side == 'right':
            x, y = config.SCREEN_W + 20, self.cam_y + random.uniform(80, view_h - 80)
        elif side == 'bottom':
            x, y = random.uniform(120, config.SCREEN_W - 120), self.cam_y - 20
        else:
            x, y = random.uniform(120, config.SCREEN_W - 120), self.cam_y + view_h + 20
        return SpamTrain(x, y, math.atan2(hy - y, hx - x), random.randint(config.SPAM_MIN, config.SPAM_MAX))

    def update(self, dt, footprints):
        pass

    def hits(self):
        # 맞히는 원들 [(x, y, r, 행렬)] — 쫓거나 나가는 중인 행렬의 봉투 전부
        return [(x, y, config.SPAM_R, t) for t in self.trains if t.state != 'warn' for x, y in t.bodies()]

    def stun(self, x, y, r, time):
        # SPIKE: 반경 안에 봉투가 있는 행렬은 멈춤
        hit = False
        for t in self.trains:
            if t.state != 'warn' and any(math.hypot(bx - x, by - y) <= r for bx, by in t.bodies()):
                t.stop = time
                hit = True
        return hit

    def draw(self, camera):
        for t in self.trains:
            t.draw(camera)

    def draw_warn(self, camera):
        # 암흑 모드: 들어올 가장자리 경고는 어둠 위에, 맨 앞 봉투는 빨간 점으로
        for t in self.trains:
            if t.state == 'warn':
                t.draw(camera)
            else:
                fill_rect(t.x - 3, t.y - camera.y - 3, 6, 6, SPAM_RED, 0.8)


class AttachBomb:
    # 첨부파일 폭탄 (메일 읽기 화면): 첨부 하나가 사실 '.exe' — 쉬었다가 실행 게이지가 차면(경고) 그 자리에서 둥근 충격파가 퍼짐.
    # 고리가 지나가는 순간 고리에 닿은 마디·다리가 맞음 → WAVE로 고리를 뛰어넘거나, 고리가 닿기 전에 멀리 벗어남
    def __init__(self, rect):
        self.x, self.y, self.w, self.h = rect                # 첨부 그림 자리
        self.cx, self.cy = self.x + self.w / 2, self.y + self.h / 2
        self.state, self.t = 'rest', config.BOMB_FIRST
        self.r = 0.0

    @classmethod
    def place(cls, page, others):
        cards = [it for it in page.items if it[0] == 'image' and it[5] < 300]   # 첨부 카드 그림 (작은 그림)
        if not cards:
            return None
        it = random.choice(cards)
        return cls((it[3], it[4], it[5], it[6]))

    def active(self, camera):
        return True

    def update(self, dt, footprints):
        self.t -= dt
        if self.state == 'blast':
            self.r += config.BOMB_SPEED * dt
            if self.r >= config.BOMB_MAX:
                self.state, self.t = 'rest', config.BOMB_REST * random.uniform(0.8, 1.2)
        elif self.t <= 0:
            if self.state == 'rest':
                self.state, self.t = 'arm', config.BOMB_ARM
                sound.play('error')                                  # .exe 실행 게이지 시작
            else:
                self.state, self.r = 'blast', 0.0

    def ring(self):
        # 맞히는 고리 (가운데 x, y, 반지름, 두께) — 퍼지는 중에만
        return (self.cx, self.cy, self.r, config.BOMB_BAND) if self.state == 'blast' else None

    def draw(self, camera):
        sx, sy = self.x, self.y - camera.y
        # 첨부 카드 위에 '.exe' 딱지 (늘 보임 — 알아볼 수 있게)
        fill_rect(sx + self.w - 46, sy + self.h - 20, 42, 16, (200, 40, 40))
        draw_static_text(sx + self.w - 41, sy + self.h - 18, '.exe', 11, (255, 255, 255), 1.0, 'bold')
        if self.state == 'arm':
            k = 1 - self.t / config.BOMB_ARM                  # 실행 게이지: 카드 테두리가 빨갛게 차오름 + 깜빡이는 경고 원
            draw_rect(sx - 3, sy - 3, self.w + 6, self.h + 6, 3, (240, 70, 70), 0.4 + 0.6 * k)
            fill_rect(sx, sy + self.h + 6, self.w * k, 5, (240, 70, 70))          # 카드 위쪽에 실행 게이지·글
            draw_static_text(sx, sy + self.h + 14, texts.get('mail', 'bomb_running', '실행 중... %d%%') % int(k * 100), 12, (240, 70, 70), 1.0, 'bold')
            blink = 0.25 + 0.35 * (math.sin(self.t * 30) > 0)
            draw_circle(self.cx, self.cy - camera.y, config.BOMB_MAX, 1, (240, 70, 70), blink * 0.5)   # 닿을 수 있는 범위
        elif self.state == 'blast':
            a = 1 - self.r / config.BOMB_MAX
            for k in (-1, 0, 1):                              # 두께 있는 고리
                draw_circle(self.cx, self.cy - camera.y, max(1, self.r + k * config.BOMB_BAND / 3), 3, (255, 120, 90), a)
