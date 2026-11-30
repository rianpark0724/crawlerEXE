# 웹 이식 0단계 — 가능성 확인용 테스트 페이지 (pygbag + pygame-ce), 3판
# 2판 결과: PC 정상, 모바일 20fps(사각형 400개당 −3fps → 기본 비용이 큼), 소리 없음, 확대 버튼 안 눌림(터치 = 터치 + 마우스 두 번 들어옴)
# 3판: 아래 버튼으로 하나씩 바꿔 가며 프레임 시간(ms)을 잼 — 해상도 · 사각형 수 · 반투명 층 · 확대 · 소리
import asyncio
import math
import random
import traceback

import pygame

SIZES = [(1280, 720), (960, 540), (640, 360)]
LOADS = [0, 400, 1200]
errors = []


def rot_rect(surf, color, cx, cy, w, h, ang):
    c, s = math.cos(ang), math.sin(ang)
    pts = [(cx + dx * c - dy * s, cy + dx * s + dy * c) for dx, dy in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
    pygame.draw.polygon(surf, color, pts)


async def main():
    pygame.init()
    size_i, load_i, alpha_on, zoom, snd, snd_state = 0, 1, True, False, None, '아직'
    W, H = SIZES[size_i]
    screen = pygame.display.set_mode((W, H))
    clock = pygame.time.Clock()
    fonts = {}

    def font(px):
        if px not in fonts:
            try:
                fonts[px] = pygame.font.Font('NotoSansKR-Regular.otf', px)
            except Exception:
                fonts[px] = pygame.font.Font(None, px)
        return fonts[px]

    surfs = {}

    def setup():
        nonlocal W, H, screen
        W, H = SIZES[size_i]
        screen = pygame.display.set_mode((W, H))
        surfs['canvas'] = pygame.Surface((W, H))
        surfs['trans'] = pygame.Surface((W, H), pygame.SRCALPHA)
    setup()
    glow = pygame.Surface((96, 96), pygame.SRCALPHA)
    for r in range(48, 0, -2):
        pygame.draw.circle(glow, (255, 90, 60, int(255 * (1 - r / 48) ** 2)), (48, 48), r)
    t, info, ms_avg = 0.0, '-', 0.0
    labels = ['해상도', '사각형', '반투명층', '확대', '소리']
    while True:
        try:
            dt = clock.tick(60) / 1000
            t += dt
            bw, bh = W // 5, max(36, H // 12)
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    return
                if e.type == pygame.FINGERDOWN:
                    info = '터치'
                    continue                                         # 위치는 함께 오는 마우스 이벤트로 (두 번 처리 안 함)
                if e.type != pygame.MOUSEBUTTONDOWN:
                    continue
                if not getattr(e, 'touch', False):
                    info = '마우스'
                x, y = e.pos
                if y < H - bh:
                    continue
                k = min(4, x // bw)                                  # 아래 버튼 다섯 칸
                if k == 0:
                    size_i = (size_i + 1) % len(SIZES)
                    setup()
                elif k == 1:
                    load_i = (load_i + 1) % len(LOADS)
                elif k == 2:
                    alpha_on = not alpha_on
                elif k == 3:
                    zoom = not zoom
                else:
                    try:                                             # 소리: 사용자가 누른 순간에 켜야 모바일에서 남
                        if snd is None:
                            pygame.mixer.init()
                            snd = pygame.mixer.Sound('eat.ogg')
                        snd.play()
                        snd_state = '재생함 (mixer %s)' % (pygame.mixer.get_init(),)
                    except Exception:
                        snd_state = '실패: ' + traceback.format_exc().splitlines()[-1][:60]
            t0 = pygame.time.get_ticks()
            target = surfs['canvas'] if zoom else screen
            target.fill((18, 20, 28))
            rng = random.Random(1)
            k = W / 1280                                             # 해상도가 낮으면 모양도 작게
            trans = surfs['trans']
            if alpha_on:
                trans.fill((0, 0, 0, 0))
            for i in range(LOADS[load_i]):
                col = (rng.randint(80, 255), rng.randint(80, 255), rng.randint(80, 255))
                x, y = rng.uniform(0, W), rng.uniform(0, H)
                if alpha_on and i % 4 == 0:
                    rot_rect(trans, col + (140,), x, y, 22 * k, 10 * k, t * 2 + i)
                else:
                    rot_rect(target, col, x, y, 22 * k, 10 * k, t * 2 + i)
            if alpha_on:
                target.blit(trans, (0, 0))
            for i in range(12):
                target.blit(glow, (W / 2 + math.cos(t + i) * 300 * k - 48, H / 2 + math.sin(t * 1.3 + i) * 200 * k - 48),
                            special_flags=pygame.BLEND_ADD)
            if zoom:
                z = 1.08
                sub = surfs['canvas'].subsurface(pygame.Rect(W * (1 - 1 / z) / 2, H * (1 - 1 / z) / 2, W / z, H / z))
                pygame.transform.scale(sub, (W, H), screen)
            ms = pygame.time.get_ticks() - t0
            ms_avg += (ms - ms_avg) * 0.1
            f = font(max(14, int(22 * k)))
            values = ['%dx%d' % (W, H), str(LOADS[load_i]), '켬' if alpha_on else '끔', '켬' if zoom else '끔', '누르기']
            for i in range(5):
                pygame.draw.rect(screen, (40, 44, 60), (i * bw + 3, H - bh + 3, bw - 6, bh - 6))
                screen.blit(f.render('%s: %s' % (labels[i], values[i]), True, (230, 230, 230)), (i * bw + 10, H - bh + 8))
            screen.blit(f.render('%.0f fps · 그리기 %.0fms · 입력 %s · 소리 %s' % (clock.get_fps(), ms_avg, info, snd_state),
                                 True, (230, 230, 230)), (12, 8))
            screen.blit(f.render('한글: 크롤러가 파란 링크를 먹는다', True, (110, 190, 255)), (12, 8 + f.get_height()))
            for j, err in enumerate(errors[-4:]):
                screen.blit(f.render(err[:90], True, (255, 120, 120)), (12, 70 + j * f.get_height()))
            pygame.display.flip()
        except Exception:
            errors.append(traceback.format_exc().splitlines()[-1])
        await asyncio.sleep(0)


asyncio.run(main())
