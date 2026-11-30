# 선·도형 그리기 — pico2d에는 선 함수가 없어서 1×1 흰 픽셀 이미지를 늘리고 회전해 그린다.
# 색은 흰 픽셀에 그릴 때마다 곱해서 입힌다(ColorMod). 투명도는 opacify(0~1).
# 좌표는 화면 좌표(원점 왼쪽 아래, y 위로 증가).
import ctypes
import math
import os
import pico2d
import pico2d.pico2d as p2d          # renderer(open_canvas 뒤에 생김)를 꺼내 쓰기 위해
from pico2d import load_image, load_font, Image, SDL_SetTextureColorMod
import random
from sdl2 import (SDL_Color, SDL_CreateTextureFromSurface, SDL_FreeSurface, SDL_CreateTexture, SDL_SetRenderTarget,
                  SDL_RenderCopy, SDL_Rect, SDL_PIXELFORMAT_RGBA8888, SDL_TEXTUREACCESS_TARGET,
                  SDL_SetTextureBlendMode, SDL_BLENDMODE_ADD, SDL_BLENDMODE_BLEND, SDL_GetRenderTarget,
                  SDL_CreateRGBSurfaceWithFormatFrom, SDL_PIXELFORMAT_RGBA32, SDL_SetTextureAlphaMod)
from sdl2.sdlttf import TTF_SizeUTF8, TTF_RenderUTF8_Blended, TTF_FontHeight

import config

pixel = None   # 1×1 흰 픽셀 이미지. open_canvas() 뒤 load()에서 읽는다.
font = None    # 디버그 글꼴 — pico2d에 함께 설치되는 ConsolaMalgun(영문 고정폭 + 한글)
MONO_PATH = os.path.join(os.path.dirname(pico2d.__file__), 'data', 'ConsolaMalgun.ttf')
# 글꼴 종류 → 파일. 'ui'·'bold'는 맑은 고딕(위키백과 Windows 화면과 같은 한글), 없으면 ConsolaMalgun으로 대체
FONT_PATHS = {
    'mono': MONO_PATH,
    'ui': config.FONT_UI_PATH if os.path.exists(config.FONT_UI_PATH) else MONO_PATH,
    'bold': config.FONT_BOLD_PATH if os.path.exists(config.FONT_BOLD_PATH) else MONO_PATH,
}
fonts = {}         # 글꼴 캐시 {(종류, 크기): Font}
text_images = {}   # 글자 이미지 캐시 {(글, 크기, 종류): Image} — 같은 글은 한 번만 만든다
images = {}        # 그림 캐시 {파일 이름: Image 또는 None(파일 없음)}
zoom_target = None # 화면 확대용 텍스처 (처음 쓸 때 만든다)


def load():
    global pixel, font, glow_tex, disc_tex, corner_tex
    pixel = load_image(os.path.join(config.IMAGE_DIR, 'pixel.png'))
    font = get_font(config.FONT_SIZE, 'mono')
    glow_tex = make_round(lambda d: max(0.0, 1 - d) ** 2, SDL_BLENDMODE_ADD)            # 빛: 가운데 밝고 가장자리로 사라짐
    disc_tex = make_round(lambda d: 1.0 if d < 0.94 else max(0.0, (1 - d) / 0.06), SDL_BLENDMODE_BLEND)   # 꽉 찬 원 (가장자리만 부드럽게)
    corner_tex = make_round(lambda d: min(1.0, max(0.0, (d - 0.985) / 0.03)), SDL_BLENDMODE_BLEND)  # 원 '바깥'만 (둥근 모서리 덮개)


glow_tex = disc_tex = corner_tex = None
ROUND_SIZE = 128                     # 둥근 텍스처 한 변 (make_round)


def make_round(alpha_at, blend, size=ROUND_SIZE):
    # 흰 둥근 텍스처 하나: 가운데에서의 거리 d(0~1)마다 투명도 alpha_at(d). 그릴 때 색·투명도를 입혀 늘림
    buf = bytearray(size * size * 4)
    c = (size - 1) / 2
    for y in range(size):
        for x in range(size):
            d = math.hypot(x - c, y - c) / c
            i = (y * size + x) * 4
            buf[i:i + 4] = bytes((255, 255, 255, int(255 * max(0.0, min(1.0, alpha_at(d))))))
    raw = (ctypes.c_ubyte * len(buf)).from_buffer(buf)
    surf = SDL_CreateRGBSurfaceWithFormatFrom(raw, size, size, 32, size * 4, SDL_PIXELFORMAT_RGBA32)
    tex = SDL_CreateTextureFromSurface(p2d.renderer, surf)
    SDL_FreeSurface(surf)
    SDL_SetTextureBlendMode(tex, blend)
    return tex


def draw_round(tex, x, y, r, color, alpha):
    # 둥근 텍스처를 (x, y) 가운데 반지름 r로 한 번에 그림 (화면 좌표, y 위로)
    if r < 1 or alpha <= 0:
        return
    SDL_SetTextureColorMod(tex, *color)
    SDL_SetTextureAlphaMod(tex, int(255 * min(1.0, alpha)))
    SDL_RenderCopy(p2d.renderer, tex, None, SDL_Rect(int(x - r), int(config.SCREEN_H - 1 - (y + r)), int(r * 2), int(r * 2)))


def draw_glow(x, y, r, color, alpha=1.0):
    # 빛덩이 (더하기로 섞임 — 겹칠수록 밝아짐). 예전엔 원을 여러 겹 가로줄로 그렸지만 텍스처 한 장이 훨씬 빠름
    draw_round(glow_tex, x, y, r, color, alpha)


def fill_ellipse(x, y, rx, ry, color, alpha=1.0):
    # 납작한 원 (바닥 그림자 등) — 둥근 텍스처를 가로 rx·세로 ry로 늘려 한 번에
    if rx < 1 or ry < 1 or alpha <= 0:
        return
    SDL_SetTextureColorMod(disc_tex, *color)
    SDL_SetTextureAlphaMod(disc_tex, int(255 * min(1.0, alpha)))
    SDL_RenderCopy(p2d.renderer, disc_tex, None, SDL_Rect(int(x - rx), int(config.SCREEN_H - 1 - (y + ry)), int(rx * 2), int(ry * 2)))


def fill_disc(x, y, r, color, alpha=1.0):
    # 꽉 찬 원 (그림자 등 큰 원) — fill_circle과 같은 모양을 텍스처 한 장으로
    draw_round(disc_tex, x, y, r, color, alpha)


def draw_image_part(name, u, v, us, vs, x, y, w, h, alpha=1.0):
    # 그림의 일부(왼쪽 위에서 비율 u, v부터 폭 us, 높이 vs — 0~1)를 화면 (x, y, w, h)에 늘려 그림 (S20 상품 사진 확대).
    # 그림이 없으면 False
    image = get_image(name)
    if image is None:
        return False
    sw, sh = max(1, int(image.w * us)), max(1, int(image.h * vs))
    left, top = int(image.w * u), int(image.h * v)
    image.opacify(alpha)
    image.clip_draw_to_origin(left, image.h - top - sh, sw, sh, x, y, w, h)
    return True


def draw_icon(name, x, y, w, h, color, alpha=1.0):
    # 아이콘 (S20): 흰 그림에 색을 입혀 그림 (모드마다 글색으로). 그림이 없으면 False — 그린 쪽이 대신 도형으로
    image = get_image(name)
    if image is None:
        return False
    SDL_SetTextureColorMod(image.texture, *color)
    image.opacify(alpha)
    image.draw_to_origin(x, y, w, h)
    SDL_SetTextureColorMod(image.texture, 255, 255, 255)
    return True


def quarters(tex, x, y, w, h, r, color, alpha):
    # 둥근 텍스처를 4분의 1씩 잘라 사각형(x, y 왼쪽 아래, w×h)의 네 모서리에 r×r로 붙임
    SDL_SetTextureColorMod(tex, *color)
    SDL_SetTextureAlphaMod(tex, int(255 * max(0.0, min(1.0, alpha))))
    half = ROUND_SIZE // 2
    top = config.SCREEN_H - (y + h)                       # SDL 좌표(y 아래로)의 위쪽 모서리
    ri = int(r)
    for sx, sy, dx, dy in ((0, 0, x, top), (half, 0, x + w - r, top), (0, half, x, top + h - r), (half, half, x + w - r, top + h - r)):
        SDL_RenderCopy(p2d.renderer, tex, SDL_Rect(sx, sy, half, half), SDL_Rect(int(dx), int(dy), ri, ri))


def fill_round_rect(x, y, w, h, r, color, alpha=1.0):
    # 모서리가 둥근 꽉 찬 사각형 (S20 — 유튜브처럼 둥근 단추·칩). 겹치지 않게: 가운데 세로 띠 + 양옆 띠 + 모서리 4분의 1 원
    r = int(max(0, min(r, w / 2, h / 2)))
    if r < 2:
        fill_rect(x, y, w, h, color, alpha)
        return
    fill_rect(x + r, y, w - 2 * r, h, color, alpha)
    fill_rect(x, y + r, r, h - 2 * r, color, alpha)
    fill_rect(x + w - r, y + r, r, h - 2 * r, color, alpha)
    quarters(disc_tex, x, y, w, h, r, color, alpha)


def round_corners(x, y, w, h, r, color):
    # 이미 그린 사각형(사진 등)의 네 모서리를 바탕색 color로 덮어 둥글게 보이게 (바탕이 한 가지 색일 때)
    r = int(max(0, min(r, w / 2, h / 2)))
    if r >= 2:
        quarters(corner_tex, x, y, w, h, r, color, 1.0)


def get_font(size, kind='ui'):
    # 종류·크기별 글꼴을 처음 쓸 때 한 번만 읽는다
    key = (kind, size)
    if key not in fonts:
        fonts[key] = load_font(FONT_PATHS[kind], size)
    return fonts[key]


def get_image(name):
    # assets/images/의 그림을 한 번만 읽는다. 파일이 없으면 None (직접 만든 그림을 넣기 전까지 자리만 표시)
    if name not in images:
        path = os.path.join(config.IMAGE_DIR, name)
        images[name] = load_image(path) if os.path.exists(path) else None
    return images[name]


def set_color(color, alpha):
    # 흰색(255)에 color를 곱함 → 결과가 color. alpha는 0(투명)~1(불투명)
    r, g, b = color
    SDL_SetTextureColorMod(pixel.texture, r, g, b)
    pixel.opacify(alpha)


def draw_line(x1, y1, x2, y2, width=1, color=config.COLOR_WHITE, alpha=1.0):
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)          # 선 길이
    if length == 0:
        return
    angle = math.atan2(dy, dx)           # 선 방향(라디안)
    set_color(color, alpha)
    # 중점에 놓고, 가로=길이·세로=두께로 늘린 뒤 angle만큼 회전.
    # pico2d가 크기를 정수로 버림하므로 +1 해서 이어지는 선 사이 틈을 막는다.
    pixel.composite_draw(angle, '', (x1 + x2) / 2, (y1 + y2) / 2, length + 1, width)


def draw_circle(x, y, r, width=1, color=config.COLOR_WHITE, alpha=1.0):
    # 원 윤곽 = 둘레 위 CIRCLE_SIDES개의 점을 차례로 잇는 선
    n = config.CIRCLE_SIDES
    for i in range(n):
        a1 = 2 * math.pi * i / n
        a2 = 2 * math.pi * (i + 1) / n
        draw_line(x + r * math.cos(a1), y + r * math.sin(a1),
                  x + r * math.cos(a2), y + r * math.sin(a2), width, color, alpha)


def fill_circle(x, y, r, color=config.COLOR_WHITE, alpha=1.0):
    # 꽉 찬 원 = 가로 한 줄씩 원 폭만큼 채운 띠를 쌓는다 (r × 2줄)
    set_color(color, alpha)
    lo, hi = max(-int(r), int(-y) - 1), min(int(r), int(config.SCREEN_H - y) + 1)   # 화면 밖 줄은 건너뜀 (큰 원)
    for i in range(lo, hi + 1):
        half = math.sqrt(max(0.0, r * r - i * i))          # 그 높이에서 원의 반폭
        pixel.draw_to_origin(x - half, y + i, half * 2, 1)


def draw_rect(x, y, w, h, width=1, color=config.COLOR_WHITE, alpha=1.0):
    # 사각 윤곽. (x, y)는 왼쪽 아래 모서리 — 스테이지 JSON의 walls [x, y, w, h]와 같은 기준.
    # 가로 변을 두께의 절반만큼 양옆으로 늘려 모서리가 비지 않게 한다.
    hw = width / 2
    draw_line(x - hw, y, x + w + hw, y, width, color, alpha)            # 아래
    draw_line(x - hw, y + h, x + w + hw, y + h, width, color, alpha)    # 위
    draw_line(x, y, x, y + h, width, color, alpha)                      # 왼쪽
    draw_line(x + w, y, x + w, y + h, width, color, alpha)              # 오른쪽


def fill_rect_rotated(cx, cy, w, h, angle, color=config.COLOR_WHITE, alpha=1.0):
    # 회전한 꽉 찬 사각형. (cx, cy)는 중심, angle은 라디안 — 픽셀을 w×h로 늘려 돌린다
    set_color(color, alpha)
    pixel.composite_draw(angle, '', cx, cy, w, h)


def fill_triangle(p1, p2, p3, color=config.COLOR_WHITE, alpha=1.0):
    # 꽉 찬 삼각형 (화면 좌표): 가로줄(1px)로 채운다 — 위에서 아래로 한 줄씩, 그 줄이 세 변과 만나는 두 x 사이
    pts = [p1, p2, p3]
    ys = [p[1] for p in pts]
    y0, y1 = int(min(ys)), int(max(ys)) + 1
    for y in range(y0, y1):
        cy = y + 0.5
        xs = []
        for (ax, ay), (bx, by) in ((p1, p2), (p2, p3), (p3, p1)):
            if (ay <= cy < by) or (by <= cy < ay):                # 이 줄이 변 a-b를 지나면 만나는 x
                xs.append(ax + (cy - ay) * (bx - ax) / (by - ay))
        if len(xs) >= 2:
            fill_rect(min(xs), y, max(xs) - min(xs), 1, color, alpha)


def draw_rect_rotated(cx, cy, w, h, angle, width=1, color=config.COLOR_WHITE, alpha=1.0):
    # 회전한 사각 윤곽. 네 꼭짓점을 중심 기준으로 angle만큼 돌려 잇는다
    c, s = math.cos(angle), math.sin(angle)
    corners = []
    for lx, ly in [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]:
        corners.append((cx + lx * c - ly * s, cy + lx * s + ly * c))   # 회전 변환
    for i in range(4):
        x1, y1 = corners[i]
        x2, y2 = corners[(i + 1) % 4]
        draw_line(x1, y1, x2, y2, width, color, alpha)


def fill_rect(x, y, w, h, color=config.COLOR_WHITE, alpha=1.0):
    # 꽉 찬 사각형. (x, y)는 왼쪽 아래 모서리
    set_color(color, alpha)
    pixel.draw_to_origin(x, y, w, h)


def draw_text(x, y, text, color=config.COLOR_WHITE):
    # 매 프레임 바뀌는 글(디버그 숫자 등). (x, y)는 글줄의 왼쪽, 세로 가운데. 캐시하지 않음
    font.draw(x, y, text, color)


def text_width(text, size, kind='ui'):
    # 글을 그렸을 때의 가로 폭(px) — 줄바꿈 계산용. 이미지를 만들지 않고 잰다
    w, h = ctypes.c_int(), ctypes.c_int()
    TTF_SizeUTF8(get_font(size, kind).font, text.encode('utf-8'), ctypes.byref(w), ctypes.byref(h))
    return w.value


def text_height(size, kind='ui'):
    # 글 이미지의 높이(px) — 줄 안에서 세로 가운데 맞춤용
    return TTF_FontHeight(get_font(size, kind).font)


def get_text_image(text, size, kind='ui'):
    # 흰 글자 이미지를 한 번만 만들어 캐시. 색은 그릴 때 ColorMod로 입힌다
    key = (text, size, kind)
    if key not in text_images:
        surface = TTF_RenderUTF8_Blended(get_font(size, kind).font, text.encode('utf-8'), SDL_Color(255, 255, 255))
        texture = SDL_CreateTextureFromSurface(p2d.renderer, surface)
        SDL_FreeSurface(surface)
        text_images[key] = Image(texture)
    return text_images[key]


def draw_static_text(x, y, text, size, color=config.COLOR_WHITE, alpha=1.0, kind='ui'):
    # 바뀌지 않는 글(페이지 본문 등). (x, y)는 글의 왼쪽 아래. 캐시한 이미지에 색만 입혀 그린다
    image = get_text_image(text, size, kind)
    r, g, b = color
    SDL_SetTextureColorMod(image.texture, r, g, b)
    image.opacify(alpha)
    image.draw_to_origin(x, y, image.w, image.h)


# ── 화면 확대 (죽는 순간 줌인) ──
# 화면 전체를 먼저 텍스처에 그리고, 그 텍스처에서 (cx, cy) 주변 '화면 ÷ 배율' 크기만 잘라 화면 가득 늘려 그린다.
def begin_zoom():
    # 이제부터 그리는 것은 확대용 텍스처에 그려진다
    global zoom_target
    if zoom_target is None:
        zoom_target = SDL_CreateTexture(p2d.renderer, SDL_PIXELFORMAT_RGBA8888, SDL_TEXTUREACCESS_TARGET,
                                        config.SCREEN_W, config.SCREEN_H)
    SDL_SetRenderTarget(p2d.renderer, zoom_target)


def new_canvas():
    # 화면 크기 그리기용 텍스처 하나 (보스 아레나 구멍 속 페이지를 미리 그려 둠)
    tex = SDL_CreateTexture(p2d.renderer, SDL_PIXELFORMAT_RGBA8888, SDL_TEXTUREACCESS_TARGET, config.SCREEN_W, config.SCREEN_H)
    SDL_SetTextureBlendMode(tex, SDL_BLENDMODE_BLEND)
    return tex


def render_into(tex, fn):
    # 텍스처 tex에 fn()이 그리는 것을 그린다 (그리던 곳은 그대로 돌려놓음 — 확대 텍스처에 그리는 중이어도 됨)
    prev = SDL_GetRenderTarget(p2d.renderer)
    SDL_SetRenderTarget(p2d.renderer, tex)
    fn()
    SDL_SetRenderTarget(p2d.renderer, prev)


def draw_disc(tex, sx, sy, dx, dy, r, strip=3):
    # 원 모양 창: 텍스처의 (sx, sy) 둘레를 반지름 r 원으로 잘라 화면 (dx, dy)에 그린다 (좌표는 pico2d 기준, y 위로).
    # 원은 가로 띠(strip px)를 쌓아 만든다 — 띠마다 폭 = 2·√(r² − dy²)
    H = config.SCREEN_H
    y = -r
    while y < r:
        mid = y + strip / 2
        half = math.sqrt(max(0.0, r * r - mid * mid))
        if half >= 1:
            src = SDL_Rect(int(sx - half), int(H - 1 - (sy + y + strip)), int(half * 2), strip)
            dst = SDL_Rect(int(dx - half), int(H - 1 - (dy + y + strip)), int(half * 2), strip)
            SDL_RenderCopy(p2d.renderer, tex, src, dst)
        y += strip


def copy_texture(tex, sx, sy, sw, sh, x, y, w, h, alpha=1.0, dim=0.0):
    # 텍스처의 일부(sx, sy, sw, sh — SDL 좌표: 왼쪽 위가 원점)를 화면 (x, y, w, h — pico2d 좌표: 왼쪽 아래)에 늘려 그림.
    # dim(0~1): 그만큼 어둡게 (색을 곱함)
    k = int(255 * (1 - dim))
    SDL_SetTextureColorMod(tex, k, k, k)
    SDL_SetTextureAlphaMod(tex, int(255 * max(0.0, min(1.0, alpha))))
    SDL_RenderCopy(p2d.renderer, tex, SDL_Rect(int(sx), int(sy), int(sw), int(sh)),
                   SDL_Rect(int(x), int(config.SCREEN_H - (y + h)), int(w), int(h)))
    SDL_SetTextureAlphaMod(tex, 255)
    SDL_SetTextureColorMod(tex, 255, 255, 255)


def blend_add(on):
    # 빛 그리기: 켜면 이후 선·도형이 '더하기'로 섞인다 (겹칠수록 밝아짐 — 자연스러운 빛번짐). 다 그리면 꼭 끈다
    SDL_SetTextureBlendMode(pixel.texture, SDL_BLENDMODE_ADD if on else SDL_BLENDMODE_BLEND)


def view_rects(cx, cy, scale, ox=0.0, oy=0.0):
    # 보스 카메라: 텍스처에서 가져올 사각형(src)과 화면에 놓을 사각형(dst) — 둘 다 (왼쪽, 위, 폭, 높이), SDL 기준(y 아래로)
    #   scale ≥ 1 (당김): (cx, cy) 주변을 잘라 화면 가득. 흔들림은 잘라 올 자리를 옮김 (여백 안에서만)
    #   scale < 1 (뒤로 빠짐): 텍스처 전체를 화면 가운데에 작게. 흔들림은 놓는 자리를 옮김 (바깥은 backdrop이 채움)
    W, H = config.SCREEN_W, config.SCREEN_H
    if scale >= 1:
        w, h = W / scale, H / scale
        left = max(0.0, min(W - w, cx - w / 2 - ox / scale))
        top = max(0.0, min(H - h, (H - 1 - cy) - h / 2 + oy / scale))
        return (left, top, w, h), (0, 0, W, H)
    w, h = W * scale, H * scale
    return (0, 0, W, H), ((W - w) / 2 + ox, (H - h) / 2 - oy, w, h)


def view_to_texture(mx, my, cx, cy, scale, ox=0.0, oy=0.0):
    # 화면에 보이는 점 (mx, my) → 카메라 전 화면 좌표 (마우스가 가리키는 곳을 카메라를 거꾸로 거쳐 구함)
    (sl, st, sw, sh), (dl, dt, dw, dh) = view_rects(cx, cy, scale, ox, oy)
    sy = config.SCREEN_H - 1 - my
    return sl + (mx - dl) * sw / dw, config.SCREEN_H - 1 - (st + (sy - dt) * sh / dh)


def end_view(cx, cy, scale, ox=0.0, oy=0.0, backdrop=None):
    # 보스 카메라: 텍스처를 view_rects대로 화면에 옮긴다. 뒤로 빠졌으면(scale < 1) 먼저 backdrop(dst)이 바깥을 채움
    SDL_SetRenderTarget(p2d.renderer, None)
    src, dst = view_rects(cx, cy, scale, ox, oy)
    if scale < 1 and backdrop is not None:
        backdrop(dst, scale)
    SDL_RenderCopy(p2d.renderer, zoom_target, SDL_Rect(*[int(v) for v in src]), SDL_Rect(*[int(v) for v in dst]))


def end_zoom(cx, cy, scale, tear=0.0, keep=False):
    # 화면으로 돌아와, 텍스처의 (cx, cy)(pico2d 화면 좌표) 주변을 scale배로 늘려 그린다.
    # 잘라낸 영역이 화면 밖으로 나가지 않게 가장자리에서 멈춘다. 돌려주는 값: (cx, cy)가 화면에서 보이는 위치
    # tear(0~1) > 0: 화면이 가로 띠로 찢어져 좌우로 어긋남 (일부 띠는 빨강·하늘색으로 물듦)
    SDL_SetRenderTarget(p2d.renderer, None)
    w, h = config.SCREEN_W / scale, config.SCREEN_H / scale
    left = max(0.0, min(config.SCREEN_W - w, cx - w / 2))
    top = max(0.0, min(config.SCREEN_H - h, (config.SCREEN_H - 1 - cy) - h / 2))   # SDL은 y가 아래로 증가
    if tear <= 0:
        SDL_RenderCopy(p2d.renderer, zoom_target, SDL_Rect(int(left), int(top), int(w), int(h)), None)
    else:
        fill_rect(0, 0, config.SCREEN_W, config.SCREEN_H, (0, 0, 0))       # 띠가 어긋난 틈은 검게
        n = config.TEAR_STRIPS
        for i in range(n):
            sy0, sy1 = top + h * i / n, top + h * (i + 1) / n                 # 텍스처에서 띠 하나
            dy0, dy1 = config.SCREEN_H * i / n, config.SCREEN_H * (i + 1) / n # 화면에서 그 띠 자리
            dx = random.uniform(-1, 1) * tear * config.TEAR_PX               # 띠마다 좌우로 어긋남
            tint = random.random()
            if tint < 0.08 * tear:
                SDL_SetTextureColorMod(zoom_target, 255, 110, 110)            # 가끔 빨강
            elif tint < 0.16 * tear:
                SDL_SetTextureColorMod(zoom_target, 110, 220, 255)            # 가끔 하늘색
            SDL_RenderCopy(p2d.renderer, zoom_target, SDL_Rect(int(left), int(sy0), int(w), max(1, int(sy1 - sy0))),
                           SDL_Rect(int(dx), int(dy0), config.SCREEN_W, max(1, int(dy1 - dy0))))
            SDL_SetTextureColorMod(zoom_target, 255, 255, 255)
    return (cx - left) * scale, config.SCREEN_H - 1 - ((config.SCREEN_H - 1 - cy) - top) * scale
