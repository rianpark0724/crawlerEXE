# ○ 원형 크롤러 ORB — 구르기형 (PRD 6.3, S12). 사각형 몸(Body)을 물려받고 바뀌는 것만 다시 쓴다.
#   이동: 관성 — 커서 쪽으로 가속, 마찰로 느려짐, 최고 속도. 세 값 모두 다리 수 n에 따라 (적으면 미끄럽고 빠름)
#   몸: 마디 없이 원 하나. 굴러간 거리만큼 돌고, 다리는 둘레에 같은 간격으로 붙어 같이 돈다 (발은 IK로 디딤)
#   성장: 다리 파츠 하나 = 다리 +1 (마디 없음). 우클릭 BALL: 다리를 붙여 공 → 무적, 마찰 거의 0으로 미끄러짐
#   좌우 불균형(끌려감·비틀거림·절뚝임)은 없다 (원에는 좌우가 없으니까). 좌표는 월드 좌표.
import math
import random

import config
from crawler.body import Body, Segment
from crawler.leg import Leg
from ui.draw import fill_circle, draw_circle, draw_line, fill_rect_rotated


class OrbBody(Body):
    def __init__(self, x, y, seg_count=None):
        self.vx = self.vy = 0.0              # 관성 속도 (px/s)
        self.roll = 0.0                      # 굴러간 각도 (다리가 둘레에서 붙은 자리가 같이 돈다)
        self.ball_t = None                   # BALL이 시작된 뒤 지난 시간 (None = 아님)
        self.ball_cool = 0.0                 # BALL 재사용까지 남은 시간
        self.trail = []                      # BALL 잔상 [x, y, 나이, 굴러간 각도]
        self.bits = []                       # 몸 안에서 흔들리는 저장 조각 [x, y, vx, vy] (몸 가운데 기준, 돌지 않는 좌표)
        self.prev_v = (0.0, 0.0)             # 지난 프레임 몸 속도 (가속 → 조각이 반대로 쏠림)
        self.trail_timer = 0.0
        super().__init__(x, y, 1)
        seg = self.segs[0]
        seg.legs = [Leg(1 if k % 2 == 0 else -1) for k in range(config.ORB_START_LEGS)]
        self.leg_goal = config.ORB_START_LEGS       # 지금까지 가장 많았던 다리 수 — 사이트를 넘어가면 여기까지 회복
        self.pair_legs()
        self.stagger_gap = float('inf')      # 비틀거림 없음
        self.update_legs(0.0)

    def pair_legs(self):
        # 원형 다리는 짝이 없지만 '짝 없는 다리'로 치면 절뚝임·비틀거림이 생긴다 → 자기 자신을 짝으로
        for leg in self.segs[0].legs:
            leg.partner = leg

    # ── 크기·성장·피격 ──
    def seg_size(self, i):
        return config.ORB_R * 2

    def can_grow(self):
        return len(self.all_legs()) < config.ORB_MAX_LEGS

    def grow(self, ability=None):
        # 다리 파츠 = 다리 +1만 (둘레 간격은 매 프레임 다리 수로 다시 나눔). 능력 파츠면 그 다리에 능력
        leg = Leg(1 if len(self.all_legs()) % 2 == 0 else -1)
        self.segs[0].legs.append(leg)
        self.leg_goal = max(self.leg_goal, len(self.segs[0].legs))
        if ability:
            self.give_ability([leg], ability)
        self.pair_legs()
        self.segs[0].squash = config.GROW_POP
        self.update_legs(0.0)

    def heal_legs(self):
        # 원형: 다리가 둘레에 고르게 붙으므로 '빠진 자리'가 없음 → 가장 많았던 다리 수(leg_goal)까지 다시 채움
        n = 0
        while len(self.segs[0].legs) < self.leg_goal:
            self.segs[0].legs.append(Leg(1 if len(self.segs[0].legs) % 2 == 0 else -1))
            n += 1
        if n:
            self.pair_legs()
            self.segs[0].squash = config.GROW_POP
            self.update_legs(0.0)
        return n

    def cut_leg(self, leg, from_x, from_y):
        super().cut_leg(leg, from_x, from_y)
        self.pair_legs()                     # 사각형은 짝을 잃으면 절뚝이지만 원형은 아님

    def build_total(self):
        return 1 + len(self.segs[0].legs)                                  # 설치: 몸통 원 하나, 그다음 다리 하나씩

    def visible_legs(self):
        if self.hidden(0):
            return []
        legs = self.segs[0].legs
        return legs if self.built is None else legs[:max(0, self.built - 1)]

    def imbalance(self):
        return 0.0

    def sag(self, i):
        return 0.0 if self.segs[0].legs else self.height - config.DRAG_H

    # ── 관성 이동 ──
    def physics(self):
        # 다리 수 n으로 마찰·가속·최고 속도 (PRD 6.3.1)
        n = len(self.all_legs())
        mu = config.ORB_MU_BASE + config.ORB_MU_PER_LEG * n                 # 마찰 (/s)
        acc = config.ORB_ACC / (1 + config.ORB_ACC_LEG * n)                 # 가속 (px/s²)
        vmax = config.ORB_VMAX / (1 + config.ORB_VMAX_LEG * n)              # 최고 속도 (px/s)
        return mu, acc, vmax

    def roll_move(self, target_x, target_y, dt, accelerate):
        head = self.segs[0]
        mu, acc, vmax = self.physics()
        if self.ball_t is not None:
            mu *= config.BALL_FRICTION                                      # BALL: 마찰 거의 0 → 그대로 미끄러짐
        if accelerate:
            dx, dy = target_x - head.x, target_y - head.y
            d = math.hypot(dx, dy)
            if d < config.ORB_NEAR:                                         # 커서 가까이: 가까울수록 브레이크 (멈춰 설 수 있게)
                mu += config.ORB_NEAR_BRAKE * (1 - d / config.ORB_NEAR)
            if d >= config.ORB_DEADZONE:                                    # 커서가 가까우면 가속하지 않음
                a = acc * (config.ORB_SPRINT if self.sprint else 1.0)       # 좌클릭: 가속 ×1.5
                self.vx += dx / d * a * dt
                self.vy += dy / d * a * dt
        k = max(0.0, 1 - mu * dt)                                           # 마찰: 속도에 (1 − μ·dt)
        self.vx, self.vy = self.vx * k, self.vy * k
        cap = vmax * (1 - min(config.COMMENT_SLOW_MAX, config.COMMENT_SLOW * self.burden))   # 달라붙은 댓글 벌레
        v = math.hypot(self.vx, self.vy)
        if v > cap and self.ball_t is None:                                 # (BALL 중엔 이미 난 속도 그대로)
            self.vx, self.vy = self.vx / v * cap, self.vy / v * cap
            v = cap
        head.x += self.vx * dt
        head.y += self.vy * dt
        self.roll += v * dt / config.ORB_R                                  # 구른 거리 / 반지름 = 돈 각도
        if v > config.ORB_FACE_SPEED:
            head.angle = math.atan2(self.vy, self.vx)                       # 눈은 움직이는 방향
        self.speed = v

    def move_head(self, target_x, target_y, dt):
        self.roll_move(target_x, target_y, dt, True)

    def dash_head(self, dt):
        # BALL(무적) 중: 가속 없이 미끄러지기만 + 눈이 몸 둘레를 뱅글뱅글
        head = self.segs[0]
        angle = head.angle
        self.roll_move(0, 0, dt, False)
        head.angle = angle + config.BALL_EYE_SPIN * dt

    def follow(self, dt):
        pass                                                                # 마디가 하나뿐

    # ── BALL ──
    def start_wave(self, target_x, target_y):
        if self.ball_t is not None or self.ball_cool > 0 or self.dying is not None:
            return False
        self.ball_t = 0.0
        return True

    def update_wave(self, dt):
        super().update_wave(dt)
        self.update_bits(dt)
        for t in self.trail:
            t[2] += dt
        self.trail = [t for t in self.trail if t[2] < config.BALL_TRAIL_LIFE]
        if self.ball_t is not None:                                         # BALL 동안 일정 간격으로 잔상을 남김
            self.trail_timer -= dt
            if self.trail_timer <= 0:
                self.trail_timer = config.BALL_TRAIL_GAP
                seg = self.segs[0]
                self.trail.append([seg.x, seg.y, 0.0, self.roll])
        if self.ball_t is not None:
            self.ball_t += dt
            if self.ball_t >= config.BALL_TIME:
                self.ball_t = None
                self.ball_cool = config.BALL_COOL
        else:
            self.ball_cool = max(0.0, self.ball_cool - dt)

    def invincible(self, i):
        return self.ball_t is not None

    def air(self, i):
        return self.drop_h                                                  # 뛰지 않는다 (구멍으로 떨어질 때만)

    def shape(self, i):
        seg = self.segs[i]
        if seg.crush > 0:
            c = seg.crush
            return 1 + config.CRUSH_STRETCH * c, 1 - config.CRUSH_MAX * c
        if seg.squash > 0:
            along = 1 - config.WAVE_SQUASH * min(1.0, seg.squash / config.WAVE_SQUASH_TIME)
            return along, 1 / along
        return 1.0, 1.0

    # ── 둘레 다리 ──
    def update_legs(self, dt):
        # 어깨 = 원 둘레에 같은 간격 (굴러간 만큼 같이 돎), 다리는 바깥쪽으로 뻗음. BALL이면 다리를 몸에 붙임
        seg = self.segs[0]
        legs = seg.legs
        n = max(1, len(legs))
        r = config.ORB_R
        for k, leg in enumerate(legs):
            a = self.roll + k * 2 * math.pi / n
            leg.shoulder_x = seg.x + math.cos(a) * r
            leg.shoulder_y = seg.y + math.sin(a) * r
            leg.body_h = self.seg_h(0)
            leg.air = config.BALL_TUCK if self.ball_t is not None else self.drop_h   # 다리 접기 (공중처럼 붙임)
            leg.stride, leg.lift_scale = 1.0, 1.0
            leg.bend = leg.side
            dist = (leg.l1 + leg.l2) * leg.reach
            leg.ideal_x = leg.shoulder_x + math.cos(a) * dist + seg.vx * config.LEG_LEAD
            leg.ideal_y = leg.shoulder_y + math.sin(a) * dist + seg.vy * config.LEG_LEAD
            if not leg.placed:
                leg.foot_x, leg.foot_y = leg.ideal_x, leg.ideal_y
                leg.placed = True
        for leg in legs:
            leg.update_step(dt)
        stepping = sum(1 for leg in legs if leg.stepping)
        limit = max(1, len(legs) // 2)                                      # 동시에 걷는 다리는 절반까지
        waiting = [leg for leg in legs if leg.air == 0 and leg.wants_step()]
        waiting.sort(key=lambda leg: (leg.overstretched(), leg.distance()), reverse=True)
        for leg in waiting:
            if stepping >= limit:
                break
            leg.start_step()
            stepping += 1
        for leg in legs:
            leg.solve_knee()

    def place(self, x, y):
        super().place(x, y)
        self.vx = self.vy = 0.0
        self.ball_t = None
        self.pair_legs()

    # ── 몸 안의 저장 조각 ──
    def stored_in(self, i):
        return 0                                                            # 사각형식 격자 대신 흔들리는 조각으로 그림

    def update_bits(self, dt):
        # 저장된 만큼(최대 ORB_STORE_MAX) 조각을 두고 흔든다: 몸이 가속하면 반대로 쏠리고(관성), 구르는 만큼 벽에 딸려 돌고,
        # 벽에 부딪히면 튕기고, 서로 겹치지 않게 밀어냄 → 달리다 멈추거나 틀면 안에서 엎치락뒤치락
        want = min(self.stored, config.ORB_STORE_MAX)
        while len(self.bits) < want:
            a, d = random.uniform(0, math.pi * 2), random.uniform(0, config.ORB_R * 0.4)
            self.bits.append([math.cos(a) * d, math.sin(a) * d, 0.0, 0.0])
        del self.bits[want:]
        if dt <= 0 or not self.bits:
            self.prev_v = (self.vx, self.vy)
            return
        ax, ay = (self.vx - self.prev_v[0]) / dt, (self.vy - self.prev_v[1]) / dt   # 몸의 가속도
        self.prev_v = (self.vx, self.vy)
        omega = math.hypot(self.vx, self.vy) / config.ORB_R                 # 구르는 빠르기 (rad/s)
        inner = config.ORB_R * 0.72 - config.STORE_DOT / 2                  # 조각이 움직일 수 있는 안쪽 반지름
        for b in self.bits:
            b[2] += (-ax * config.ORB_SLOSH + random.uniform(-1, 1) * config.ORB_JIGGLE) * dt
            b[3] += (-ay * config.ORB_SLOSH + random.uniform(-1, 1) * config.ORB_JIGGLE) * dt
            # 구름: 벽 쪽 조각일수록 몸과 같이 돌려는 힘 (돌아가는 원판 위의 속도 = (−y, x) × 회전 빠르기)
            k = min(1.0, config.ORB_ROLL_DRAG * dt) * (math.hypot(b[0], b[1]) / inner)
            b[2] += (-b[1] * omega - b[2]) * k
            b[3] += (b[0] * omega - b[3]) * k
            damp = math.exp(-config.ORB_BIT_DAMP * dt)
            b[2], b[3] = b[2] * damp, b[3] * damp
            b[0] += b[2] * dt
            b[1] += b[3] * dt
            d = math.hypot(b[0], b[1])
            if d > inner:                                                   # 벽: 안쪽으로 되돌리고 바깥 방향 속도는 반대로 (튕김)
                nx, ny = b[0] / d, b[1] / d
                b[0], b[1] = nx * inner, ny * inner
                vn = b[2] * nx + b[3] * ny
                if vn > 0:
                    b[2] -= (1 + config.ORB_BIT_BOUNCE) * vn * nx
                    b[3] -= (1 + config.ORB_BIT_BOUNCE) * vn * ny
        gap = config.STORE_DOT * 1.1                                         # 서로 겹치지 않게 살짝 밀어냄
        for i in range(len(self.bits)):
            for j in range(i + 1, len(self.bits)):
                p, q = self.bits[i], self.bits[j]
                dx, dy = q[0] - p[0], q[1] - p[1]
                d = math.hypot(dx, dy)
                if 0 < d < gap:
                    push = (gap - d) / 2 / d
                    p[0] -= dx * push; p[1] -= dy * push
                    q[0] += dx * push; q[1] += dy * push

    # ── 그리기 ──
    def draw(self, camera):
        # BALL 잔상: 지나온 자리의 공이 하늘색으로 흐려지며 사라짐 (몸보다 먼저 = 아래에)
        r = config.ORB_R
        for x, y, age, roll in self.trail:
            k = 1 - age / config.BALL_TRAIL_LIFE
            sx, sy = camera.to_screen(x, y)
            sy += self.seg_h(0) * config.VIEW_TILT
            fill_circle(sx, sy, r * (0.75 + 0.25 * k), config.COLOR_SKY, 0.28 * k)
            draw_circle(sx, sy, r * (0.75 + 0.25 * k), 1, config.COLOR_OUTLINE, 0.35 * k)
            for m in range(4):                                              # 잔상에도 굴러가던 무늬
                a = roll + m * math.pi / 2
                draw_line(sx + math.cos(a) * r * 0.3, sy + math.sin(a) * r * 0.3,
                          sx + math.cos(a) * r * 0.7, sy + math.sin(a) * r * 0.7, 1, config.COLOR_OUTLINE, 0.3 * k)
        super().draw(camera)

    def draw_seg(self, x, y, size, angle, ghost=False, along=1.0, across=1.0, flash=0.0, glow=0.0, dots=0):
        # 원 몸: 반투명 채움 + 빛 쪽 하이라이트 + 테두리 + 둘레의 무늬 점(굴러가는 게 보이게). BALL이면 무늬가 촘촘한 공
        lx, ly = config.LIGHT_DIR
        a = config.WAVE_GHOST if ghost else 1.0
        r = size / 2 * (along + across) / 2
        fill_circle(x, y, r, config.COLOR_BODY, config.BOX_BODY_ALPHA * a)
        shift = size * config.BOX_HIGHLIGHT_SHIFT
        fill_circle(x + lx * shift, y + ly * shift, r * config.BOX_HIGHLIGHT_SIZE, config.COLOR_BODY_LIGHT,
                    config.BOX_HIGHLIGHT_ALPHA * a)
        draw_circle(x, y, r, 1, config.COLOR_OUTLINE, 0.85 * a)
        marks = 8 if self.ball_t is not None else 3
        for k in range(marks):                                              # 무늬: 굴러간 각도대로 돈다
            m = self.roll + k * 2 * math.pi / marks
            draw_line(x + math.cos(m) * r * 0.45, y + math.sin(m) * r * 0.45,
                      x + math.cos(m) * r * 0.85, y + math.sin(m) * r * 0.85, 1, config.COLOR_BODY_LIGHT, a)
        if flash > 0:
            fill_circle(x, y, r, config.COLOR_RED, 0.8 * flash)
        for bx, by, bvx, bvy in self.bits:                                  # 저장된 데이터 조각 (안에서 흔들림)
            fill_rect_rotated(x + bx, y + by, config.STORE_DOT, config.STORE_DOT, math.atan2(bvy, bvx), config.COLOR_SKY, 0.85 * a)
        if glow > 0:
            fill_circle(x, y, r, config.COLOR_SKY, 0.45 * glow * a)
