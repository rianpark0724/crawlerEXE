# 그리기 — 웹(pygbag) 버전. ui/draw_pico.py와 함수 이름·인자·좌표 규칙이 같다 (화면 좌표: 1280×720, 원점 왼쪽 아래, y 위로).
# 브라우저에서는 GPU 렌더러를 못 써서 pygame의 surface에 그린다. 0단계 측정(폰 크롬)에서 알게 된 것:
#   - 화면 전체 반투명 층이 가장 비쌈 → 반투명은 그리는 것 하나하나에만 (그 도형 크기만 한 작은 투명 surface로)
#   - 해상도를 줄이면 기본 비용이 크게 줄어듦 → 폰은 0.75배(960×540)로 그리고 브라우저가 화면에 맞게 키움
#   - 글자·그림은 미리 만들어 캐시 (색·크기마다 한 번)
# 창·입력(open_canvas, get_events …)도 여기서 만든다 — ui/screen.py가 가져감.
# 웹 pygame에는 pygame.gfxdraw(섞어 그리기)가 없다 → 반투명 도형은 작은 투명 surface에 그려 얹는다 (alpha_shape).
import math
import os
import random

import pygame

import config

S = 1.0                  # 그리기 배율 (open_canvas가 정함: 폰 0.75, PC 1.0)
SW, SH = config.SCREEN_W, config.SCREEN_H
screen = None            # 브라우저 화면 (줄인 크기)
cur = None               # 지금 그리는 곳 (화면 또는 render_into의 텍스처)
add_mode = [False]       # blend_add(True) 동안 '더하기' 섞기
FONT_DIR = os.path.join(config.BASE_DIR, 'assets', 'fonts')
FONT_FILES = {'ui': 'NotoSansKR-Regular.otf', 'bold': 'NotoSansKR-Bold.otf', 'mono': 'NotoSansKR-Regular.otf'}


def is_mobile():
    # 브라우저가 휴대폰·패드인지 (사용자 에이전트 글로 판단)
    try:
        from platform import window             # pygbag이 주는 브라우저 window
        ua = str(window.navigator.userAgent)
        return any(k in ua for k in ('Mobi', 'Android', 'iPad', 'iPhone'))
    except Exception:
        return False


# ── 창 ──
def open_canvas(w=SW, h=SH, sync=False, **kw):
    global screen, cur, S
    pygame.mixer.pre_init(22050, -16, 2, 2048)  # 소리: 원본(22050Hz)과 같게, 버퍼는 크게 — 한 프레임이 늦어도 소리가 끊기지(지직) 않게
    pygame.init()
    pygame.font.init()                          # 브라우저에선 pygame.init()이 글꼴을 켜 주지 않음
    S = 0.75 if is_mobile() else 1.0
    if is_mobile():
        go_fullscreen()                         # 폰: 다음 터치(손을 뗄 때)부터 전체 화면·가로 고정
    screen = pygame.display.set_mode((int(w * S), int(h * S)))
    cur = screen


full = [False]


FULLSCREEN_JS = """
(function () {
  if (window.crawlFull) return;
  window.crawlFull = true;
  function go() {
    var el = document.documentElement;
    if (document.fullscreenElement || !el.requestFullscreen) return;
    el.requestFullscreen({navigationUI: 'hide'}).then(function () {
      if (screen.orientation && screen.orientation.lock) screen.orientation.lock('landscape').catch(function () {});
    }).catch(function () {});
  }
  document.addEventListener('touchend', go, true);
  document.addEventListener('click', go, true);
})();
"""


def go_fullscreen():
    # 폰: 전체 화면 + 가로 고정 (주소창·시스템 막대가 사라져 화면이 커짐).
    # 브라우저는 '사용자가 누른 그 순간(브라우저의 터치 처리 안)'에만 전체 화면을 허락한다 → 파이썬에서 직접 부르면 거절됨.
    # 그래서 처음 한 번 페이지에 자바스크립트 리스너를 달아 두고, 손가락을 뗄 때마다 그 리스너가 전체 화면을 요청한다
    if full[0]:
        return
    full[0] = True
    try:
        from platform import window
        window.eval(FULLSCREEN_JS)
    except Exception:
        pass


def close_canvas():
    pygame.quit()


def clear_canvas():
    global cur
    cur = screen
    screen.fill((0, 0, 0))


fps_text = [None, 0.0]


def update_canvas():
    flush_add()
    # 웹 시험 중: 오른쪽 아래에 fps (폰에선 F1 디버그를 못 켜서)
    import game_framework
    if fps_text[0] is None or abs(game_framework.fps - fps_text[1]) >= 1:
        fps_text[1] = game_framework.fps
        fps_text[0] = get_font(12, 'ui', True).render('%.0f fps' % game_framework.fps, True, (120, 220, 140))
    screen.blit(fps_text[0], (screen.get_width() - fps_text[0].get_width() - 22 * S, screen.get_height() - fps_text[0].get_height() - 4))
    pygame.display.flip()


def hide_lattice():
    pass


# ── 입력: pygame 이벤트를 pico2d 이벤트 모양(type · key · x · y · button)으로 ──
SDL_QUIT, SDL_KEYDOWN, SDL_MOUSEMOTION = pygame.QUIT, pygame.KEYDOWN, pygame.MOUSEMOTION
SDL_MOUSEBUTTONDOWN, SDL_MOUSEBUTTONUP = pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP
SDLK_ESCAPE, SDLK_F1, SDLK_F2, SDLK_F12, SDLK_m = pygame.K_ESCAPE, pygame.K_F1, pygame.K_F2, pygame.K_F12, pygame.K_m
SDLK_F3 = pygame.K_F3
SDL_BUTTON_LEFT, SDL_BUTTON_RIGHT = 1, 3
SDL_FINGERDOWN, SDL_FINGERUP, SDL_FINGERMOTION = pygame.FINGERDOWN, pygame.FINGERUP, pygame.FINGERMOTION


class Event:
    def __init__(self, type, key=None, x=0, y=0, button=0, touch=False, finger=None):
        self.type, self.key, self.x, self.y, self.button, self.touch, self.finger = type, key, x, y, button, touch, finger


def get_events():
    out = []
    for e in pygame.event.get():
        if e.type in (pygame.FINGERDOWN, pygame.FINGERUP, pygame.FINGERMOTION):
            out.append(Event(e.type, x=e.x * SW, y=e.y * SH, finger=e.finger_id, touch=True))   # 0~1 → 1280×720 (위가 0)
        elif e.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            if getattr(e, 'touch', False):
                continue                                         # 손가락이 흉내 낸 마우스는 버림 (손가락 이벤트로 따로 받음)
            x, y = e.pos[0] / S, e.pos[1] / S                     # 줄인 화면 → 1280×720 (위가 0, pico2d 이벤트와 같음)
            out.append(Event(e.type, x=x, y=y, button=getattr(e, 'button', 0), touch=getattr(e, 'touch', False)))
        elif e.type == pygame.KEYDOWN:
            out.append(Event(e.type, key=e.key))
        elif e.type == pygame.QUIT:
            out.append(Event(e.type))
    return out


# ── 좌표: 화면 좌표(y 위로) → surface 픽셀(y 아래로, 배율 S) ──
def px(x, y):
    return x * S, (SH - y) * S


def rect_of(x, y, w, h):
    # 왼쪽 아래 (x, y), 폭 w, 높이 h → pygame.Rect
    left, top = x * S, (SH - y - h) * S
    return pygame.Rect(int(left), int(top), max(1, int(left + w * S) - int(left)), max(1, int(top + h * S) - int(top)))


def rgba(color, alpha):
    return (color[0], color[1], color[2], max(0, min(255, int(255 * alpha))))


tmp_cache = {}           # (폭, 높이) → 투명 surface (반투명 도형을 그려 얹는 곳, 다시 씀)


def alpha_shape(left, top, w, h, draw_fn):
    # 반투명 도형: (left, top) 자리에 w×h 투명 surface를 깔고 draw_fn(surface, 원점 x, 원점 y)로 그린 뒤 화면에 섞어 얹음.
    # 화면 밖으로 뻗은 부분은 잘라 냄(멀리 날아간 탄·긴 경고선이 화면보다 큰 임시 그림을 만들던 것),
    # 임시 그림 크기는 32px 단계로 올려 다시 씀
    box = pygame.Rect(int(left) - 1, int(top) - 1, int(w) + 3, int(h) + 3).clip(cur.get_rect())
    if box.w <= 0 or box.h <= 0:
        return
    key = ((box.w + 31) // 32 * 32, (box.h + 31) // 32 * 32)
    tmp = tmp_cache.get(key)
    if tmp is None:
        if len(tmp_cache) > 120:
            tmp_cache.clear()
        tmp = tmp_cache[key] = pygame.Surface(key, pygame.SRCALPHA)
    area = pygame.Rect(0, 0, box.w, box.h)
    tmp.fill((0, 0, 0, 0), area)
    tmp.set_clip(area)
    draw_fn(tmp, box.x, box.y)
    tmp.set_clip(None)
    cur.blit(tmp, box.topleft, area)


def alpha_rect(r, c):
    alpha_shape(r.x, r.y, r.w, r.h, lambda s, ox, oy: s.fill(c, r.move(-ox, -oy)))


def alpha_poly(pts, c, width=0):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    left, top = min(xs), min(ys)

    def draw(s, ox, oy):
        pygame.draw.polygon(s, c, [(x - ox, y - oy) for x, y in pts], width)
    alpha_shape(left, top, max(xs) - left, max(ys) - top, draw)


def alpha_circle(cx, cy, r, c, width=0):
    alpha_shape(cx - r, cy - r, r * 2, r * 2, lambda s, ox, oy: pygame.draw.circle(s, c, (cx - ox, cy - oy), r, width))


def alpha_line(p1, p2, c):
    left, top = min(p1[0], p2[0]), min(p1[1], p2[1])
    alpha_shape(left, top, abs(p2[0] - p1[0]), abs(p2[1] - p1[1]),
                lambda s, ox, oy: pygame.draw.line(s, c, (p1[0] - ox, p1[1] - oy), (p2[0] - ox, p2[1] - oy), 1))


# ── 기본 도형 ──
def fill_rect(x, y, w, h, color=config.COLOR_WHITE, alpha=1.0):
    if w <= 0 or h <= 0 or alpha <= 0.004:
        return
    r = rect_of(x, y, w, h)
    if add_mode[0]:
        cur.fill((int(color[0] * alpha), int(color[1] * alpha), int(color[2] * alpha)), r, special_flags=pygame.BLEND_ADD)
    elif alpha >= 0.95:                                           # 거의 불투명(암흑 모드 등): 섞지 않고 채움 — 훨씬 빠름
        cur.fill(color, r)
    else:
        # 반투명 = 바탕 × (1 − a) + 색 × a → '곱하기 채우기' 한 번 + '더하기 채우기' 한 번 (C로 빠름, 화면 전체도 가벼움)
        k = int(255 * (1 - alpha))
        cur.fill((k, k, k), r, special_flags=pygame.BLEND_MULT)
        cur.fill((int(color[0] * alpha), int(color[1] * alpha), int(color[2] * alpha)), r, special_flags=pygame.BLEND_ADD)


def fill_round_rect(x, y, w, h, r, color, alpha=1.0):
    # 모서리가 둥근 꽉 찬 사각형 (S20 — 유튜브처럼 둥근 단추·칩) — pygame 사각형의 border_radius
    if w <= 0 or h <= 0 or alpha <= 0.004:
        return
    rr = rect_of(x, y, w, h)
    rad = int(max(0, min(r, w / 2, h / 2)) * S)
    if alpha >= 0.95:
        pygame.draw.rect(cur, color, rr, border_radius=rad)
    else:
        c = rgba(color, alpha)
        alpha_shape(rr.x, rr.y, rr.w, rr.h, lambda s, ox, oy: pygame.draw.rect(s, c, rr.move(-ox, -oy), border_radius=rad))


corner_cache = {}        # (반지름 px, 색) → 모서리 덮개 4장


def corner_pieces(rad, color):
    # 원 '바깥'만 색칠한 덮개 (4배로 그려 부드럽게 줄임) → 왼위·오위·왼아·오아 네 조각
    key = (rad, color)
    if key not in corner_cache:
        if len(corner_cache) > 200:
            corner_cache.clear()
        n = rad * 2 * 4
        big = pygame.Surface((n, n), pygame.SRCALPHA)
        big.fill((color[0], color[1], color[2], 255))
        pygame.draw.circle(big, (color[0], color[1], color[2], 0), (n / 2, n / 2), n / 2)
        small = pygame.transform.smoothscale(big, (rad * 2, rad * 2))
        corner_cache[key] = [small.subsurface((sx, sy, rad, rad)).copy() for sx, sy in ((0, 0), (rad, 0), (0, rad), (rad, rad))]
    return corner_cache[key]


def round_corners(x, y, w, h, r, color):
    # 이미 그린 사각형(사진 등)의 네 모서리를 바탕색 color로 덮어 둥글게 보이게 (바탕이 한 가지 색일 때)
    rr = rect_of(x, y, w, h)
    rad = int(max(0, min(r, w / 2, h / 2)) * S)
    if rad < 2:
        return
    tl, tr, bl, br = corner_pieces(rad, tuple(color))
    cur.blit(tl, (rr.left, rr.top))
    cur.blit(tr, (rr.right - rad, rr.top))
    cur.blit(bl, (rr.left, rr.bottom - rad))
    cur.blit(br, (rr.right - rad, rr.bottom - rad))


def corners(cx, cy, w, h, angle):
    c, s = math.cos(angle), math.sin(angle)
    return [px(cx + lx * c - ly * s, cy + lx * s + ly * c) for lx, ly in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]


add_layer = {'surf': None, 'box': None, 'target': None}   # 빛 도형을 모으는 검은 판 · 그린 범위 · 더할 곳


def add_color(color, alpha):
    a = min(1.0, alpha)
    return (int(color[0] * a), int(color[1] * a), int(color[2] * a))


def add_draw(fn, box):
    # 빛(더하기) 도형: 화면 크기 검은 판에 불투명으로 그리고 범위만 기억 → blend_add(False)에서 그 범위만 한 번에 더함.
    # (예전엔 도형마다 반투명 임시 surface — 화면을 가로지르는 레이저는 거의 화면 전체를 여러 번 섞어 폰에서 한 자리 fps)
    lay = add_layer
    if lay['surf'] is None or lay['surf'].get_size() != cur.get_size():
        lay['surf'] = pygame.Surface(cur.get_size())
    lay['target'] = cur
    box = box.clip(lay['surf'].get_rect())
    if box.w <= 0 or box.h <= 0:
        return
    if lay['box'] is not None:
        u = lay['box'].union(box)
        if u.w * u.h > 2 * (lay['box'].w * lay['box'].h + box.w * box.h):
            flush_add()                                          # 멀리 떨어진 빛: 지금까지 모은 것을 먼저 더하고 새로 모음
            lay['target'] = cur
    fn(lay['surf'])
    lay['box'] = box if lay['box'] is None else lay['box'].union(box)


def flush_add():
    lay = add_layer
    if lay['box'] is not None:
        lay['target'].blit(lay['surf'], lay['box'].topleft, lay['box'], special_flags=pygame.BLEND_ADD)
        lay['surf'].fill((0, 0, 0), lay['box'])
        lay['box'] = None


def bbox(pts, pad=2):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return pygame.Rect(int(min(xs)) - pad, int(min(ys)) - pad, int(max(xs) - min(xs)) + pad * 2 + 1, int(max(ys) - min(ys)) + pad * 2 + 1)


def fill_poly(pts, color, alpha):
    if alpha <= 0.004:
        return
    if add_mode[0]:
        c = add_color(color, alpha)
        add_draw(lambda s: pygame.draw.polygon(s, c, pts), bbox(pts))
    elif alpha >= 0.995:
        pygame.draw.polygon(cur, color, pts)
    else:
        alpha_poly(pts, rgba(color, alpha))


def fill_rect_rotated(cx, cy, w, h, angle, color=config.COLOR_WHITE, alpha=1.0):
    fill_poly(corners(cx, cy, w, h, angle), color, alpha)


def draw_line(x1, y1, x2, y2, width=1, color=config.COLOR_WHITE, alpha=1.0):
    if alpha <= 0.004:
        return
    if width * S <= 1.6:                                          # 가는 선
        p1, p2 = px(x1, y1), px(x2, y2)
        if add_mode[0]:
            c = add_color(color, alpha)
            add_draw(lambda s: pygame.draw.line(s, c, p1, p2, 1), bbox([p1, p2]))
        elif alpha >= 0.995:
            pygame.draw.line(cur, color, p1, p2, 1)
        else:
            # 가는 반투명 선: 어두운 바탕색과 미리 섞은 불투명 선으로 (작은 투명 surface를 매번 만들지 않음 — 잘린 다리·그림자 등)
            bg = config.COLOR_BG
            pygame.draw.line(cur, tuple(int(bg[i] + (color[i] - bg[i]) * alpha) for i in range(3)), p1, p2, 1)
        return
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    if length == 0:
        return
    fill_rect_rotated((x1 + x2) / 2, (y1 + y2) / 2, length + 1, width, math.atan2(dy, dx), color, alpha)


def draw_circle(x, y, r, width=1, color=config.COLOR_WHITE, alpha=1.0):
    if r * S < 1 or alpha <= 0.004:
        return
    cx, cy = px(x, y)
    if add_mode[0]:
        c, rr, wd = add_color(color, alpha), r * S, max(1, int(width * S))
        add_draw(lambda s: pygame.draw.circle(s, c, (cx, cy), rr, wd), pygame.Rect(int(cx - rr) - 2, int(cy - rr) - 2, int(rr * 2) + 5, int(rr * 2) + 5))
    elif alpha >= 0.995:
        pygame.draw.circle(cur, color, (cx, cy), r * S, max(1, int(width * S)))
    else:
        alpha_circle(cx, cy, r * S, rgba(color, alpha), max(1, int(width * S)))


def fill_circle(x, y, r, color=config.COLOR_WHITE, alpha=1.0):
    if r * S < 0.5 or alpha <= 0.004:
        return
    cx, cy = px(x, y)
    if add_mode[0]:
        c, rr = add_color(color, alpha), max(1, r * S)
        add_draw(lambda s: pygame.draw.circle(s, c, (cx, cy), rr), pygame.Rect(int(cx - rr) - 2, int(cy - rr) - 2, int(rr * 2) + 5, int(rr * 2) + 5))
    elif alpha >= 0.995:
        pygame.draw.circle(cur, color, (cx, cy), r * S)
    else:
        alpha_circle(cx, cy, max(1, r * S), rgba(color, alpha))


def draw_rect(x, y, w, h, width=1, color=config.COLOR_WHITE, alpha=1.0):
    hw = width / 2
    draw_line(x - hw, y, x + w + hw, y, width, color, alpha)
    draw_line(x - hw, y + h, x + w + hw, y + h, width, color, alpha)
    draw_line(x, y, x, y + h, width, color, alpha)
    draw_line(x + w, y, x + w, y + h, width, color, alpha)


def draw_rect_rotated(cx, cy, w, h, angle, width=1, color=config.COLOR_WHITE, alpha=1.0):
    pts = corners(cx, cy, w, h, angle)
    if alpha >= 0.995 and not add_mode[0]:
        pygame.draw.polygon(cur, color, pts, max(1, int(width * S)))
    else:
        alpha_poly(pts, rgba(color, alpha), 1)


def fill_triangle(p1, p2, p3, color=config.COLOR_WHITE, alpha=1.0):
    fill_poly([px(*p1), px(*p2), px(*p3)], color, alpha)


def blend_add(on):
    if not on:
        flush_add()                                              # 모아 그린 빛 도형을 한 번에 더함
    add_mode[0] = on


# ── 둥근 텍스처 (빛·꽉 찬 원·납작한 원): 크기·색·투명도마다 한 번 만들어 캐시 ──
round_cache = {}


def size_step(v):
    # 크기를 약 12% 간격 단계로 (빛덩이 크기가 매 프레임 조금씩 바뀌어도 같은 그림을 다시 씀)
    if v < 8:
        return max(2, int(v))
    return int(round(1.12 ** round(math.log(v) / math.log(1.12))))


def round_surface(kind, w, h, color, alpha):
    a = max(1, round(alpha * 8)) / 8                             # 밝기·투명도는 8단계로
    key = (kind, size_step(w), size_step(h), color, a)
    surf = round_cache.get(key)
    if surf is None:
        if len(round_cache) > 600:
            round_cache.clear()
        base = BASES[kind]
        surf = pygame.transform.smoothscale(base, (key[1] or 2, key[2] or 2))
        if kind == 'glow':                                         # 빛: 검은 바탕에 밝기 → 더하기로 섞음
            surf.fill((int(color[0] * a), int(color[1] * a), int(color[2] * a)), special_flags=pygame.BLEND_MULT)
        else:                                                      # 원: 흰 원에 색·투명도를 곱함
            surf.fill((color[0], color[1], color[2], int(255 * a)), special_flags=pygame.BLEND_RGBA_MULT)
        round_cache[key] = surf
    return surf


BASES = {}


def make_bases():
    n = 96
    glow = pygame.Surface((n, n))
    disc = pygame.Surface((n, n), pygame.SRCALPHA)
    c = (n - 1) / 2
    for y in range(n):
        for x in range(n):
            d = math.hypot(x - c, y - c) / c
            v = int(255 * max(0.0, 1 - d) ** 2)
            glow.set_at((x, y), (v, v, v))
            a = 255 if d < 0.94 else int(255 * max(0.0, (1 - d) / 0.06))
            disc.set_at((x, y), (255, 255, 255, a))
    BASES['glow'], BASES['disc'] = glow, disc


def draw_glow(x, y, r, color, alpha=1.0):
    if r * S < 1 or alpha <= 0.02:
        return
    surf = round_surface('glow', r * 2 * S, r * 2 * S, color, min(1.0, alpha))
    cx, cy = px(x, y)
    cur.blit(surf, (cx - surf.get_width() / 2, cy - surf.get_height() / 2), special_flags=pygame.BLEND_ADD)


def fill_ellipse(x, y, rx, ry, color, alpha=1.0):
    if rx * S < 1 or ry * S < 1 or alpha <= 0.02:
        return
    surf = round_surface('disc', rx * 2 * S, ry * 2 * S, color, min(1.0, alpha))
    cx, cy = px(x, y)
    cur.blit(surf, (cx - surf.get_width() / 2, cy - surf.get_height() / 2))


def fill_disc(x, y, r, color, alpha=1.0):
    fill_ellipse(x, y, r, r, color, alpha)


# ── 글자 ──
fonts = {}               # (종류, 크기, 그릴 때인지) → Font
text_cache = {}          # (글, 크기, 종류, 색) → Surface
width_cache = {}


def get_font(size, kind='ui', scaled=False):
    # 글꼴은 '실제 픽셀 크기'마다 하나 — 0.75배로 줄여 같은 크기가 되는 글은 같은 글꼴을 씀 (글꼴 읽기가 무거움)
    px_size = max(6, int(round(size * S))) if scaled else size
    name = FONT_FILES.get(kind, FONT_FILES['ui'])
    key = (name, px_size)
    if key not in fonts:
        # (메모리에서 여는 Font(BytesIO)는 브라우저 pygame에서 'can't access resource on platform' → 파일 경로로.
        #  웹 빌드 글꼴은 쓰는 글자만 남겨 0.13MB라 크기마다 읽어도 가벼움)
        fonts[key] = pygame.font.Font(os.path.join(FONT_DIR, name), px_size)
    return fonts[key]


def text_width(text, size, kind='ui'):
    key = (text, size, kind)
    w = width_cache.get(key)
    if w is None:
        if len(width_cache) > 20000:
            width_cache.clear()
        w = width_cache[key] = get_font(size, kind).size(text)[0]
    return w


height_cache = {}


def text_height(size, kind='ui'):
    h = height_cache.get((size, kind))
    if h is None:
        h = height_cache[(size, kind)] = get_font(size, kind).get_height()
    return h


def draw_static_text(x, y, text, size, color=config.COLOR_WHITE, alpha=1.0, kind='ui'):
    # (x, y)는 글의 왼쪽 아래
    if alpha <= 0.02 or not text:
        return
    key = (text, size, kind, color)
    surf = text_cache.get(key)
    if surf is None:
        if len(text_cache) > 4000:
            text_cache.clear()
        surf = text_cache[key] = get_font(size, kind, True).render(text, True, color)
    left, top = x * S, (SH - y - text_height(size, kind)) * S
    if alpha < 0.995:
        surf.set_alpha(int(255 * alpha))
        cur.blit(surf, (left, top))
        surf.set_alpha(255)
    else:
        cur.blit(surf, (left, top))


def draw_text(x, y, text, color=config.COLOR_WHITE):
    # 매 프레임 바뀌는 글 (디버그). (x, y)는 글줄의 왼쪽, 세로 가운데
    draw_static_text(x, y - text_height(config.FONT_SIZE) / 2, str(text), config.FONT_SIZE, color)


# ── 그림 ──
class WebImage:
    # pico2d Image처럼 opacify · draw_to_origin만 (페이지 그림에 쓰임). 크기마다 한 번 줄여 캐시
    def __init__(self, surf):
        self.surf, self.alpha, self.scaled = surf, 1.0, {}
        self.w, self.h = surf.get_width(), surf.get_height()

    def opacify(self, a):
        self.alpha = a

    def draw_to_origin(self, x, y, w, h):
        r = rect_of(x, y, w, h)
        surf = self.scaled.get(r.size)
        if surf is None:
            if len(self.scaled) > 6:
                self.scaled.clear()
            surf = self.scaled[r.size] = pygame.transform.smoothscale(self.surf, r.size)
        if self.alpha < 0.995:
            surf.set_alpha(int(255 * self.alpha))
            cur.blit(surf, r)
            surf.set_alpha(255)
        else:
            cur.blit(surf, r)


images = {}


part_cache = {}          # (이름, 자른 곳, 크기) → 잘라 늘린 그림 (확대 창은 매 프레임 바뀌어 몇 장만)


def draw_image_part(name, u, v, us, vs, x, y, w, h, alpha=1.0):
    # 그림의 일부(왼쪽 위에서 비율 u, v부터 폭 us, 높이 vs — 0~1)를 화면 (x, y, w, h)에 늘려 그림 (S20 상품 사진 확대).
    # 그림이 없으면 False
    image = get_image(name)
    if image is None:
        return False
    r = rect_of(x, y, w, h)
    src = pygame.Rect(int(image.w * u), int(image.h * v), max(1, int(image.w * us)), max(1, int(image.h * vs)))
    src = src.clip(image.surf.get_rect())
    key = (name, src.x, src.y, src.w, src.h, r.size)
    surf = part_cache.get(key)
    if surf is None:
        if len(part_cache) > 24:
            part_cache.clear()
        surf = part_cache[key] = pygame.transform.scale(image.surf.subsurface(src), r.size)
    if alpha < 0.995:
        surf.set_alpha(int(255 * max(0.0, alpha)))
        cur.blit(surf, r)
        surf.set_alpha(255)
    else:
        cur.blit(surf, r)
    return True


icon_cache = {}          # (이름, 크기, 색) → 색을 입힌 아이콘


def draw_icon(name, x, y, w, h, color, alpha=1.0):
    # 아이콘 (S20): 흰 그림에 색을 입혀 그림 (모드마다 글색으로). 그림이 없으면 False — 그린 쪽이 대신 도형으로
    image = get_image(name)
    if image is None:
        return False
    r = rect_of(x, y, w, h)
    key = (name, r.size, tuple(color))
    surf = icon_cache.get(key)
    if surf is None:
        if len(icon_cache) > 300:
            icon_cache.clear()
        surf = pygame.transform.smoothscale(image.surf, r.size)
        surf.fill((color[0], color[1], color[2], 255), special_flags=pygame.BLEND_RGBA_MULT)
        icon_cache[key] = surf
    if alpha < 0.995:
        surf.set_alpha(int(255 * max(0.0, alpha)))
        cur.blit(surf, r)
        surf.set_alpha(255)
    else:
        cur.blit(surf, r)
    return True


def get_image(name):
    if name not in images:
        path = os.path.join(config.IMAGE_DIR, name)
        jpg = os.path.splitext(path)[0] + '.jpg'                  # 웹 빌드는 사진을 JPEG로 바꿔 넣음 (build_web.py)
        if not os.path.exists(path) and os.path.exists(jpg):
            path = jpg
        try:
            surf = pygame.image.load(path)
            surf = surf.convert_alpha() if surf.get_alpha() is not None or surf.get_bitsize() == 32 else surf.convert()
            images[name] = WebImage(surf)
        except Exception:
            images[name] = None
    return images[name]


def load():
    make_bases()


# ── 그려 둘 곳 (텍스처) ──
versions = {}            # 텍스처 id → 다시 그린 횟수 (copy_texture 캐시를 버릴 때)


def new_canvas():
    return pygame.Surface((int(SW * S), int(SH * S))).convert()


def render_into(tex, fn):
    global cur
    prev = cur
    cur = tex
    try:
        fn()
    finally:
        flush_add()
        cur = prev
    versions[id(tex)] = versions.get(id(tex), 0) + 1


def src_rect(sx, sy, sw, sh, tex):
    # SDL 좌표(왼쪽 위 원점, 1280 기준) → 텍스처 픽셀 (텍스처 안으로 자름)
    r = pygame.Rect(int(sx * S), int(sy * S), max(1, int(sw * S)), max(1, int(sh * S)))
    return r.clip(tex.get_rect())


masks = {}
disc_cache = {}          # 텍스처 id → (열쇠, 원으로 잘라 둔 그림) — 보스 구멍


def draw_disc(tex, sx, sy, dx, dy, r, strip=3):
    # 원 모양 창: 텍스처의 (sx, sy) 둘레를 반지름 r 원으로 잘라 화면 (dx, dy)에 (좌표는 화면 좌표, y 위로)
    d = max(4, int(r * 2 * S) // 4 * 4)                            # 크기는 4px 단계 (조금씩 커지는 구멍도 같은 그림을 다시 씀)
    key = (id(tex), versions.get(id(tex), 0), d, int(sx), int(sy))
    hit = disc_cache.get(id(tex))
    cx, cy = px(dx, dy)
    if hit is not None and hit[0] == key:
        cur.blit(hit[1], (cx - d / 2, cy - d / 2))
        return
    mask = masks.get(d)
    if mask is None:
        if len(masks) > 40:
            masks.clear()
        mask = pygame.Surface((d, d), pygame.SRCALPHA)
        pygame.draw.circle(mask, (255, 255, 255, 255), (d / 2, d / 2), d / 2)
        masks[d] = mask
    tmp = pygame.Surface((d, d), pygame.SRCALPHA)
    tx, ty = sx * S - d / 2, (SH - sy) * S - d / 2
    tmp.blit(tex, (0, 0), pygame.Rect(int(tx), int(ty), d, d))
    tmp.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    disc_cache[id(tex)] = (key, tmp)
    cur.blit(tmp, (cx - d / 2, cy - d / 2))


copy_cache = {}


def copy_texture(tex, sx, sy, sw, sh, x, y, w, h, alpha=1.0, dim=0.0):
    # 텍스처의 일부(SDL 좌표)를 화면 (x, y, w, h — 왼쪽 아래)에 늘려 그림. 텍스처가 그대로면 줄인 그림을 다시 씀.
    # dim(0~1): 그만큼 어둡게 — 줄인 그림을 만들 때 한 번 곱해 캐시 (매 프레임 반투명 막을 덮는 것보다 훨씬 쌈)
    dst = rect_of(x, y, w, h)
    key = (id(tex), sx, sy, sw, sh, dst.size, dim)
    hit = copy_cache.get(key)
    ver = versions.get(id(tex), 0)
    if hit is None or hit[0] != ver:
        if len(copy_cache) > 40:
            copy_cache.clear()
        surf = pygame.transform.scale(tex.subsurface(src_rect(sx, sy, sw, sh, tex)), dst.size)
        if dim > 0:
            k = int(255 * (1 - dim))
            surf.fill((k, k, k), special_flags=pygame.BLEND_MULT)
        hit = copy_cache[key] = (ver, surf)
    surf = hit[1]
    if alpha < 0.995:
        surf.set_alpha(int(255 * max(0.0, alpha)))
        cur.blit(surf, dst)
        surf.set_alpha(255)
    else:
        cur.blit(surf, dst)


# ── 화면 확대 (죽는 순간 · 보스 카메라) ──
zoom_target = None


def begin_zoom():
    global zoom_target, cur
    if zoom_target is None:
        zoom_target = pygame.Surface(screen.get_size()).convert()
    cur = zoom_target


def view_rects(cx, cy, scale, ox=0.0, oy=0.0):
    # draw_pico.view_rects와 같음 (1280×720, SDL 기준 y 아래로)
    W, H = SW, SH
    if scale >= 1:
        w, h = W / scale, H / scale
        left = max(0.0, min(W - w, cx - w / 2 - ox / scale))
        top = max(0.0, min(H - h, (H - 1 - cy) - h / 2 + oy / scale))
        return (left, top, w, h), (0, 0, W, H)
    w, h = W * scale, H * scale
    return (0, 0, W, H), ((W - w) / 2 + ox, (H - h) / 2 - oy, w, h)


def view_to_texture(mx, my, cx, cy, scale, ox=0.0, oy=0.0):
    (sl, st, sw, sh), (dl, dt, dw, dh) = view_rects(cx, cy, scale, ox, oy)
    sy = SH - 1 - my
    return sl + (mx - dl) * sw / dw, SH - 1 - (st + (sy - dt) * sh / dh)


def blit_scaled(src, dst):
    # zoom_target의 src(1280 기준 SDL 사각형)를 화면 dst(1280 기준)로 늘려 그림
    s = src_rect(*src, zoom_target)
    d = pygame.Rect(int(dst[0] * S), int(dst[1] * S), max(1, int(dst[2] * S)), max(1, int(dst[3] * S)))
    screen.blit(pygame.transform.scale(zoom_target.subsurface(s), d.size), d)


def end_view(cx, cy, scale, ox=0.0, oy=0.0, backdrop=None):
    global cur
    flush_add()
    cur = screen
    src, dst = view_rects(cx, cy, scale, ox, oy)
    if abs(scale - 1) < 0.002:                                  # 배율 1: 늘리지 않고 그대로 옮겨 붙임 (흔들림만)
        screen.blit(zoom_target, (0, 0), src_rect(*src, zoom_target))
        return
    if scale < 1 and backdrop is not None:
        backdrop(dst, scale)
    blit_scaled(src, dst)


zoom_keep = {'key': None, 'full': None}   # 죽어서 멈춘 동안 늘려 둔 화면 (keep)


def end_zoom(cx, cy, scale, tear=0.0, keep=False):
    # keep: 화면이 멈춘 동안 — 늘린 화면을 한 번만 만들어 두고 다시 씀 (play_mode가 그동안 세상을 다시 그리지 않음)
    global cur
    flush_add()
    cur = screen
    w, h = SW / scale, SH / scale
    left = max(0.0, min(SW - w, cx - w / 2))
    top = max(0.0, min(SH - h, (SH - 1 - cy) - h / 2))
    key = (int(left), int(top), int(w), int(h))
    if keep and zoom_keep['key'] == key:
        full = zoom_keep['full']
    else:
        s = src_rect(left, top, w, h, zoom_target)
        full = pygame.transform.scale(zoom_target.subsurface(s), screen.get_size())
        zoom_keep['key'], zoom_keep['full'] = (key, full) if keep else (None, None)
    if tear <= 0:
        screen.blit(full, (0, 0))
    else:
        # 티어링: 늘린 화면을 가로 띠마다 좌우로 어긋나게 옮겨 붙임 (색 물듦은 생략)
        screen.fill((0, 0, 0))
        n = config.TEAR_STRIPS
        sh = screen.get_height()
        for i in range(n):
            dx = random.uniform(-1, 1) * tear * config.TEAR_PX * S
            y0, y1 = int(sh * i / n), int(sh * (i + 1) / n)
            screen.blit(full, (dx, y0), pygame.Rect(0, y0, full.get_width(), max(1, y1 - y0)))
    return (cx - left) * scale, SH - 1 - ((SH - 1 - cy) - top) * scale
