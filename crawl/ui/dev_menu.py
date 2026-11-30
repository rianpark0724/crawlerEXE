# 디버그 메뉴 (개발용, web 브랜치) — PC는 F3, 폰은 위쪽 띠 왼쪽 'CRAWL.EXE'를 1초 길게 눌러 열고 닫는다.
# 열려 있는 동안 게임은 멈춤. 화면 오른쪽 패널의 버튼을 마우스·터치로 누른다 ("크롤러로만" 원칙의 예외 — 개발 도구).
# 여기는 모양·누르기만 — 누른 버튼의 할 일(action)은 play_mode.dev_do가 한다. 한 번이라도 쓰면 그 실행 동안 기록·해금은 저장 안 함.
import config
from ui.draw import fill_rect, draw_rect, draw_static_text, text_width

TABS = ['이동', '문서', '몸', '적', '보스']
X, Y, W, H = 650, 24, 610, 650          # 패널 (화면 좌표, 왼쪽 아래 기준)
COLS, BW, BH, GAP = 4, 142, 36, 8
state = {'open': False, 'tab': 0, 'msg': ''}


def is_open():
    return state['open']


def toggle(on=None):
    state['open'] = (not state['open']) if on is None else on
    state['msg'] = ''


def items(ctx):
    # 지금 탭의 버튼 [(글, 할 일)] — ctx: play_mode가 주는 지금 상태 (사이트 문서들, 크롤러, 무적인지 …)
    tab = TABS[state['tab']]
    if tab == '이동':
        out = [('홈', ('home',)), ('튜토리얼', ('site', 'tutorial')), ('도감', ('codex',)), ('보스 데모', ('bossdemo',))]
        out += [(name, ('site', sid)) for sid, name in ctx['sites']]
        out += [('목표 문서로', ('goal_doc',)), ('목표 밟기 (클리어)', ('clear',))]
        return out
    if tab == '문서':
        return [(t, ('doc', t)) for t in ctx['docs']]
    if tab == '몸':
        return [('다리 회복', ('heal',)), ('마디 +1', ('grow', None)), ('LONG 다리', ('grow', 'long')),
                ('SPIKE 다리', ('grow', 'spike')), ('MAG 다리', ('grow', 'mag')),
                ('무적 끄기' if ctx['god'] else '무적 켜기', ('god',)), ('데이터 +10', ('data',)),
                ('□ 사각형', ('kind', 'box')), ('△ 삼각형', ('kind', 'tri')), ('○ 원형', ('kind', 'orb')),
                ('F1 디버그 뷰', ('f1',))]
    if tab == '적':
        return [(name, ('spawn', k)) for k, name in ctx['enemies']]
    return [('페이즈 1', ('phase', 1)), ('페이즈 2', ('phase', 2)), ('페이즈 3', ('phase', 3)),
            ('과부하 링크', ('gold',)), ('격파', ('kill',))] if ctx['boss'] else []


def button_rects(n):
    top = Y + H - 96                     # 탭 줄 아래부터
    out = []
    for i in range(n):
        c, r = i % COLS, i // COLS
        out.append((X + 12 + c * (BW + GAP), top - (r + 1) * (BH + GAP) + GAP, BW, BH))
    return out


def tab_rects():
    w = (W - 24) / len(TABS)
    return [(X + 12 + i * w, Y + H - 82, w - 6, 32) for i in range(len(TABS))]


def inside(px, py, r):
    x, y, w, h = r
    return x <= px <= x + w and y <= py <= y + h


def click(px, py, ctx):
    # 누름 (화면 좌표). 돌려주는 값: 할 일 튜플 · None
    if not inside(px, py, (X, Y, W, H)):
        return None
    if inside(px, py, (X + W - 44, Y + H - 40, 36, 32)):
        return ('close',)
    for i, r in enumerate(tab_rects()):
        if inside(px, py, r):
            state['tab'] = i
            state['msg'] = ''
            return None
    its = items(ctx)
    for (label, action), r in zip(its, button_rects(len(its))):
        if inside(px, py, r):
            return action
    return None


def fit(s, w, size):
    while s and text_width(s + '…', size) > w:
        s = s[:-1]
    return s


def draw(ctx):
    fill_rect(X, Y, W, H, (14, 16, 22), 0.94)
    draw_rect(X, Y, W, H, 2, config.COLOR_ORANGE)
    draw_static_text(X + 14, Y + H - 30, 'DEBUG  (F3 · CRAWL.EXE 길게 눌러 닫기)', 15, config.COLOR_ORANGE, 1.0, 'bold')
    draw_static_text(X + W - 32, Y + H - 32, 'X', 18, (255, 255, 255), 1.0, 'bold')
    for i, (x, y, w, h) in enumerate(tab_rects()):
        on = i == state['tab']
        fill_rect(x, y, w, h, config.COLOR_ORANGE if on else (40, 44, 56))
        draw_static_text(x + (w - text_width(TABS[i], 15, 'bold')) / 2, y + 7, TABS[i], 15, (20, 20, 20) if on else (220, 224, 232), 1.0, 'bold')
    its = items(ctx)
    if not its:
        draw_static_text(X + 16, Y + H - 140, '지금 화면에 보스가 없음', 14, (160, 166, 178))
    for (label, action), (x, y, w, h) in zip(its, button_rects(len(its))):
        fill_rect(x, y, w, h, (34, 38, 50))
        draw_rect(x, y, w, h, 1, (80, 88, 106))
        s = label if text_width(label, 13) <= w - 12 else fit(label, w - 12, 13) + '…'
        draw_static_text(x + 6, y + 10, s, 13, (230, 232, 240))
    if state['msg']:
        draw_static_text(X + 16, Y + 14, state['msg'], 14, config.COLOR_GOLD, 1.0, 'bold')
