# 암흑 모드 (S16-1, PRD 10.1 스테이지 6 /404) — 화면이 거의 까맣고 발 주변만 보인다. 착지하면 그 자리가 잠깐 밝아진다.
# 그리는 법: 보이는 창을 DARK_CELL 칸으로 나누고, 칸마다 가장 가까운 빛까지의 거리로 어둡기(0~1)를 정한다.
# 한 줄에서 어둡기가 같은 칸이 이어지면 사각형 하나로 그려서 그리기 횟수를 줄인다 (대부분의 줄은 통째로 까만 사각형 하나).
import math

import config
from ui.draw import fill_rect, draw_static_text


class Darkness:
    def __init__(self):
        self.flashes = []                 # 착지 섬광 [x, y, 지난 시간] (월드 좌표)

    def flash(self, x, y):
        self.flashes.append([x, y, 0.0])

    def update(self, dt):
        for f in self.flashes:
            f[2] += dt
        self.flashes = [f for f in self.flashes if f[2] < config.DARK_FLASH_T]

    def lights(self, body):
        # 빛 목록 [(x, y, 반지름)] (월드): 발마다 · 머리 · 착지 섬광 (커졌다가 줄어듦)
        out = [(leg.foot_x, leg.foot_y, config.DARK_FOOT_R) for leg in body.all_legs()]
        head = body.segs[0]
        out.append((head.x, head.y, config.DARK_HEAD_R))
        for x, y, age in self.flashes:
            k = age / config.DARK_FLASH_T
            out.append((x, y, config.DARK_FLASH_R * (1 - k * k)))   # 처음엔 크게, 빨리 줄어듦
        return out

    def draw(self, camera, body, page):
        cell = config.DARK_CELL
        view_h = config.SCREEN_H - config.HUD_BAR_H
        cols = config.SCREEN_W // cell + 1
        rows = view_h // cell + 1
        dark = [[1.0] * cols for _ in range(rows)]
        for lx, ly, r in self.lights(body):
            if r <= 1:
                continue
            sx, sy = lx, ly - camera.y
            inner = r * config.DARK_SOFT                     # 이 안은 완전히 밝음, r까지 서서히 어두워짐
            c0, c1 = max(0, int((sx - r) // cell)), min(cols - 1, int((sx + r) // cell))
            r0, r1 = max(0, int((sy - r) // cell)), min(rows - 1, int((sy + r) // cell))
            for row in range(r0, r1 + 1):
                cy = row * cell + cell / 2
                line = dark[row]
                for col in range(c0, c1 + 1):
                    d = math.hypot(col * cell + cell / 2 - sx, cy - sy)
                    v = 0.0 if d <= inner else min(1.0, (d - inner) / (r - inner))
                    if v < line[col]:
                        line[col] = v
        steps = config.DARK_STEPS
        for row in range(rows):
            line = dark[row]
            start = 0
            for col in range(1, cols + 1):
                if col == cols or round(line[col] * steps) != round(line[start] * steps):
                    v = round(line[start] * steps) / steps
                    if v > 0:
                        fill_rect(start * cell, row * cell, (col - start) * cell, cell, (0, 0, 0), config.DARK_ALPHA * v)
                    start = col
        # 파란 링크는 어둠 속에서도 아주 흐리게 빛난다 (찾을 수는 있게). 먹은 링크·목표 키워드는 안 보임
        for item in page.items:
            if item[0] != 'link':
                continue
            x, y, text, size, lid = item[3:]
            sy = y - camera.y
            if -20 < sy < view_h and not page.groups[lid]['eaten']:
                draw_static_text(x, sy, text, size, page.style.LINK, config.DARK_LINK_GLOW)
