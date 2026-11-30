# 터치 조작 (웹 버전, web 브랜치) — 손가락이 화면에 처음 닿으면 켜지고, 그때부터 조이스틱·버튼이 반투명하게 보인다.
#   □·○: 왼쪽 절반 아무 데나 대면 그 자리에 조이스틱이 생김(떠다니는 조이스틱). 민 방향·세기만큼 크롤러 앞쪽이 목표
#        오른쪽 아래 [달리기] 누르는 동안 질주(○는 더 세게 가속) · [대쉬] 톡 = 우클릭 능력 (WAVE · BALL)
#   △:  가고 싶은 곳을 톡 = 그 자리로 돌진 (지금 좌클릭과 같음) · [대쉬] = FOLD
#   오른쪽 위 [II] 또는 위쪽 주소 띠를 톡 = 일시정지 (ESC)
#   눈알 고르기(일시정지 · 설치 마법사 · 깔때기 뒤): 조이스틱으로 밀어도, 가고 싶은 곳을 톡 해도 그쪽으로 뜀
# 좌표: 화면 좌표(1280×720, 원점 왼쪽 아래, y 위로). 손가락 이벤트의 y(위가 0)는 받을 때 뒤집는다.
import math

import config
from ui.draw import fill_disc, draw_circle, draw_static_text, text_width

on = [False]             # 터치 모드 (손가락이 한 번이라도 닿으면 켜짐, 마우스를 움직이면 꺼짐)
stick = {'id': None, 'ox': 0.0, 'oy': 0.0, 'x': 0.0, 'y': 0.0}   # 조이스틱을 잡은 손가락 · 처음 댄 자리 · 지금 자리
run_id = [None]          # [달리기]를 누르고 있는 손가락
tap = [None]             # 눈알 고르기에서 톡 한 자리 (화면 좌표) — 눈알이 그쪽으로 뜀
ripples = []             # 터치한 자리에 잠깐 퍼지는 고리 [x, y, 지난 시간] — 눌린 자리를 눈으로 확인
logo_hold = [None, 0.0]  # 'CRAWL.EXE'(위쪽 띠 왼쪽)를 누르고 있는 손가락 · 누른 시간 → 1초면 디버그 메뉴
dev_toggle = [False]     # 디버그 메뉴를 열거나 닫으라는 신호 (play_mode가 읽고 끔)


def buttons(kind):
    # 버튼 [(이름, x, y, 반지름, 글)] — △는 달리기가 없음
    name = {'box': 'WAVE', 'tri': 'FOLD', 'orb': 'BALL'}.get(kind, '')
    out = [('dash', config.TOUCH_DASH[0], config.TOUCH_DASH[1], config.TOUCH_DASH_R, '대쉬', name)]
    if kind != 'tri':
        out.append(('run', config.TOUCH_RUN[0], config.TOUCH_RUN[1], config.TOUCH_RUN_R, '달리기', ''))
    return out


def hit_button(kind, x, y):
    for name, bx, by, r, label, sub in buttons(kind):
        if math.hypot(x - bx, y - by) <= r * 1.15:            # 조금 넉넉하게
            return name
    return None


def down(fid, x, y, kind, eye=False, can_pause=True):
    # 손가락이 닿음 (x, y는 화면 좌표, y 위로). eye: 눈알 고르기 중 · can_pause: 지금 일시정지를 쓸 수 있는지.
    # 돌려주는 값: 'dash' · 'pause' · ('tap', x, y)(△ 이동) · None
    on[0] = True
    ripples.append([x, y, 0.0])
    if x < config.TOUCH_LOGO_W and y > config.SCREEN_H - config.TOUCH_LOGO_H:
        logo_hold[0], logo_hold[1] = fid, 0.0                # CRAWL.EXE: 길게 누르면 디버그 메뉴 (일시정지 아님)
        return None
    near_pause = math.hypot(x - config.TOUCH_PAUSE[0], y - config.TOUCH_PAUSE[1]) <= config.TOUCH_PAUSE_R * 1.3
    if can_pause and (y > config.SCREEN_H - config.HUD_BAR_H or near_pause):
        return 'pause'                                       # [II] · 위쪽 주소 띠
    if eye:
        tap[0] = (x, y)                                      # 눈알: 톡 한 자리로 (끌면 조이스틱이 이김)
    else:
        b = hit_button(kind, x, y)
        if b == 'dash':
            return 'dash'
        if b == 'run':
            run_id[0] = fid
            return None
        if kind == 'tri':
            return ('tap', x, y)
    if x < config.SCREEN_W * config.TOUCH_STICK_AREA and stick['id'] is None:
        r = config.TOUCH_STICK_R                             # 조이스틱: 댄 자리가 가운데 (화면 밖으로 안 나가게)
        stick.update(id=fid, ox=max(r, min(config.SCREEN_W - r, x)), oy=max(r, min(config.SCREEN_H - config.HUD_BAR_H - r, y)),
                     x=x, y=y)
    return None


def move(fid, x, y, kind):
    if fid == stick['id']:
        stick['x'], stick['y'] = x, y
        return None
    if kind == 'tri' and fid != run_id[0] and hit_button(kind, x, y) is None and y <= config.SCREEN_H - config.HUD_BAR_H:
        return ('aim', x, y)                                 # △: 끌면 조준점이 따라감
    return None


def up(fid):
    if fid == logo_hold[0]:
        logo_hold[0] = None
    if fid == stick['id']:
        stick['id'] = None
    if fid == run_id[0]:
        run_id[0] = None


def vector():
    # 조이스틱 (vx, vy) — 길이 0~1, 가운데 근처는 0 (y 위로)
    if stick['id'] is None:
        return 0.0, 0.0
    dx, dy = stick['x'] - stick['ox'], stick['y'] - stick['oy']
    d = math.hypot(dx, dy)
    r = config.TOUCH_STICK_R
    if d < r * config.TOUCH_DEAD:
        return 0.0, 0.0
    k = min(1.0, d / r) / d
    return dx * k, dy * k


def running():
    return run_id[0] is not None


def update(dt):
    if logo_hold[0] is not None:
        logo_hold[1] += dt
        if logo_hold[1] >= config.TOUCH_LOGO_HOLD:
            logo_hold[0] = None
            dev_toggle[0] = True
    for r in ripples:
        r[2] += dt
    ripples[:] = [r for r in ripples if r[2] < 0.35]


def draw(kind, show_buttons=True, eye=False, can_pause=True):
    # 반투명 조이스틱·버튼 (HUD 위에). 눈알 고르기 중엔 △도 조이스틱. [II]는 일시정지를 쓸 수 있을 때만
    for x, y, t in ripples:                                  # 눌린 자리
        k = t / 0.35
        draw_circle(x, y, 10 + 30 * k, 2, (255, 255, 255), 0.6 * (1 - k))
    if can_pause:
        px, py = config.TOUCH_PAUSE
        fill_disc(px, py, config.TOUCH_PAUSE_R, (255, 255, 255), 0.16)
        draw_circle(px, py, config.TOUCH_PAUSE_R, 2, (255, 255, 255), 0.45)
        draw_static_text(px - text_width('II', 16, 'bold') / 2, py - 11, 'II', 16, (255, 255, 255), 0.85, 'bold')
    if kind != 'tri' or eye:
        r = config.TOUCH_STICK_R
        if stick['id'] is None:
            ox, oy, kx, ky, a = config.TOUCH_STICK_HOME[0], config.TOUCH_STICK_HOME[1], 0.0, 0.0, 0.18
        else:
            vx, vy = vector()
            ox, oy, kx, ky, a = stick['ox'], stick['oy'], vx * r, vy * r, 0.35
        fill_disc(ox, oy, r, (255, 255, 255), a * 0.5)
        draw_circle(ox, oy, r, 2, (255, 255, 255), a + 0.15)
        fill_disc(ox + kx, oy + ky, r * 0.42, (255, 255, 255), a + 0.25)
    if not show_buttons:
        return
    for name, bx, by, br, label, sub in buttons(kind):
        held = name == 'run' and running()
        fill_disc(bx, by, br, config.COLOR_ORANGE if held else (255, 255, 255), 0.35 if held else 0.16)
        draw_circle(bx, by, br, 2, (255, 255, 255), 0.45)
        draw_static_text(bx - text_width(label, 18, 'bold') / 2, by - 4 if sub else by - 12, label, 18, (255, 255, 255), 0.85, 'bold')
        if sub:
            draw_static_text(bx - text_width(sub, 12, 'bold') / 2, by - 22, sub, 12, (255, 220, 160), 0.8, 'bold')
