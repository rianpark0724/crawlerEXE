# △ 삼각형 크롤러 TRI — 돌진형 (PRD 6.2, S11). 사각형 몸(Body)을 물려받고 바뀌는 것만 다시 쓴다.
#   이동: 마우스는 목적지 고르기만, 좌클릭하면 그 지점까지 직진 돌진 (도착 전엔 방향 못 바꿈) → 도착 후 잠깐 경직
#   몸통: 머리가 지나간 길을 기록해 마디가 그 길 위 i × 19px 뒤에 놓인다 (급선회하면 꺾인 모양 그대로)
#   우클릭 FOLD: 누르는 순간 커서 쪽으로 튀어 나감 → 반동으로 몸통이 머리 쪽에 아코디언처럼 겹침 → 펴짐 → 경직
#   다리·피격·수집·갉기 같은 나머지는 사각형과 같다. 좌표는 월드 좌표.
import math

import config
from crawler.body import Body
from ui.draw import fill_triangle, draw_line, fill_rect_rotated


class TriBody(Body):
    def __init__(self, x, y, seg_count=config.BOX_START_SEGS):
        super().__init__(x, y, seg_count)
        self.reset_path()
        self.dashing = False                 # 돌진 중
        self.dest = None                     # 돌진 목적지 (x, y)
        self.dash_dir = 0.0                  # 돌진 방향 (출발할 때 고정)
        self.fold_t = None                   # FOLD가 시작된 뒤 지난 시간 (None = 안 접음)
        self.fold_cool = 0.0                 # FOLD 재사용까지 남은 시간
        self.fold_dir = 0.0                  # FOLD로 튀어 나갈 방향 (우클릭 순간의 커서 쪽)
        self.fold_moved = 0.0                # 이번 FOLD에서 튀어 나간 거리

    # ── 경로 기록 몸통 ──
    def reset_path(self):
        # 경로 = 머리부터 꼬리 쪽으로 지나온 점들. 처음엔 지금 마디 자리들을 이은 선
        self.path = [(seg.x, seg.y) for seg in self.segs]

    def record_path(self):
        # 머리가 TRI_PATH_STEP 이상 움직였으면 경로 맨 앞에 새 점. 몸 길이 + 여유보다 긴 꼬리 쪽은 버림
        head = self.segs[0]
        px, py = self.path[0]
        if math.hypot(head.x - px, head.y - py) >= config.TRI_PATH_STEP:
            self.path.insert(0, (head.x, head.y))
        need = len(self.segs) * config.SEG_SPACING + config.TRI_PATH_SPARE
        total, keep = 0.0, 1
        for k in range(1, len(self.path)):
            total += math.hypot(self.path[k][0] - self.path[k - 1][0], self.path[k][1] - self.path[k - 1][1])
            keep = k + 1
            if total > need:
                break
        del self.path[keep:]

    def point_back(self, d):
        # 머리에서 경로를 따라 d만큼 뒤의 점. 경로가 모자라면 마지막 방향으로 곧게 늘림
        prev = (self.segs[0].x, self.segs[0].y)
        for p in self.path:
            step = math.hypot(p[0] - prev[0], p[1] - prev[1])
            if step >= d and step > 0:
                k = d / step
                return prev[0] + (p[0] - prev[0]) * k, prev[1] + (p[1] - prev[1]) * k
            d -= step
            prev = p
        a = self.segs[-1].angle + math.pi if len(self.segs) > 1 else self.segs[0].angle + math.pi
        return prev[0] + math.cos(a) * d, prev[1] + math.sin(a) * d

    def follow(self, dt):
        # 사각형의 '거리 제약' 대신: 마디 i를 경로 위 i × 간격 뒤에 놓는다 (FOLD 중엔 간격이 줄어 아코디언처럼 겹침)
        self.record_path()
        spacing = config.SEG_SPACING * self.fold_k()
        for i in range(1, len(self.segs)):
            seg, front = self.segs[i], self.segs[i - 1]
            seg.x, seg.y = self.point_back(i * spacing)
            if math.hypot(front.x - seg.x, front.y - seg.y) > 0.5:
                seg.angle = math.atan2(front.y - seg.y, front.x - seg.x)   # 앞 마디를 바라봄
        while len(self.gaps) < len(self.segs):
            self.gaps.append(config.SEG_SPACING)

    # ── 클릭 돌진 ──
    def order_dash(self, tx, ty):
        # 좌클릭: 돌진·경직·FOLD 중이 아니면 클릭 지점으로 직진 시작 (방향은 여기서 고정)
        if self.dashing or self.stun > 0 or self.fold_t is not None or self.dying is not None:
            return False
        head = self.segs[0]
        if math.hypot(tx - head.x, ty - head.y) < config.TRI_MIN_DASH:
            return False
        self.dest = (tx, ty)
        self.dash_dir = math.atan2(ty - head.y, tx - head.x)
        head.angle = self.dash_dir
        self.dashing = True
        return True

    def move_head(self, target_x, target_y, dt):
        # 커서를 따라가지 않는다. 클릭 돌진 중이면 목적지까지 곧장, 아니면 제자리 (FOLD 대쉬는 dash_head)
        head = self.segs[0]
        if not self.dashing:
            self.speed = 0.0
            return
        speed = config.TRI_DASH_SPEED * self.leg_speed()                 # 다리 수 배율은 사각형과 같음
        speed *= 1 - min(config.COMMENT_SLOW_MAX, config.COMMENT_SLOW * self.burden)   # 달라붙은 댓글 벌레
        dx, dy = self.dest[0] - head.x, self.dest[1] - head.y
        left = math.hypot(dx, dy)
        step = speed * dt
        head.angle = self.dash_dir
        if step >= left:                                                 # 도착 → 잠깐 경직
            head.x, head.y = self.dest
            self.dashing = False
            self.stun = config.TRI_ARRIVE_STUN
        else:
            head.x += math.cos(self.dash_dir) * step
            head.y += math.sin(self.dash_dir) * step
        self.speed = speed

    def busy(self):
        return self.dashing                                              # 돌진하며 지나가는 칸·껍데기는 안 셈

    # ── FOLD ──
    # 우클릭하는 순간 커서 쪽으로 튀어 나가고(dash), 머리가 급정거하면 반동으로 몸통이 머리 쪽으로 밀려 들어와
    # 아코디언처럼 겹쳤다가(snap) 잠깐 그대로(hold) 다시 펴진다(unfold) → 경직. 대쉬부터 겹친 동안까지 무적
    def start_wave(self, target_x, target_y):
        # 우클릭 = FOLD (사각형의 WAVE 자리). 클릭 돌진 중이면 그 돌진은 끝나고 바로 새 방향으로 튐
        if self.fold_t is not None or self.fold_cool > 0 or self.dying is not None:
            return False
        head = self.segs[0]
        self.dashing = False
        self.fold_t = 0.0
        self.fold_moved = 0.0                                            # 지금까지 튀어 나간 거리
        self.fold_dir = math.atan2(target_y - head.y, target_x - head.x)   # 튀는 방향은 우클릭한 순간 고정
        head.angle = self.fold_dir
        return True

    def fold_phase(self):
        # 'dash' 튀어 나감 / 'snap' 몸통이 머리 쪽으로 밀려 들어와 겹침 / 'hold' 겹친 채 / 'unfold' 다시 펴짐 / None
        t = self.fold_t
        if t is None:
            return None
        for name, length in (('dash', config.FOLD_DASH_T), ('snap', config.FOLD_IN), ('hold', config.FOLD_HOLD)):
            if t < length:
                return name
            t -= length
        return 'unfold'

    def fold_total(self):
        return config.FOLD_DASH_T + config.FOLD_IN + config.FOLD_HOLD + config.FOLD_RECOIL

    def fold_k(self):
        # 마디 간격 배율: 대쉬 동안 1 → FOLD_STRETCH (몸통이 못 따라와 뒤에 처짐) → 겹침: 머리 쪽으로 들이닥쳐 FOLD_MIN
        # → 그대로 → 펴지며 1
        phase = self.fold_phase()
        if phase is None:
            return 1.0
        st, m = config.FOLD_STRETCH, config.FOLD_MIN
        if phase == 'dash':
            return 1 + (st - 1) * self.fold_t / config.FOLD_DASH_T
        t = self.fold_t - config.FOLD_DASH_T
        if phase == 'snap':
            u = t / config.FOLD_IN
            return st - (st - m) * (1 - (1 - u) ** 2)                    # 빠르게 들이닥쳤다가 멈춤
        if phase == 'hold':
            return m
        u = (t - config.FOLD_IN - config.FOLD_HOLD) / config.FOLD_RECOIL
        return m + (1 - m) * u

    def update_wave(self, dt):
        # 공통 시간(경직·피격 무적·낙하·소화 빛)은 사각형 그대로 + FOLD 시간. 다 펴지면 경직, 재사용 대기 시작
        super().update_wave(dt)
        if self.fold_t is not None:
            self.fold_t += dt
            if self.fold_t >= self.fold_total():
                self.fold_t = None
                self.stun = max(self.stun, config.FOLD_STUN)
                self.fold_cool = config.FOLD_COOL
        else:
            self.fold_cool = max(0.0, self.fold_cool - dt)

    def invincible(self, i):
        return self.fold_phase() in ('dash', 'snap', 'hold')             # 튀어 나가서 겹쳐 있는 동안 몸 전체가 무적

    def air(self, i):
        return self.drop_h                                               # 삼각형은 뛰지 않는다 (구멍으로 떨어질 때만)

    def dash_head(self, dt):
        # 무적 동안 머리: 우클릭 방향으로 FOLD_DASH만큼 튀어 나감 (처음이 가장 빠르고 끝으로 갈수록 느려짐), 다 가면 제자리
        # 지금까지 가 있어야 할 거리 = 거리 × (1 − (1 − 진행)²) → 이번 프레임엔 그 차이만큼 (프레임이 끊겨도 정확히 거리만큼)
        self.speed = 0.0
        if self.fold_moved >= config.FOLD_DASH:
            return
        head = self.segs[0]
        u = min(1.0, self.fold_t / config.FOLD_DASH_T)
        step = config.FOLD_DASH * (1 - (1 - u) ** 2) - self.fold_moved
        head.angle = self.fold_dir
        head.x += math.cos(self.fold_dir) * step
        head.y += math.sin(self.fold_dir) * step
        self.fold_moved += step
        self.speed = step / dt if dt > 0 else 0.0

    def shape(self, i):
        # 사각형의 '공중에서 길쭉'은 없음. 깔때기 짓눌림·착지 납작함만
        seg = self.segs[i]
        if seg.crush > 0:
            c = seg.crush
            return 1 + config.CRUSH_STRETCH * c, 1 - config.CRUSH_MAX * c
        if seg.squash > 0:
            along = 1 - config.WAVE_SQUASH * min(1.0, seg.squash / config.WAVE_SQUASH_TIME)
            return along, 1 / along
        return 1.0, 1.0

    # ── 다리·자리 ──
    def update_legs(self, dt):
        # 종종걸음: 다리마다 걸음 시간 × TRI_STEP (새로 붙은 다리도 한 번씩)
        for seg in self.segs:
            for leg in seg.legs:
                if not getattr(leg, 'tri_quick', False):
                    leg.step_time *= config.TRI_STEP
                    leg.tri_quick = True
        super().update_legs(dt)

    def place(self, x, y):
        super().place(x, y)
        self.reset_path()
        self.dashing, self.dest, self.fold_t = False, None, None

    def draw_seg(self, x, y, size, angle, ghost=False, along=1.0, across=1.0, flash=0.0, glow=0.0, dots=0):
        draw_tri_segment(x, y, size, angle, ghost, along, across, flash, glow, dots)


def draw_tri_segment(x, y, size, angle, ghost=False, along=1.0, across=1.0, flash=0.0, glow=0.0, dots=0):
    # 세모 마디 (화면 좌표): 앞(angle 쪽)이 뾰족한 이등변 삼각형. 색·빛·테두리는 사각 마디와 같은 규칙
    lx, ly = config.LIGHT_DIR
    a = config.WAVE_GHOST if ghost else 1.0
    c, s = math.cos(angle), math.sin(angle)

    def corner(px, py, k=1.0, ox=0.0, oy=0.0):
        px, py = px * size * along * k, py * size * across * k
        return x + ox + px * c - py * s, y + oy + px * s + py * c

    pts = [corner(0.62, 0), corner(-0.45, 0.56), corner(-0.45, -0.56)]             # 앞 꼭짓점, 뒤 두 꼭짓점
    fill_triangle(*pts, color=config.COLOR_BODY, alpha=config.BOX_BODY_ALPHA * a)
    shift = size * config.BOX_HIGHLIGHT_SHIFT                                       # 윗면 하이라이트 (빛 쪽으로)
    hs = config.BOX_HIGHLIGHT_SIZE
    hl = [corner(0.62, 0, hs, lx * shift, ly * shift), corner(-0.45, 0.56, hs, lx * shift, ly * shift),
          corner(-0.45, -0.56, hs, lx * shift, ly * shift)]
    fill_triangle(*hl, color=config.COLOR_BODY_LIGHT, alpha=config.BOX_HIGHLIGHT_ALPHA * a)
    for k in range(3):                                                              # 테두리: 빛 받는 변은 밝게
        x1, y1 = pts[k]
        x2, y2 = pts[(k + 1) % 3]
        edge = math.hypot(x2 - x1, y2 - y1) or 1
        nx, ny = (y2 - y1) / edge, -(x2 - x1) / edge
        lit = (nx * lx + ny * ly + 1) / 2
        f = config.EDGE_DARK + (1 - config.EDGE_DARK) * lit
        draw_line(x1, y1, x2, y2, 1, tuple(int(v * f) for v in config.COLOR_OUTLINE), a)
    if flash > 0:
        fill_triangle(*pts, color=config.COLOR_RED, alpha=0.8 * flash)
    for k in range(min(dots, 6)):                                                   # 저장된 데이터 조각 (작은 세모라 6개까지)
        gx, gy = (-0.12 - (k // 3) * 0.2) * size, ((k % 3) - 1) * 0.2 * size
        fill_rect_rotated(x + gx * c - gy * s, y + gx * s + gy * c, config.STORE_DOT, config.STORE_DOT, angle,
                          config.COLOR_SKY, 0.85 * a)
    if glow > 0:
        fill_triangle(*pts, color=config.COLOR_SKY, alpha=0.45 * glow * a)
