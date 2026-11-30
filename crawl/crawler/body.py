# □ 사각형 크롤러의 몸 — 머리(segs[0])만 입력으로 움직이고 나머지 마디는 끌려온다 (PRD 5.1, 6.1)
# 좌표는 전부 월드 좌표. 그릴 때만 camera.to_screen으로 바꾼다.
import math
import random

import config
from crawler.leg import Leg
from crawler.effects import Effects
from ui.draw import fill_rect_rotated, draw_line


class Segment:
    # 마디 하나: 중심 위치와 바라보는 방향
    def __init__(self, x, y, angle):
        self.x, self.y = x, y
        self.angle = angle      # 라디안. 앞(머리 쪽)을 향함
        self.vx = self.vy = 0.0  # 이번 프레임 이동 속도 (px/s) — 다리가 앞으로 미리 딛는 데 사용
        self.ox = self.oy = 0.0  # 좌우 쏠림 (디딘 다리 쪽으로). 그리기와 어깨 위치에 더한다
        self.squash = 0.0        # WAVE 착지 후 납작함이 남은 시간
        self.flash = 0.0         # 피격 후 빨갛게 번쩍임이 남은 시간
        self.legless = 0.0       # 다리를 모두 잃고 끌린 시간 — DROP_DELAY가 되면 떨어져 나감
        self.crush = 0.0         # 깔때기에 짓눌린 정도 0~1 (완전 클리어) — 옆으로 좁아지고 앞뒤로 길어짐
        self.legs = [Leg(+1), Leg(-1)]   # 다리 한 쌍 (왼쪽, 오른쪽)
        self.legs[0].partner, self.legs[1].partner = self.legs[1], self.legs[0]   # 서로 반대쪽 다리


class Body:
    def __init__(self, x, y, seg_count=config.BOX_START_SEGS):
        # 머리는 아래(-π/2)를 보고, 나머지 마디는 그 위쪽에 SEG_SPACING 간격으로 줄지어 시작
        # seg_count: 마디 수 (문서를 옮겨도 자란 몸을 유지하려고 play_mode가 넘김)
        self.segs = [Segment(x, y + i * config.SEG_SPACING, -math.pi / 2) for i in range(seg_count)]
        self.speed = 0.0                             # 이번 프레임 머리 속도 (디버그 표시용)
        self.sprint = False                          # 좌클릭 질주 중인지 (누르고 있는지)
        self.sprint_k = 1.0                          # 실제 질주 배율 1 → SPRINT_SPEED. 바로 바뀌지 않고 따라감 (관성)
        self.height = config.BODY_HEIGHT             # 몸 높이 — 착지할 때마다 눌렸다 튀어 오름 (용수철)
        self.height_v = 0.0                          # 몸 높이 변화 속도
        self.effects = Effects()                     # 질주 잔상·흙먼지
        self.on_land = None                          # 발이 착지할 때 부를 함수 on_land(leg) — 수집 판정 (play_mode가 연결)
        self.wave_t = None                           # □ WAVE: 파동이 시작된 뒤 지난 시간 (None = 파동 중 아님)
        self.wave_cool = 0.0                         # WAVE 재사용까지 남은 시간
        self.wave_dir = 0.0                          # 점프 돌진 방향 (출발할 때 커서 쪽으로 고정)
        self.wave_stun = 0.0                         # 이번 점프의 착지 경직 시간 (꺾은 각도로 정함)
        self.stun = 0.0                              # 남은 경직 시간 — 머리가 움직이지도 돌지도 않음
        self.dust_timer = 0.0                        # 다리 없이 끌리는 마디의 다음 먼지까지 남은 시간
        self.iframe = 0.0                            # 피격 후 무적이 남은 시간 (깜빡임)
        self.safe = False                            # 도감 관찰 중: 아무것에도 맞지 않음 (깜빡임 없이)
        self.digest_t = None                         # 소화 빛이 흘러간 시간 (None = 없음)
        self.drop_h, self.drop_v = 0.0, 0.0          # 구멍으로 새 문서에 떨어져 들어올 때 높이·속도
        self.stored = 0                              # 몸에 저장된 데이터 조각 수 (play_mode가 섭취 상태로 정함)
        self.knock_vx = self.knock_vy = 0.0          # 튕겨 나가는 속도 (보호된 문단) — 점점 줄어듦
        self.dying = None                            # 죽은 뒤 지난 시간 (None = 살아 있음) — 데스 애니메이션
        self.dropped = []                            # 떨어져 나간 마디 [x, y, 각도, 크기, 나이, 도는 속도] — 바닥에서 흐려짐
        self.stagger_v = 0.0                         # 비틀거림: 지금 머리를 꺾고 있는 회전 속도 (rad/s, 점점 사라짐)
        self.stagger_gap = 0.0                       # 다음 휘청임까지 남은 최소 시간
        self.burden = 0                              # 몸에 달라붙은 방해꾼 수 (댓글 벌레) — 그만큼 느려짐 (play_mode가 정함)
        self.in_funnel = False                       # 깔때기에 빨려 들어가는 중 (다리 없는 마디도 떨어져 나가지 않음)
        self.hide_below = None                       # 이 y보다 아래 마디는 그리지 않음 (깔때기 주둥이 속으로 들어감)
        self.eye_out = False                         # 눈이 빠져나가 있음 (ESC 일시정지·설치 중) — 머리에 눈을 그리지 않음
        self.built = None                            # 설치 중: 지금까지 만들어진 몸 조각 수 (None = 다 만들어짐)
        self.gaps = [config.SEG_SPACING] * len(self.segs)   # 마디 i와 앞 마디 사이 간격 (평소 19, WAVE 중 늘어남). gaps[0]은 안 씀
        self.update_legs(0.0)                        # 발을 처음 위치에 놓는다

    def all_legs(self):
        return [leg for seg in self.segs for leg in seg.legs]

    def seg_size(self, i):
        return config.BOX_HEAD_SIZE if i == 0 else config.BOX_SEG_SIZE

    def place(self, x, y):
        # 문서를 옮길 때: 몸을 (x, y)에 다시 세운다 — 마디 수·남은 다리는 그대로 (잃은 다리를 문서 간에 유지)
        for i, seg in enumerate(self.segs):
            seg.x, seg.y, seg.angle = x, y + i * config.SEG_SPACING, -math.pi / 2
            seg.vx = seg.vy = 0.0
            seg.squash = 0.0
            for leg in seg.legs:
                leg.placed = False                      # 다음 자세 계산 때 발을 이상적 위치에 바로 놓음
                leg.stepping = leg.in_air = leg.landed = leg.from_air = False
                leg.lift = 0.0
        self.gaps = [config.SEG_SPACING] * len(self.segs)
        self.speed, self.height, self.height_v = 0.0, config.BODY_HEIGHT, 0.0
        self.wave_t, self.stun = None, 0.0
        self.effects = Effects()
        self.update_legs(0.0)

    def cut_leg(self, leg, from_x, from_y):
        # 다리 하나 잘림 (PRD 5.4): 몸에서 떼고, (from_x, from_y)(위험 지점) 반대쪽으로 튕겨 날아가게.
        # 맞은 마디는 빨갛게 번쩍이고 몸이 순간 들썩인다
        for seg in self.segs:
            if leg in seg.legs:
                seg.legs.remove(leg)
                seg.flash = config.HIT_FLASH
                for other in seg.legs:
                    other.partner = None                # 짝이 없어졌으니 혼자 걷는다
        self.height_v += config.HIT_POP
        self.effects.add_cut(leg, leg.knee_x - from_x, leg.knee_y - from_y)

    def start_dying(self, data):
        # 다리를 모두 잃음: 머리에서 데이터가 쏟아지고(data × 3개) → 글리치 → 응답 없음 (play_mode가 화면을 굳힘)
        self.dying = 0.0
        self.spill_total = max(config.DIE_SPILL_MIN, min(config.DIE_SPILL_MAX, data * 3))
        self.spilled = 0

    def update_dying(self, dt):
        # 데이터 유출: DIE_SPILL_TIME 동안 고르게 나눠 머리에서 조각을 뿜는다
        self.dying += dt
        head = self.segs[0]
        want = int(self.spill_total * min(1.0, self.dying / config.DIE_SPILL_TIME))
        if want > self.spilled:
            self.effects.add_bits(head.x, head.y, self.seg_h(0), want - self.spilled)
            self.spilled = want

    def glitch(self):
        # 글리치 중인지 (머리 색 어긋남·끊김, 눈 ×)
        return self.dying is not None and self.dying >= config.DIE_GLITCH

    def knock(self, dx, dy):
        # (dx, dy) 방향(단위 벡터)으로 WALL_KNOCK만큼 튕겨 나가게: 처음 속도 = 거리 × 줄어드는 빠르기
        v = config.WALL_KNOCK * config.KNOCK_DECAY
        self.knock_vx, self.knock_vy = dx * v, dy * v

    def gulp(self):
        # 링크 글자가 머리에 닿음: 머리가 꿀꺽 납작해졌다 펴진다 (착지 때 쓰는 모양 변형 재활용)
        self.segs[0].squash = max(self.segs[0].squash, config.GULP_TIME)

    def digest(self):
        # 단어를 다 삼킴: 하늘색 빛이 머리에서 꼬리로 한 번 흘러간다
        self.digest_t = 0.0

    def glow(self, i):
        # 소화 빛이 마디 i에 얼마나 와 있는지 0~1 (빛의 중심이 머리 → 꼬리로 이동)
        if self.digest_t is None:
            return 0.0
        center = self.digest_t / config.DIGEST_TIME * len(self.segs)
        return max(0.0, 1 - abs(i - center))

    def stored_in(self, i):
        # 마디 i에 보이는 저장 조각 수: 전체를 마디들에 고르게 나눔 (앞 마디부터 하나씩 더), 마디마다 최대 9
        n = len(self.segs)
        k = self.stored // n + (1 if i < self.stored % n else 0)
        return min(config.STORE_PER_SEG, k)

    def hit_ok(self, i):
        # 마디 i(와 그 다리)가 지금 맞을 수 있는지: 피격 무적도 WAVE 공중도 아니어야 함
        return self.iframe <= 0 and not self.invincible(i) and not self.safe

    def blink(self):
        # 피격 무적 중 깜빡임: HIT_BLINK 간격으로 흐린 프레임
        return self.iframe > 0 and int(self.iframe / config.HIT_BLINK) % 2 == 0

    def lose_legs(self, count, from_x, from_y):
        # 몸통 피격: 꼬리 쪽 마디의 다리부터 count개를 잃는다 (PRD 5.4)
        lost = 0
        for seg in reversed(self.segs):
            for leg in list(seg.legs):
                if lost == count:
                    return
                self.cut_leg(leg, from_x, from_y)
                lost += 1

    def leg_speed(self):
        # 다리 수에 따른 속도 배율: 1–2개 ×0.6 / 3–5개 ×0.85 / 6–8개 ×1.0 / 9–12개 ×1.1
        n = len(self.all_legs())
        for most, k in config.LEG_SPEED_TABLE:
            if n <= most:
                return k
        return config.LEG_SPEED_TABLE[-1][1]

    def imbalance(self):
        # 좌우 다리 수 차이 −1 ~ +1: +면 왼쪽(+side) 다리가 더 많음 → 오른쪽(없는 쪽)으로 끌려감
        left = sum(1 for leg in self.all_legs() if leg.side > 0)
        right = sum(1 for leg in self.all_legs() if leg.side < 0)
        return (left - right) / max(1, left + right)

    def sag(self, i):
        # 마디 i가 처지는 높이 (B 기울어짐 + C 절뚝임 + D 끌림)
        legs = self.segs[i].legs
        if not legs:
            return self.height - config.DRAG_H                    # D: 다리가 없으면 바닥에 끌림
        if len(legs) == 1:
            leg = legs[0]
            dip = config.LIMP_DIP * math.sin(math.pi * leg.t) if leg.stepping else 0.0   # C: 혼자 버티는 다리를 떼면 푹
            return config.LEAN_DROP + dip                             # B: 한쪽만 남으면 처짐
        return 0.0

    def seg_h(self, i):
        # 마디 i의 지금 높이 = 몸 높이(반동) + 점프 − 처짐
        return self.height + self.air(i) - self.sag(i)

    def can_grow(self):
        # 마디가 최대(6)보다 적어야 다리 파츠를 주울 수 있다
        return len(self.segs) < config.BOX_MAX_SEGS

    def give_ability(self, legs, ability):
        # 능력 파츠로 생긴 다리에 능력을 붙인다. LONG은 다리를 길게(대신 걸음이 느림)
        for leg in legs:
            leg.ability = ability
            if ability == 'long':
                leg.l1 *= config.LONG_SCALE
                leg.l2 *= config.LONG_SCALE
                leg.step_time *= config.LONG_STEP

    def grow(self, ability=None):
        # 다리 파츠: 꼬리 뒤에 마디 1 + 다리 2를 붙인다 (PRD 6.1.2). 능력 파츠면 그 두 다리에 능력 (S14)
        tail = self.segs[-1]
        back = tail.angle + math.pi                      # 꼬리가 바라보는 반대쪽 = 몸 뒤쪽
        seg = Segment(tail.x + math.cos(back) * config.SEG_SPACING, tail.y + math.sin(back) * config.SEG_SPACING, tail.angle)
        seg.squash = config.GROW_POP                     # 붙는 순간 납작했다 펴짐 (WAVE 착지와 같은 모양 변형)
        self.segs.append(seg)
        self.gaps.append(config.SEG_SPACING)
        if ability:
            self.give_ability(seg.legs, ability)
        self.update_legs(0.0)                            # 새 다리 두 개를 바로 바닥에 놓는다

    def heal_legs(self):
        # 사이트를 넘어갈 때 (S19): 다리만 잘리고 남은 마디에 빠진 다리를 다시 붙임 (왼쪽·오른쪽 한 쌍씩, 능력 없는 보통 다리).
        # 돌려주는 값: 다시 붙인 다리 수
        n = 0
        for seg in self.segs:
            sides = {leg.side for leg in seg.legs}
            for side in (+1, -1):
                if side not in sides:
                    seg.legs.append(Leg(side))
                    n += 1
            if len(seg.legs) == 2:
                seg.legs[0].partner, seg.legs[1].partner = seg.legs[1], seg.legs[0]   # 짝을 다시 이어 절뚝임이 사라짐
            if n:
                seg.squash = config.GROW_POP
        if n:
            self.update_legs(0.0)                          # 새 다리를 바로 바닥에
        return n

    def wave_length(self):
        # 파동 전체 시간: 마지막 마디가 굳기 시작하는 시각 + 무적 시간
        return (len(self.segs) - 1) * config.WAVE_STEP + config.WAVE_HOLD

    def invincible(self, i):
        # 마디 i가 지금 공중(=무적)인지: 파동 시작 후 [i × STEP, i × STEP + HOLD] 초 사이 (머리 i = 0부터 차례로)
        if self.wave_t is None:
            return False
        start = i * config.WAVE_STEP
        return start <= self.wave_t < start + config.WAVE_HOLD

    def air(self, i):
        # 마디 i가 공중에 뜬 높이: WAVE 공중이면 포물선 sin(π × 진행)으로 0 → WAVE_JUMP_H → 0, + 떨어지는 중인 높이
        if not self.invincible(i):
            return self.drop_h
        u = (self.wave_t - i * config.WAVE_STEP) / config.WAVE_HOLD
        return config.WAVE_JUMP_H * math.sin(math.pi * u) + self.drop_h

    def drop(self):
        # 구멍을 지나 새 문서에 위에서 떨어져 들어온다 (다리는 접힌 채, 땅에 닿으면 착지 이벤트)
        self.drop_h, self.drop_v = config.DROP_HEIGHT, 0.0

    def shape(self, i):
        # 마디 i의 (길이 배율, 폭 배율) — 길이는 바라보는 방향. 넓이(길이×폭)는 1로 유지해 쫀득하게
        if self.segs[i].crush > 0:
            c = self.segs[i].crush                                        # 깔때기: 옆으로 짓눌리고 앞뒤로 조금 길쭉
            return 1 + config.CRUSH_STRETCH * c, 1 - config.CRUSH_MAX * c
        if self.invincible(i):
            u = (self.wave_t - i * config.WAVE_STEP) / config.WAVE_HOLD
            along = 1 + config.WAVE_STRETCH_AIR * math.sin(math.pi * u)        # 공중: 나는 방향으로 길쭉
        elif self.segs[i].squash > 0:
            along = 1 - config.WAVE_SQUASH * min(1.0, self.segs[i].squash / config.WAVE_SQUASH_TIME)   # 착지·새 마디: 납작했다 돌아옴
        else:
            return 1.0, 1.0
        return along, 1 / along

    def start_wave(self, target_x, target_y):
        # 우클릭: 파동 중이 아니고 재사용 대기가 끝났으면 커서 쪽으로 점프 돌진 시작. 시작했으면 True
        if self.wave_t is not None or self.wave_cool > 0:
            return False
        head = self.segs[0]
        self.wave_t = 0.0
        self.wave_dir = math.atan2(target_y - head.y, target_x - head.x)   # 방향은 여기서 고정 (공중에서 못 바꿈)
        # 바라보던 방향에서 꺾은 각도(0 ~ π)가 클수록 착지 경직이 길다 → 뒤돌기용으로 쓰면 손해
        turn = abs((self.wave_dir - head.angle + math.pi) % (2 * math.pi) - math.pi)
        self.wave_stun = config.WAVE_STUN_BASE + config.WAVE_STUN_TURN * turn / math.pi
        return True

    def dash_head(self, dt):
        # 머리 점프: 공중 시간 동안 WAVE_DASH만큼, 처음이 가장 빠르고 끝으로 갈수록 느려짐
        # 속도 = 2 × 거리 / 시간 × (1 − 진행)  → 0~1 구간을 적분하면 정확히 거리만큼 이동
        u = self.wave_t / config.WAVE_HOLD
        speed = 2 * config.WAVE_DASH / config.WAVE_HOLD * (1 - u)
        head = self.segs[0]
        head.angle = self.wave_dir
        head.x += math.cos(self.wave_dir) * speed * dt
        head.y += math.sin(self.wave_dir) * speed * dt
        self.speed = speed

    def update_wave(self, dt):
        # 파동 시간 진행, 끝나면 재사용 대기 시작. 머리가 착지하는 순간 경직 시작
        self.stun = max(0.0, self.stun - dt)
        self.iframe = max(0.0, self.iframe - dt)
        if self.drop_h > 0:                                  # 떨어지는 중: 중력, 땅에 닿으면 툭
            self.drop_v -= config.DROP_GRAVITY * dt
            self.drop_h = max(0.0, self.drop_h + self.drop_v * dt)
            if self.drop_h == 0:
                self.height_v -= config.WAVE_LAND_KICK * 2
                for seg in self.segs:
                    seg.squash = config.WAVE_SQUASH_TIME
        if self.digest_t is not None:
            self.digest_t += dt
            if self.digest_t > config.DIGEST_TIME + 0.2:
                self.digest_t = None
        for seg in self.segs:
            seg.squash = max(0.0, seg.squash - dt)
            seg.flash = max(0.0, seg.flash - dt)
        if self.wave_t is not None:
            before = self.wave_t
            self.wave_t += dt
            if before < config.WAVE_HOLD <= self.wave_t:
                self.stun = self.wave_stun                                     # 머리 착지 → 경직
            for i, seg in enumerate(self.segs):
                land = i * config.WAVE_STEP + config.WAVE_HOLD                 # 마디 i가 내려앉는 시각
                if before < land <= self.wave_t:
                    seg.squash = config.WAVE_SQUASH_TIME                       # 착지 → 납작
            if self.wave_t >= self.wave_length():
                self.wave_t = None
                self.wave_cool = config.WAVE_COOLDOWN
        else:
            self.wave_cool = max(0.0, self.wave_cool - dt)

    def sprint_frac(self):
        # 질주 정도 0(걷기) ~ 1(최고 속도 질주)
        return (self.sprint_k - 1) / (config.SPRINT_SPEED - 1)

    def update(self, target_x, target_y, dt, sprint=False):
        self.sprint = sprint
        # 관성: 질주 배율이 목표로 따라간다. 누를 땐 빠르게(ACCEL), 뗄 땐 천천히(DECEL) → 떼도 한동안 밀려감
        goal = config.SPRINT_SPEED if sprint else 1.0
        rate = config.SPRINT_ACCEL if goal > self.sprint_k else config.SPRINT_DECEL
        self.sprint_k += (goal - self.sprint_k) * min(1, rate * dt)
        self.update_wave(dt)
        before = [(seg.x, seg.y) for seg in self.segs]
        if self.invincible(0):
            self.dash_head(dt)                   # 1~2. WAVE: 머리가 공중에 있는 동안은 점프 돌진 (조종 불가)
        elif self.stun > 0:
            self.speed = 0.0                     # 1~2. WAVE 착지 경직: 움직이지도 돌지도 않음
        else:
            self.move_head(target_x, target_y, dt)   # 1~2. 머리 회전·전진
        if self.knock_vx or self.knock_vy:       # 튕겨 나감: 머리를 밀고, 속도는 지수적으로 줄어듦
            self.segs[0].x += self.knock_vx * dt
            self.segs[0].y += self.knock_vy * dt
            k = math.exp(-config.KNOCK_DECAY * dt)
            self.knock_vx, self.knock_vy = self.knock_vx * k, self.knock_vy * k
            if abs(self.knock_vx) + abs(self.knock_vy) < 5:
                self.knock_vx = self.knock_vy = 0.0
        self.follow(dt)                          # 3. 나머지 마디는 앞 마디에 끌려온다 (거리 제약)
        for seg, (px, py) in zip(self.segs, before):
            if dt > 0:
                seg.vx, seg.vy = (seg.x - px) / dt, (seg.y - py) / dt   # 마디 속도 = 이번 프레임 이동량 / 시간
        self.update_legs(dt)                     # 4. 다리
        if self.dying is not None:
            self.update_dying(dt)                # 데스 애니메이션 (마디 탈락·먼지 대신)
        else:
            self.drag_dust(dt)                   # D: 다리 없이 끌리는 마디의 먼지
            if not self.in_funnel:
                self.drop_segments(dt)           # 다리를 모두 잃은 마디 탈락 (깔때기 속에선 그대로 끌려 들어감)
        self.update_height(dt)                   # 5. 착지 반동 (+ 질주 중 착지 흙먼지)
        self.effects.update(dt, self)            # 6. 효과

    def drop_segments(self, dt):
        # 다리를 모두 잃은 마디(머리 제외)는 DROP_DELAY초 끌리다 떨어져 나가고 앞뒤 마디가 이어진다 (PRD 5.4)
        for d in self.dropped:
            d[4] += dt
            d[2] += d[5] * dt
            d[5] *= max(0.0, 1 - 3 * dt)                 # 도는 게 점점 멈춤
        self.dropped = [d for d in self.dropped if d[4] < config.DROP_LIFE]
        for i in range(len(self.segs) - 1, 0, -1):       # 꼬리 쪽부터, 머리(0)는 빼고
            seg = self.segs[i]
            seg.legless = seg.legless + dt if not seg.legs else 0.0
            if seg.legless < config.DROP_DELAY:
                continue
            self.dropped.append([seg.x, seg.y, seg.angle, self.seg_size(i), 0.0, config.DROP_SPIN * random.choice((-1, 1))])
            self.effects.add_puff(seg.x, seg.y)
            del self.segs[i]
            del self.gaps[i]
            if i < len(self.segs):
                # 뒤 마디는 지금 거리에서 시작해 초당 WAVE_RESTORE로 줄어들며 앞 마디에 붙는다 (순간이동 없이)
                front, back = self.segs[i - 1], self.segs[i]
                self.gaps[i] = max(config.SEG_SPACING, math.hypot(front.x - back.x, front.y - back.y))

    def drag_dust(self, dt):
        # D: 다리가 하나도 없는 마디가 움직이면 바닥을 긁으며 먼지가 난다
        self.dust_timer -= dt
        if self.dust_timer > 0:
            return
        self.dust_timer = config.DRAG_DUST
        for seg in self.segs:
            if not seg.legs and math.hypot(seg.vx, seg.vy) > 20:
                self.effects.add_puff(seg.x, seg.y)

    def update_height(self, dt):
        self.stagger_gap -= dt
        # 이번 프레임에 착지한 발: 착지 이벤트를 알리고, 그 수만큼 몸을 아래로 툭 친다 (질주 중엔 더 세게)
        landed = 0
        for leg in self.all_legs():
            if leg.landed:
                landed += 1
                leg.landed = False
                if self.on_land is not None:
                    self.on_land(leg)                                     # 착지 이벤트 (PRD 5.3: 착지하는 순간 한 번)
                if leg.partner is None and self.stagger_gap <= 0 and self.wave_t is None:
                    # 비틀거림: 혼자 버티던 다리가 디디는 순간 몸이 다리 없는 쪽으로 휘청 (왼쪽 다리면 오른쪽으로 = 각도 −)
                    # 세기 = 0.4 + 0.6 × 불균형: 다리 하나만 잃어도 휘청이고, 한쪽을 다 잃으면 가장 크게
                    strength = config.STAGGER_MIN + (1 - config.STAGGER_MIN) * abs(self.imbalance())
                    self.stagger_v = -leg.side * config.STAGGER_KICK * strength * random.uniform(0.7, 1.2)
                    self.stagger_gap = config.STAGGER_GAP * random.uniform(1.0, 1.6)
                if leg.from_air:
                    leg.from_air = False
                    self.effects.add_puff(leg.foot_x, leg.foot_y)        # WAVE 점프 착지 → 흙먼지
                    self.height_v -= config.WAVE_LAND_KICK - config.LAND_KICK   # 더 세게 툭 (아래에서 LAND_KICK을 더함)
                elif self.sprint_frac() > config.PUFF_MIN_SPRINT:
                    self.effects.add_puff(leg.foot_x, leg.foot_y)        # 질주 중 착지 → 흙먼지
        kick = config.LAND_KICK * (1 + (config.SPRINT_LAND_KICK - 1) * self.sprint_frac())
        self.height_v -= kick * landed
        # 용수철: 원래 높이로 당기는 힘 − 흔들림을 줄이는 힘 → 눌렸다가 살짝 튀어 오른 뒤 가라앉음
        rest = config.BODY_HEIGHT - config.SPRINT_CROUCH * self.sprint_frac()   # 질주 중엔 몸을 낮춤 (웅크린 자세)
        acc = -config.BODY_SPRING * (self.height - rest) - config.BODY_DAMP * self.height_v
        self.height_v += acc * dt
        self.height += self.height_v * dt
        lo, hi = config.BODY_HEIGHT - config.BODY_BOUNCE_MAX, config.BODY_HEIGHT + config.BODY_BOUNCE_MAX
        self.height = max(lo, min(hi, self.height))

    def move_head(self, target_x, target_y, dt):
        head = self.segs[0]
        dist = math.hypot(target_x - head.x, target_y - head.y)    # 커서까지 거리
        want_speed = 0.0                                            # 이번 프레임에 내고 싶은 속도
        if dist >= config.BOX_STOP_DIST:                            # 커서 위에 도착하면 회전하지 않음 (가까우면 방향이 흔들려 떨기 때문)
            # 1. 커서 쪽으로 회전 — 초당 BOX_TURN_SPEED rad 까지만, 질주 중엔 둔해짐 (대가)
            want = math.atan2(target_y - head.y, target_x - head.x)     # 커서 방향
            diff = (want - head.angle + math.pi) % (2 * math.pi) - math.pi   # 돌아야 할 양 (-π ~ π)
            max_turn = config.BOX_TURN_SPEED * (1 - config.SPRINT_TURN_LOSS * self.sprint_frac()) * dt
            # A: 다리 불균형 — 없는 쪽(오른쪽이면 각도 −)으로 도는 건 쉽고, 반대쪽은 어렵다
            imb = self.imbalance()
            toward_missing = (diff < 0) == (imb > 0)
            max_turn *= 1 + config.LIMB_TURN_BIAS * abs(imb) * (1 if toward_missing else -1)
            head.angle += max(-max_turn, min(max_turn, diff))
            head.angle = (head.angle + math.pi) % (2 * math.pi) - math.pi     # 각도를 -π ~ π 로 유지

            # 2. 내고 싶은 속도
            want_speed = config.BOX_BASE_SPEED + config.BOX_SPEED_PER_PAIR * (len(self.all_legs()) / 2)   # 120 + 8 × 다리 쌍
            want_speed = min(want_speed, dist * config.BOX_SLOW_FACTOR)        # 커서 가까이 가면 감속
            want_speed *= max(config.BOX_MIN_FACING, math.cos(diff))           # 커서와 다른 방향을 볼수록 느리게 (뒤돌 때 거의 제자리 회전)
            # 밀려가기: 들린 발이 적을수록(디딘 발이 많을수록) 빠르게. lifted 0 = 전부 디딤, 1 = 걸을 수 있는 다리가 모두 가장 높이
            legs = self.all_legs()
            lifted = sum(leg.lift for leg in legs) / (config.LEG_LIFT * max(1, len(legs) // 2))
            want_speed *= 1 + config.BODY_SURGE * (0.5 - lifted)               # 평균 속도는 그대로, ×(1 ± SURGE/2) 사이에서 출렁
            want_speed *= self.sprint_k                                        # 좌클릭 질주 (관성 있는 배율)
            want_speed *= self.leg_speed()                                     # 다리 수 배율 (적으면 확 느려짐)
            # C: 짝 없는 다리가 걸음 중이면 절뚝이며 느려짐 / D: 다리 없이 끌리는 마디마다 느려짐
            if any(leg.partner is None and leg.stepping for leg in legs):
                want_speed *= 1 - config.LIMP_SLOW
            want_speed *= (1 - config.DRAG_SLOW) ** sum(1 for seg in self.segs if not seg.legs)
            want_speed *= 1 - min(config.COMMENT_SLOW_MAX, config.COMMENT_SLOW * self.burden)   # 달라붙은 댓글 벌레

        # 3. 제동: 속도는 바로 올릴 수 있지만 줄일 때는 brake(px/s²)보다 빨리 못 줄인다.
        #    걸을 땐 브레이크가 세서 거의 바로 서고, 질주 중엔 약해서 커서를 지나쳐 미끄러진다 (대가)
        if want_speed >= self.speed:
            self.speed = want_speed
        else:
            brake = config.BRAKE_WALK + (config.BRAKE_SPRINT - config.BRAKE_WALK) * self.sprint_frac()
            self.speed = max(want_speed, self.speed - brake * dt)
        # A: 움직이는 동안 다리가 없는 쪽으로 계속 끌려 돈다 (커서로 계속 보정해야 똑바로 감)
        moving = min(1.0, self.speed / config.BOX_BASE_SPEED)
        head.angle -= config.LIMB_DRIFT * self.imbalance() * moving * dt
        # 비틀거림: 휘청 회전이 남아 있으면 그만큼 꺾이고 느려진다. 회전은 지수적으로 사라져 다시 커서 쪽으로
        head.angle += self.stagger_v * dt
        self.speed *= 1 - config.STAGGER_SLOW * min(1.0, abs(self.stagger_v) / config.STAGGER_KICK) * dt * 10
        self.stagger_v *= math.exp(-config.STAGGER_DECAY * dt)
        head.x += math.cos(head.angle) * self.speed * dt
        head.y += math.sin(head.angle) * self.speed * dt

    def update_legs(self, dt):
        # (1) 어깨·이상적 위치: 다리 기울기는 머리 마디 +LEG_TILT(앞) → 꼬리 마디 -LEG_TILT(뒤)로 고르게
        n = len(self.segs)
        for i, seg in enumerate(self.segs):
            # 좌우 쏠림: 한쪽 다리가 들리면 몸이 반대쪽(디딘 쪽)으로. 왼쪽(+) 다리가 들리면 오른쪽으로
            left = sum(leg.lift for leg in seg.legs if leg.side > 0)            # 다리를 잃었으면 그쪽은 0
            right = sum(leg.lift for leg in seg.legs if leg.side < 0)
            sway = config.BODY_SWAY * (right - left) / config.LEG_LIFT
            # B: 한쪽 다리만 남은 마디는 없는 쪽으로 쏠린다 (왼쪽만 남으면 오른쪽으로)
            if len(seg.legs) == 1:
                sway -= config.LEAN_PX * seg.legs[0].side
            seg.ox = math.cos(seg.angle + math.pi / 2) * sway
            seg.oy = math.sin(seg.angle + math.pi / 2) * sway
            tilt = config.LEG_TILT * (1 - 2 * i / (n - 1)) if n > 1 else 0.0
            sweep = config.SPRINT_SWEEP * self.sprint_frac()                      # 질주 중엔 다리를 뒤로 젖힘
            air = self.air(i)
            for leg in seg.legs:
                leg.stride = 1 + (config.SPRINT_STRIDE - 1) * self.sprint_frac()   # 질주: 보폭 커짐
                leg.air = air                                                     # WAVE 공중 높이 (뜬 마디의 다리는 접힘)
                leg.body_h = self.seg_h(i)                                        # 지금 마디 높이 (반동 + 점프 − 처짐)
                leg.lift_scale = 1 + config.SPRINT_LIFT * self.sprint_frac()      # 질주 중엔 발을 더 높이 차올림
                leg.update_pose(seg, self.seg_size(i), tilt - sweep, tilt)
        legs = self.all_legs()
        # (2) 걷는 중인 다리 진행 (착지·순간이동 처리)
        for leg in legs:
            leg.update_step(dt)
        # (3) 새 걸음 시작: 이상적 위치에서 가장 멀리 벗어난 다리부터.
        #     동시에 걷는 다리는 전체의 절반까지, 같은 마디 반대쪽 다리가 걷는 중이면 기다린다 (번갈아 걷기)
        stepping = sum(1 for leg in legs if leg.stepping)
        limit = max(1, len(legs) // 2)
        waiting = [leg for leg in legs if leg.air == 0 and leg.wants_step()]   # 공중 다리는 걷지 않음
        waiting.sort(key=lambda leg: (leg.overstretched(), leg.distance()), reverse=True)   # 다 펴진 다리가 가장 먼저
        for leg in waiting:
            if stepping >= limit:
                break
            if leg.partner is not None and leg.partner.stepping:
                continue
            leg.start_step()
            stepping += 1
        # (4) 무릎
        for leg in legs:
            leg.solve_knee()

    def follow(self, dt):
        # 머리에서 꼬리 순서로: 마디 i를 마디 i-1에서 정확히 gaps[i] 떨어진 곳으로 당긴다
        # gaps[i]는 평소 19px. WAVE 중에는:
        #   아직 뛰기 전인 마디 → 제자리에 버팀: 간격이 지금 거리만큼 늘어남 (최대 19 × 1.6)
        #   뛰어오른 마디 / 착지한 마디 / 파동이 끝난 뒤 → 앞 마디로 따라붙음: 간격이 초당 WAVE_RESTORE px씩 19까지 줄어듦
        base = config.SEG_SPACING
        while len(self.gaps) < len(self.segs):       # 마디가 늘어나면 (S07) 간격도 추가
            self.gaps.append(base)
        for i in range(1, len(self.segs)):
            front, seg = self.segs[i - 1], self.segs[i]
            dx, dy = front.x - seg.x, front.y - seg.y
            d = math.hypot(dx, dy)
            if d == 0:
                continue
            if self.wave_t is not None and self.wave_t < i * config.WAVE_STEP:   # 파도가 아직 안 닿은 마디
                self.gaps[i] = min(base * config.WAVE_STRETCH, max(self.gaps[i], d))   # 버팀: 늘어나기만
            else:
                self.gaps[i] = max(base, self.gaps[i] - config.WAVE_RESTORE * dt)      # 따라붙음: 줄어들기만
            seg.x = front.x - dx / d * self.gaps[i]          # 앞 마디 → 이 마디 방향으로 gaps[i]만큼
            seg.y = front.y - dy / d * self.gaps[i]
            seg.angle = math.atan2(dy, dx)                   # 앞 마디를 바라봄

    def draw_seg(self, *args, **kw):
        # 마디 하나 그리기 — 사각형은 네모 마디 (삼각형 TriBody는 세모로 바꿔 그림)
        draw_segment(*args, **kw)

    def busy(self):
        # 칸·껍데기 위에 '서 있는' 시간을 세지 않을 때 (삼각형 돌진 중 — 지나가기만 하는 중)
        return False

    def hidden(self, i):
        # 마디 i가 안 보이는지: 깔때기 주둥이 속으로 들어갔거나, 설치 중 아직 안 만들어짐
        if self.built is not None and i >= self.built:
            return True
        return self.hide_below is not None and self.segs[i].y < self.hide_below

    def build_total(self):
        # 설치 연출의 몸 조각 수 — 사각형·삼각형은 마디 하나(다리 포함)가 한 조각
        return len(self.segs)

    def visible_legs(self):
        # 그릴 다리: 보이는 마디의 다리만
        return [leg for i, seg in enumerate(self.segs) if not self.hidden(i) for leg in seg.legs]

    def draw(self, camera):
        # 1. 그림자를 먼저 전부 깐다 (몸·다리 위에 그림자가 겹치지 않게)
        for leg in self.visible_legs():
            leg.draw_shadow(camera)
        for i, seg in enumerate(self.segs):
            if self.hidden(i):
                continue
            size = self.seg_size(i)
            along, across = self.shape(i)
            sx, sy = camera.to_screen(seg.x + seg.ox, seg.y + seg.oy)
            k = self.seg_h(i) / config.BODY_HEIGHT                                # 높이에 비례해 그림자가 멀어짐 (점프하면 멀리, 처지면 가까이)
            fill_rect_rotated(sx + config.SHADOW_DX * k, sy + config.SHADOW_DY * k, size * along + 2, size * across + 2, seg.angle,
                              (0, 0, 0), config.SHADOW_ALPHA)
        self.effects.draw_ground(camera)       # 흙먼지 (바닥)
        self.effects.draw_cuts(camera)         # 잘린 다리 (바닥)
        for x, y, angle, size, age, spin in self.dropped:   # 떨어진 마디: 바닥에 붙어 흐려짐
            sx, sy = camera.to_screen(x, y)
            draw_segment(sx, sy, size, angle, ghost=age > config.DROP_LIFE / 2)
        self.effects.draw_ghosts(camera)       # 질주 잔상
        # 2. 다리 (마디 아래에)
        for leg in self.visible_legs():
            leg.draw(camera, self.blink())
        # 늘어난 마디 사이 연결선: 가늘고 흐리게 (WAVE로 몸이 늘어났을 때만)
        for i in range(1, len(self.segs)):
            if self.gaps[i] > config.SEG_SPACING + 1:
                a, b = self.segs[i - 1], self.segs[i]
                ax, ay = camera.to_screen(a.x + a.ox, a.y + a.oy)
                bx, by = camera.to_screen(b.x + b.ox, b.y + b.oy)
                draw_line(ax, ay + self.seg_h(i - 1) * config.VIEW_TILT,
                          bx, by + self.seg_h(i) * config.VIEW_TILT, 1, config.COLOR_OUTLINE, config.WAVE_LINK_ALPHA)
        # 3. 마디: 꼬리부터 그려서 머리가 맨 위에 오게 한다. 몸은 height(+점프 높이)만큼 떠 있으니 그만큼 화면 위로
        for i in range(len(self.segs) - 1, -1, -1):
            seg = self.segs[i]
            if self.hidden(i):
                continue
            size = self.seg_size(i)
            sx, sy = camera.to_screen(seg.x + seg.ox, seg.y + seg.oy)
            if self.glitch():
                # 글리치: 빨강·하늘색 잔상이 좌우로 어긋나고, 몸이 덜덜 끊기듯 튄다 (프레임마다 다르게)
                g = config.DIE_GLITCH_SHIFT
                jx, jy = random.choice((-2, 0, 2)), random.choice((-1, 0, 1))
                fill_rect_rotated(sx - g + jx, sy + self.seg_h(i) * config.VIEW_TILT, size, size, seg.angle, config.COLOR_RED, 0.5)
                fill_rect_rotated(sx + g + jx, sy + self.seg_h(i) * config.VIEW_TILT + jy, size, size, seg.angle, config.COLOR_SKY, 0.5)
                sx, sy = sx + jx, sy + jy
            self.draw_seg(sx, sy + self.seg_h(i) * config.VIEW_TILT, size, seg.angle, self.invincible(i) or self.blink(), *self.shape(i),
                         flash=seg.flash / config.HIT_FLASH, glow=self.glow(i), dots=self.stored_in(i))
        # 머리 앞쪽 가장자리 근처에 주황 점 — 어느 쪽이 앞인지 표시
        if self.hidden(0) or self.eye_out:
            return
        head = self.segs[0]
        lift = self.seg_h(0) * config.VIEW_TILT
        hx, hy = camera.to_screen(head.x + head.ox, head.y + head.oy)
        r = config.BOX_HEAD_SIZE * self.shape(0)[0] / 2 - config.BOX_EYE_SIZE / 2 - 1     # 중심에서 점까지 거리 (늘어나면 앞 가장자리도)
        ex, ey = hx + math.cos(head.angle) * r, hy + lift + math.sin(head.angle) * r
        if self.glitch():
            # 죽음: 눈이 × (가는 선 두 개를 엇갈리게)
            for a in (head.angle + math.pi / 4, head.angle - math.pi / 4):
                fill_rect_rotated(ex, ey, config.EYE_CLOSED_THICK, config.BOX_EYE_SIZE + 3, a, config.COLOR_ORANGE)
        elif self.stun > 0:
            # 착지 경직 중: 눈을 감음 — 앞뒤로 얇고 옆으로 긴 가는 선
            fill_rect_rotated(ex, ey, config.EYE_CLOSED_THICK, config.BOX_EYE_SIZE + 2, head.angle, config.COLOR_ORANGE)
        else:
            fill_rect_rotated(ex, ey, config.BOX_EYE_SIZE, config.BOX_EYE_SIZE, head.angle, config.COLOR_ORANGE)


def draw_segment(x, y, size, angle, ghost=False, along=1.0, across=1.0, flash=0.0, glow=0.0, dots=0):
    # 크롤러 마디 그리기 — Body와 다리 파츠(world/objects.py)가 같이 쓴다 (파츠가 크롤러 조각처럼 보이게)
    # 입체감 있는 사각 마디 하나 (화면 좌표). 빛은 LIGHT_DIR(왼쪽 위)에서 온다고 본다
    # ghost = WAVE로 공중에 뜬(무적) 마디: 전체를 WAVE_GHOST배로 흐리게 → 유령처럼 비침
    # along, across = 바라보는 방향 길이·폭 배율 (WAVE 공중엔 길쭉, 착지 땐 납작 — 평소 1, 1 = 정사각형)
    # flash = 피격 번쩍임 0~1 (빨간 덧칠 진하기), glow = 소화 빛 0~1, dots = 마디 안에 보이는 저장 조각 수
    lx, ly = config.LIGHT_DIR
    a = config.WAVE_GHOST if ghost else 1.0
    w, hgt = size * along, size * across
    # 반투명 몸 채움
    fill_rect_rotated(x, y, w, hgt, angle, config.COLOR_BODY, config.BOX_BODY_ALPHA * a)
    # 윗면 하이라이트: 작은 밝은 사각형을 빛 쪽으로 살짝 옮겨 겹침 → 볼록해 보임
    hs = config.BOX_HIGHLIGHT_SIZE
    shift = size * config.BOX_HIGHLIGHT_SHIFT
    fill_rect_rotated(x + lx * shift, y + ly * shift, w * hs, hgt * hs, angle, config.COLOR_BODY_LIGHT, config.BOX_HIGHLIGHT_ALPHA * a)
    # 테두리: 네 변을 각각 빛을 받는 정도에 따라 밝게/어둡게
    c, s = math.cos(angle), math.sin(angle)
    hw, hh = w / 2, hgt / 2
    corners = []
    for px, py in [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]:
        corners.append((x + px * c - py * s, y + px * s + py * c))    # 회전 변환
    for k in range(4):
        x1, y1 = corners[k]
        x2, y2 = corners[(k + 1) % 4]
        edge = math.hypot(x2 - x1, y2 - y1) or 1
        nx, ny = (y2 - y1) / edge, -(x2 - x1) / edge          # 변의 바깥쪽 방향 (단위 벡터)
        lit = (nx * lx + ny * ly + 1) / 2                     # 빛을 받는 정도 0(등진 쪽) ~ 1(정면)
        f = config.EDGE_DARK + (1 - config.EDGE_DARK) * lit   # 밝기 배율
        color = (int(config.COLOR_OUTLINE[0] * f), int(config.COLOR_OUTLINE[1] * f), int(config.COLOR_OUTLINE[2] * f))
        draw_line(x1, y1, x2, y2, 1, color, a)
    if flash > 0:
        fill_rect_rotated(x, y, w, hgt, angle, config.COLOR_RED, 0.8 * flash)   # 피격: 빨갛게 번쩍
    # 몸 안에 저장된 데이터: 반투명 마디 속에 하늘색 조각이 3 × 3 격자로 쌓인다 (마디 방향대로 돌려서)
    if dots:
        c, s = math.cos(angle), math.sin(angle)
        step = size * 0.24
        for k in range(dots):
            gx, gy = (k % 3 - 1) * step, (k // 3 - 1) * step
            fill_rect_rotated(x + gx * c - gy * s, y + gx * s + gy * c, config.STORE_DOT, config.STORE_DOT, angle,
                              config.COLOR_SKY, 0.85 * a)
    if glow > 0:
        fill_rect_rotated(x, y, w, hgt, angle, config.COLOR_SKY, 0.45 * glow * a)   # 소화 빛
