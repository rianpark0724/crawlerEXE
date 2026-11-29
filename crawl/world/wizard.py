# 크롤러 설치 마법사 (crawl://install, S13) — 화면 배치·그리기·문구를 이 파일에 모아 둔다.
# 그래픽을 바꿀 때는 이 파일만 고치면 된다: 영역 위치는 rects(), 단계별 그림은 draw_<단계>(), 글은 TEXT.
# 단계: loading(준비 창) → opening(창이 커짐) → welcome → select → confirm → build → done
# 버튼·목록 줄은 '칸'(slot)이라서 크롤러의 눈이 그 위에 서 있으면 눌린다 (play_mode의 standing_spot).
import config
from ui.draw import fill_rect, draw_rect, draw_line, draw_static_text, text_width, fill_circle, draw_circle

C = {  # 마법사 색 (그래픽을 바꿀 때 여기부터)
    'win': (30, 33, 40), 'title': (20, 22, 28), 'banner': (14, 16, 22), 'banner_ink': config.COLOR_ORANGE,
    'line': (70, 76, 90), 'text': (225, 228, 235), 'sub': (150, 156, 170), 'btn': (44, 48, 58),
    'btn_on': config.COLOR_GOLD, 'btn_off': (95, 100, 112), 'bar': (60, 190, 90), 'pick': (50, 70, 110),
}
TEXT = {
    'loading_title': 'CRAWL.EXE Setup',
    'loading': '설치 마법사를 준비하는 중...',
    'win_title': 'CRAWL.EXE 크롤러 설치 마법사',
    'welcome_h': 'CRAWL.EXE 크롤러 설치 마법사에 오신 것을 환영합니다',
    'welcome': ['이 마법사는 웹을 기어 다닐 크롤러를 설치합니다.', '',
                '설치하는 동안 지금 크롤러는 잠시 분해되고', '눈만 남아 이 창의 버튼을 누릅니다.', '',
                '계속하려면 [다음] 버튼 위에 서 있으세요.'],
    'select_h': '구성 요소 선택', 'select_s': '설치할 크롤러를 고르세요.',
    'confirm_h': '설치 준비 완료', 'confirm_s': '아래 내용으로 설치합니다. [설치] 버튼 위에 서 있으세요.',
    'build_h': '설치하는 중', 'build_s': '크롤러의 몸을 만드는 동안 기다리세요.',
    'done_h': 'CRAWL.EXE 크롤러 설치 마법사를 완료했습니다',
    'done': ['크롤러가 설치되었습니다.', '', '새 크롤러를 움직여 보세요.', '잠시 뒤 홈으로 돌아갑니다.'],
}
STEP_NAMES = {'welcome': '시작', 'select': '구성 요소', 'confirm': '준비 완료', 'build': '설치', 'done': '완료'}


class Wizard:
    def __init__(self, page_h):
        w, h = config.WIZ_W, config.WIZ_H
        self.x = (config.SCREEN_W - w) / 2
        self.y = (page_h - h) / 2 - 10
        self.w, self.h = w, h

    # ── 영역 (월드 = 화면, 한 화면짜리 페이지) ──
    def rects(self):
        x, y, w, h = self.x, self.y, self.w, self.h
        r = {'win': (x, y, w, h), 'title': (x, y + h - 30, w, 30)}
        r['banner'] = (x, y + 64, 200, h - 94)                              # 왼쪽 세로 배너 (시작·완료 단계)
        r['head'] = (x, y + h - 30 - 64, w, 64)                             # 위쪽 머리글 (가운데 단계들)
        r['body'] = (x + 24, y + 70, w - 48, h - 30 - 64 - 80)              # 가운데 내용
        r['foot'] = (x, y, w, 64)                                           # 아래 버튼 줄
        p = config.WIZ_PREVIEW
        bx, by, bw, bh = r['body']
        r['preview'] = (bx + bw - p, by + (bh - p) / 2, p, p)               # 오른쪽 미리보기 칸 (설치되는 자리)
        bw2, bh2 = config.WIZ_BTN_W, config.WIZ_BTN_H                       # 버튼: 오른쪽 아래부터 [취소] [다음] [뒤로]
        right = x + w - 20
        r['btn_cancel'] = (right - bw2, y + 14, bw2, bh2)
        r['btn_next'] = (right - bw2 * 2 - 30, y + 14, bw2, bh2)
        r['btn_back'] = (right - bw2 * 3 - 38, y + 14, bw2, bh2)
        return r

    def preview_rect(self):
        return self.rects()['preview']

    def row_rect(self, i):
        # 구성 요소 목록의 i번째 줄
        bx, by, bw, bh = self.rects()['body']
        rh = config.WIZ_ROW_H
        return bx, by + bh - 6 - (i + 1) * (rh + 6), bw - config.WIZ_PREVIEW - 30, rh

    # ── 단계별 칸 (버튼·목록 줄) ──
    def slots(self, step, sel, locked):
        r = self.rects()

        def btn(key, label, action, rect, enabled=True):
            return {'key': key, 'label': label, 'action': ('wiz', action), 'enabled': enabled, 'rect': rect}
        if step == 'welcome':
            return [btn('next', '다음 >', 'next', r['btn_next']), btn('cancel', '취소', 'cancel', r['btn_cancel'])]
        if step == 'select':
            rows = [{'key': 'row%d' % i, 'label': '', 'action': ('wiz', 'pick', i), 'enabled': True, 'rect': self.row_rect(i)}
                    for i in range(len(config.CRAWLER_KINDS)) if i != sel]   # 고른 줄은 다시 누를 필요 없음
            return rows + [btn('back', '< 뒤로', 'back', r['btn_back']), btn('next', '다음 >', 'next', r['btn_next'], not locked),
                           btn('cancel', '취소', 'cancel', r['btn_cancel'])]
        if step == 'confirm':
            return [btn('back', '< 뒤로', 'back', r['btn_back']), btn('install', '설치', 'install', r['btn_next']),
                    btn('cancel', '취소', 'cancel', r['btn_cancel'])]
        if step == 'done':
            return [btn('finish', '마침', 'finish', r['btn_cancel'])]
        return []                                                           # 준비·설치 중엔 누를 것 없음

    # ── 그리기 ──
    def draw(self, camera, info, slots, fill):
        st = info['state']
        if st == 'loading':
            self.draw_loading(camera, info)
            return
        k = 1.0 if st != 'opening' else info['open']                        # 창이 커지며 열림 (0 → 1)
        if k < 1:
            x, y, w, h = self.x, self.y, self.w, self.h
            cx, cy = x + w / 2, y + h / 2 - camera.y
            ww, hh = w * (0.6 + 0.4 * k), h * (0.6 + 0.4 * k)
            fill_rect(cx - ww / 2, cy - hh / 2, ww, hh, C['win'], 0.4 + 0.6 * k)
            draw_rect(cx - ww / 2, cy - hh / 2, ww, hh, 1, C['line'], k)
            return
        self.draw_frame(camera, info)
        {'welcome': self.draw_welcome, 'select': self.draw_select, 'confirm': self.draw_confirm,
         'build': self.draw_build, 'done': self.draw_done}[st](camera, info)
        self.draw_slots(camera, slots, fill, info)

    def draw_loading(self, camera, info):
        # 준비 창: 작은 대화상자 + 막대
        w, h = 380, 120
        x, y = (config.SCREEN_W - w) / 2, self.y + self.h / 2 - h / 2 - camera.y
        fill_rect(x + 5, y - 5, w, h, (0, 0, 0), 0.5)
        fill_rect(x, y, w, h, C['win'])
        draw_rect(x, y, w, h, 1, C['line'])
        fill_rect(x, y + h - 26, w, 26, C['title'])
        draw_static_text(x + 10, y + h - 20, TEXT['loading_title'], 12, C['text'], 1.0, 'bold')
        draw_static_text(x + 20, y + 56, TEXT['loading'], 14, C['text'])
        fill_rect(x + 20, y + 24, w - 40, 14, C['btn'])
        fill_rect(x + 20, y + 24, (w - 40) * info['load'], 14, C['bar'])
        draw_rect(x + 20, y + 24, w - 40, 14, 1, C['line'])

    def draw_frame(self, camera, info):
        # 창 틀: 그림자 · 바탕 · 제목 줄(닫기 X) · 단계 표시 · 아래 버튼 줄 구분선
        r = self.rects()
        x, y, w, h = r['win']
        y -= camera.y
        fill_rect(x + 7, y - 7, w, h, (0, 0, 0), 0.5)
        fill_rect(x, y, w, h, C['win'])
        draw_rect(x, y, w, h, 1, C['line'])
        fill_rect(x, y + h - 30, w, 30, C['title'])
        draw_static_text(x + 12, y + h - 23, TEXT['win_title'], 13, C['text'], 1.0, 'bold')
        bx = x + w - 26
        draw_line(bx, y + h - 20, bx + 10, y + h - 10, 1, C['sub'])
        draw_line(bx, y + h - 10, bx + 10, y + h - 20, 1, C['sub'])
        draw_line(x, y + 64, x + w, y + 64, 1, C['line'])
        steps = ['welcome', 'select', 'confirm', 'build', 'done']           # 아래 왼쪽: 단계 표시 (지금 단계는 밝게)
        cx = x + 16
        for s in steps:
            on = s == info['state']
            label = STEP_NAMES[s]
            draw_static_text(cx, y + 24, label, 11, C['text'] if on else C['sub'], 1.0, 'bold' if on else 'ui')
            cx += text_width(label, 11, 'bold') + 8
            if s != steps[-1]:
                draw_static_text(cx - 4, y + 24, '›', 11, C['sub'])
                cx += 6
        if info.get('dev'):
            draw_static_text(x + w - 170, y + h - 22, '[DEV] ALL UNLOCKED', 11, config.COLOR_RED, 1.0, 'bold')   # 제목 줄 오른쪽

    def draw_head(self, camera, title, sub):
        x, y, w, h = self.rects()['head']
        y -= camera.y
        fill_rect(x + 1, y, w - 2, h, C['title'])
        draw_line(x, y, x + w, y, 1, C['line'])
        draw_static_text(x + 24, y + h - 28, title, 17, C['text'], 1.0, 'bold')
        draw_static_text(x + 24, y + 12, sub, 13, C['sub'])
        fill_circle(x + w - 44, y + h / 2, 18, (0, 0, 0))                    # 오른쪽 위 작은 아이콘 자리 (그래픽 교체용)
        draw_circle(x + w - 44, y + h / 2, 18, 1, C['banner_ink'])
        fill_rect(x + w - 47, y + h / 2 - 3, 6, 6, C['banner_ink'])

    def draw_banner(self, camera):
        # 시작·완료 단계 왼쪽 세로 배너 (그래픽 교체용 자리): 지금은 큰 로고 글자와 줄무늬
        x, y, w, h = self.rects()['banner']
        y -= camera.y
        fill_rect(x + 1, y, w, h, C['banner'])
        for i in range(0, int(h), 14):
            fill_rect(x + 1, y + i, w, 1, C['line'], 0.25)
        draw_static_text(x + 20, y + h - 60, 'CRAWL', 30, C['banner_ink'], 1.0, 'bold')
        draw_static_text(x + 20, y + h - 94, '.EXE', 30, C['banner_ink'], 1.0, 'bold')
        fill_rect(x + 20, y + 30, 14, 14, C['banner_ink'])                    # 크롤러 눈

    def draw_paragraph(self, camera, x, y, lines, size=14):
        for i, line in enumerate(lines):
            draw_static_text(x, y - camera.y - i * (size + 10), line, size, C['text'])

    def draw_welcome(self, camera, info):
        self.draw_banner(camera)
        bx, by, bw, bh = self.rects()['banner']
        x = bx + bw + 30
        top = by + bh - 40
        draw_static_text(x, top - camera.y, TEXT['welcome_h'], 18, C['text'], 1.0, 'bold')
        self.draw_paragraph(camera, x, top - 50, TEXT['welcome'])

    def draw_select(self, camera, info):
        self.draw_head(camera, TEXT['select_h'], TEXT['select_s'])
        for i, kind in enumerate(config.CRAWLER_KINDS):                     # 목록: 라디오 버튼 + 이름 + 자물쇠
            x, y, w, h = self.row_rect(i)
            y -= camera.y
            on = i == info['sel']
            locked = kind in info['locked_kinds']
            fill_rect(x, y, w, h, C['pick'] if on else C['btn'], 0.9 if on else 0.6)
            draw_rect(x, y, w, h, 1, C['btn_on'] if on else C['line'])
            draw_circle(x + 20, y + h / 2, 7, 1, C['text'])
            if on:
                fill_circle(x + 20, y + h / 2, 4, C['btn_on'])
            name = config.KIND_INFO[kind]['name']
            draw_static_text(x + 38, y + h / 2 - 9, name, 15, C['sub'] if locked else C['text'], 1.0, 'bold')
            if locked:
                draw_static_text(x + w - 46, y + h / 2 - 8, '잠김', 12, C['btn_off'], 1.0, 'bold')
            else:
                kb = info.get('kind_best', {}).get(kind)       # 이 크롤러의 최고 기록 (점수·등급)
                if kb:
                    t = '최고 %s점 %s' % ('{:,}'.format(kb['score']), kb['grade'])
                    draw_static_text(x + w - 12 - text_width(t, 12, 'bold'), y + h / 2 - 8, t, 12, C['sub'], 1.0, 'bold')
        kind = config.KIND_INFO[info['kind']]                               # 아래: 고른 크롤러 설명
        x, y, w, h = self.row_rect(len(config.CRAWLER_KINDS) - 1)
        ty = y - 30
        draw_static_text(x, ty - camera.y, kind['tag'], 14, C['text'], 1.0, 'bold')
        for i, line in enumerate(kind['lines']):
            draw_static_text(x, ty - 24 - i * 19 - camera.y, '· ' + line, 12, C['sub'])
        self.draw_preview_box(camera, info)

    def draw_preview_box(self, camera, info):
        x, y, w, h = self.rects()['preview']
        y -= camera.y
        fill_rect(x, y, w, h, config.COLOR_BG)
        draw_rect(x, y, w, h, 1, C['line'])
        draw_static_text(x + 8, y + h - 18, '미리보기', 11, C['sub'])
        if info['locked']:
            fill_rect(x, y, w, h, (0, 0, 0), 0.65)
            draw_static_text(x + (w - text_width('잠김', 22, 'bold')) / 2, y + h / 2 + 4, '잠김', 22, C['btn_off'], 1.0, 'bold')
            t = info['unlock']
            draw_static_text(x + (w - text_width(t, 11)) / 2, y + h / 2 - 22, t, 11, config.COLOR_GOLD)

    def draw_confirm(self, camera, info):
        self.draw_head(camera, TEXT['confirm_h'], TEXT['confirm_s'])
        bx, by, bw, bh = self.rects()['body']
        kind = info['kind']
        rows = [('설치할 크롤러', config.KIND_INFO[kind]['name']), ('설치 위치', 'crawl://home/crawlers/' + kind),
                ('구성', info['parts']), ('조작', config.KIND_INFO[kind]['lines'][0])]
        box = (bx, by + 20, bw - config.WIZ_PREVIEW - 30, bh - 40)
        fill_rect(box[0], box[1] - camera.y, box[2], box[3], (20, 22, 28))
        draw_rect(box[0], box[1] - camera.y, box[2], box[3], 1, C['line'])
        for i, (label, value) in enumerate(rows):
            ry = box[1] + box[3] - 34 - i * 34 - camera.y
            draw_static_text(box[0] + 16, ry, label, 13, C['sub'])
            draw_static_text(box[0] + 130, ry, value, 13, C['text'])
        self.draw_preview_box(camera, info)

    def draw_build(self, camera, info):
        self.draw_head(camera, TEXT['build_h'], TEXT['build_s'])
        bx, by, bw, bh = self.rects()['body']
        lw = bw - config.WIZ_PREVIEW - 30
        draw_static_text(bx, by + bh - 40 - camera.y, info['status'], 13, C['text'])
        fill_rect(bx, by + bh - 74 - camera.y, lw, 18, C['btn'])
        fill_rect(bx, by + bh - 74 - camera.y, lw * info['progress'], 18, C['bar'])
        draw_rect(bx, by + bh - 74 - camera.y, lw, 18, 1, C['line'])
        for i, line in enumerate(info['log'][-6:]):                         # 지나간 작업 기록
            draw_static_text(bx, by + bh - 110 - i * 20 - camera.y, line, 11, C['sub'], 1.0, 'mono')
        self.draw_preview_box(camera, info)

    def draw_done(self, camera, info):
        self.draw_banner(camera)
        bx, by, bw, bh = self.rects()['banner']
        x = bx + bw + 30
        top = by + bh - 40
        draw_static_text(x, top - camera.y, TEXT['done_h'], 18, C['text'], 1.0, 'bold')
        self.draw_paragraph(camera, x, top - 50, TEXT['done'])

    def draw_slots(self, camera, slots, fill, info):
        # 버튼: 회색 바탕 + 테두리(눌리면 금색) + 글. 서 있는 동안 아래부터 주황으로 차오름. 목록 줄은 테두리만 차오름
        for slot in slots:
            x, y, w, h = slot['rect']
            y -= camera.y
            if slot['key'].startswith('row'):
                if slot['key'] == fill[0]:
                    fill_rect(x, y, w * fill[1], 3, config.COLOR_ORANGE)
                continue
            on = slot['enabled']
            fill_rect(x, y, w, h, C['btn'])
            if slot['key'] == fill[0]:
                fill_rect(x, y, w * fill[1], h, config.COLOR_ORANGE, 0.4)
            draw_rect(x, y, w, h, 2 if on else 1, C['btn_on'] if on else C['btn_off'])
            tw = text_width(slot['label'], 14, 'bold')
            draw_static_text(x + (w - tw) / 2, y + h / 2 - 9, slot['label'], 14, C['text'] if on else C['btn_off'], 1.0, 'bold')
