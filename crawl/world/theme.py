# 화면 모드 (S20) — dark(기본, 어려움 → 점수 보너스 config.DARK_BONUS) / light(화이트: 쉬움 — 밝은 바탕에서 크롤러·적이 잘 보임)
# 모드를 바꾸면 config와 레이아웃 파일의 '색 이름'들이 그 모드의 값을 가리키게 바꿔 끼운다 (apply).
#   GLOBAL      사이트와 상관없는 색 (페이지 바탕, 위쪽 주소 띠, 크롤러, 위키 글색 …) — config의 같은 이름
#   register    레이아웃 파일·클래스가 자기 색표 {'dark': {...}, 'light': {...}}를 등록 (모드가 바뀌면 같이 바뀜)
# 페이지는 만들 때 색을 정해 그려 두므로, 모드는 홈에서만 바꾸고 바꾼 뒤 페이지를 새로 만든다 (play_mode.set_mode).
import config

MODES = ('dark', 'light')
mode = ['dark']

GLOBAL = {
    'dark': {
        'COLOR_BG': (16, 20, 24),                # 페이지 뒤 바탕
        'COLOR_LEG': (205, 210, 220),            # 크롤러 다리
        'COLOR_OUTLINE': (235, 238, 245),        # 크롤러 마디 테두리·윤곽
        'COLOR_BODY': (34, 42, 70), 'COLOR_BODY_LIGHT': (90, 108, 160),
        'WIKI_TEXT': (234, 236, 240), 'WIKI_SUBTLE': (162, 169, 177), 'WIKI_LINK': (136, 163, 232),
        'WIKI_VISITED': (167, 153, 205), 'WIKI_REDLINK': (253, 120, 101), 'WIKI_BORDER': (84, 89, 93),
        'WIKI_BORDER_STRONG': (114, 119, 125), 'WIKI_BOX_BG': (32, 33, 34),
        'HUD_BAR_BG': (24, 26, 30), 'HUD_BAR_LINE': (58, 62, 70), 'HUD_FIELD_BG': (12, 14, 17), 'HUD_LABEL': (130, 136, 148),
        'SCROLL_TRACK': (28, 31, 36), 'SCROLL_THUMB': (110, 116, 126),
    },
    'light': {
        'COLOR_BG': (255, 255, 255),
        'COLOR_LEG': (78, 84, 100),              # 흰 바탕에서 보이게 진한 회색
        'COLOR_OUTLINE': (44, 50, 66),
        'COLOR_BODY': (52, 64, 104), 'COLOR_BODY_LIGHT': (120, 138, 190),
        'WIKI_TEXT': (32, 33, 34), 'WIKI_SUBTLE': (84, 89, 93), 'WIKI_LINK': (51, 102, 204),
        'WIKI_VISITED': (121, 90, 180), 'WIKI_REDLINK': (210, 50, 40), 'WIKI_BORDER': (200, 204, 209),
        'WIKI_BORDER_STRONG': (162, 169, 177), 'WIKI_BOX_BG': (248, 249, 250),
        'HUD_BAR_BG': (241, 243, 244), 'HUD_BAR_LINE': (218, 220, 224), 'HUD_FIELD_BG': (255, 255, 255), 'HUD_LABEL': (95, 99, 104),
        'SCROLL_TRACK': (241, 243, 244), 'SCROLL_THUMB': (178, 182, 188),
    },
}

palettes = []    # [(모듈 또는 클래스, {'dark': {이름: 색}, 'light': {...}})]


def set_names(target, values):
    for name, value in values.items():
        setattr(target, name, value)


def register(target, palette):
    # 레이아웃 파일(모듈)이나 클래스의 색 이름들을 모드에 따라 바뀌게 등록 — 등록하는 순간 지금 모드의 값으로
    palettes.append((target, palette))
    set_names(target, palette[mode[0]])


def apply(m):
    # 모드를 바꾸고 모든 색 이름을 그 모드의 값으로
    mode[0] = m if m in MODES else 'dark'
    set_names(config, GLOBAL[mode[0]])
    for target, palette in palettes:
        set_names(target, palette[mode[0]])


def page_palette():
    # 모든 레이아웃의 바탕 클래스(PageLayout)가 쓰는 색 — config의 위키 색과 같은 값 (위키는 이걸 그대로 씀)
    return {m: {'TEXT': GLOBAL[m]['WIKI_TEXT'], 'LINK': GLOBAL[m]['WIKI_LINK'], 'VISITED': GLOBAL[m]['WIKI_VISITED'],
                'REDLINK': GLOBAL[m]['WIKI_REDLINK'], 'BG': GLOBAL[m]['COLOR_BG'],
                'HOVER': (40, 43, 48) if m == 'dark' else (240, 242, 245),   # 호버 강조 바탕
                'ALPHA': config.WIKI_ALPHA if m == 'dark' else 0.85} for m in MODES}


def light():
    return mode[0] == 'light'


set_names(config, GLOBAL['dark'])    # config에 COLOR_OUTLINE 같은 새 이름이 생김
