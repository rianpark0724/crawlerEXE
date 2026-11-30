# 플레이 화면 — 사이트(스테이지)를 읽어 시작 문서를 페이지로 만들고, 크롤러가 커서를 따라 걷는다. F1 디버그 뷰.
# 문서 이동: 페이지 끝 '다음 문서' 상자의 칸을 발로 밟는다 (PRD 11.3-3). 모든 상호작용은 크롤러로.
# 클리어: 키워드 자리에서 창이 열려 crawl://complete 결과 페이지로 — 크롤러는 화면에서 사라지지 않는다 (PRD 12).
import copy
import math
import random

from ui.screen import (get_events, SDL_QUIT, SDL_KEYDOWN, SDLK_ESCAPE, SDLK_F1, SDLK_F2, SDLK_F12, SDLK_m, SDL_MOUSEMOTION,
                       SDL_MOUSEBUTTONDOWN, SDL_MOUSEBUTTONUP, SDL_BUTTON_LEFT, SDL_BUTTON_RIGHT,
                       SDL_FINGERDOWN, SDL_FINGERUP, SDL_FINGERMOTION, go_fullscreen, SDLK_F3)   # 데스크톱·웹 공통
from ui import touch, dev_menu

import config
import game_framework
from crawler.body import Body
from crawler.tri import TriBody
from crawler.orb import OrbBody
from crawler.ingest import Ingest
from world.camera import Camera
from world.stage import Page, load_site, pick_goal, mark_goal, LAYOUTS, fit_text
from world.crawl_page import CrawlPage
from world.objects import place_parts
from world.enemies import place_enemies, place_walls, draw_revert_arrow, RefreshBand, RevertBot, ProtectedBlock
from world.collision import leg_hit, circle_circle, circle_rect, leg_hit_rect
from world.hole import draw_hole, BitLeak
from world.grinder import Grinder, Eye
from world.wizard import Wizard
from world.purge import FullVaccine, Installer, draw_noise
from world.comments import CommentNest
from world.ads import AdSpawner
from world.shop_enemies import Captcha, Vaccine, StarThrower, StarShot, TimeDeal, Recommender, Cart, CartRush
from world.video_enemies import AdBar, MiniPlayer, MiniWindow, Autoplay, Buffering, DoubleTap, SubscribeButton
from world.mail_enemies import SpamSwarm, AttachBomb
from world.darkness import Darkness
from world.boss import VaccineCore, Shot, BossEye
from world.home_deco import HomeTitle, SiteStack
from world import codex, theme, texts
from world.stage import rewrite
from ui.hud import draw_scrollbar, draw_bar, goal_spot
from ui.draw import fill_rect_rotated, draw_line, draw_rect, draw_circle, fill_circle, fill_rect, draw_static_text, text_width, text_height, begin_zoom, end_zoom, end_view, view_to_texture, blend_add, new_canvas
from ui import debug_view
import save
import sound

mouse_x, mouse_y = 0.0, 0.0   # 커서 위치 (화면 좌표, y 위로 증가) — 커서 그리기용
target_x, target_y = 0.0, 0.0 # 커서 위치 (월드 좌표) — 크롤러 목표
body = None                   # 크롤러 몸
left_down = False             # 좌클릭을 누르고 있는지 (질주)
camera = None
page = None
site = None                   # 지금 사이트 (설정 + 문서들, dict)
data_count = 0                # 먹은 데이터(링크) 수 — 문서를 넘어가도 유지
ingest = Ingest()             # 링크 섭취 연출 + 몸에 저장된 단어 (문서를 넘어가도 유지)
frontier = []                 # 방문 대기열: 먹었지만 아직 안 간 문서 제목들 (PRD 11.3)
visited = []                  # 방문한 문서 제목들 (순서대로)
goal = None                   # 이번 판 목표 {'page': 문서, 'keyword': 키워드, 'hops': 시작에서 몇 단계}
cleared = False               # 목표 키워드를 먹고 탈출했는지
clear_timer = 0.0             # 키워드를 먹은 뒤 탈출 창이 열리기까지 남은 시간
clear_spot = None             # 먹은 키워드 상자 (x, y, w, h) — 탈출 창이 여기서 열린다
lost = False                  # 다리를 모두 잃었는지 (GAME OVER)
lost_timer = 0.0              # 다리를 모두 잃은 뒤 crawl://lost 창이 열리기까지 남은 시간
lost_doc = ''                 # 다리를 모두 잃은 문서 (결과 페이지 표시용)
frozen = [False]              # '응답 없음' — 화면이 굳어 크롤러·카메라가 움직이지 않음
arrive_hole = [0.0]           # 구멍으로 들어온 새 문서 맨 위의 도착 구멍이 메워지기까지 남은 시간
chew_ready = [None]           # 이 문서에서 껍데기를 갉을 수 있게 되는 시각 (링크를 다 먹은 순간 + CHEW_UNLOCK)
leak = BitLeak()              # 구멍에서 새어 나오는 0·1 조각
leak_timer = [0.0]
chew_jolt = [0.0]             # 갉을 때마다 구멍이 흔들리는 남은 시간
death_spot = (0.0, 0.0)       # 확대된 화면에서 머리가 보이는 위치 (빨간 창이 여기서 열림)
ability_fx = []               # 능력 파츠가 쓰인 자리 [x, y, 나이, 종류, 맞았는지] — 고리가 퍼짐
messages = []                 # 떠오르는 글 [x, y, 글, 나이] (월드 좌표) — '크롤링이 부족합니다'
pages = {}                    # 한 번 연 문서의 Page (제목 → Page) — 다시 와도 먹은 링크가 보라로 남게
history = []                  # 지나온 문서 제목들 — '뒤로' 칸이 마지막 것으로 간다
footprints = []               # 이 문서의 발자국 [(x, y) 또는 None(WAVE로 끊김)] — 되돌리기 봇이 따라옴
next_doc = None               # 이번 프레임에 다 채운 칸 (할 일, 칸 위치) — 걷기 처리가 끝난 뒤 창 열기 시작
opening = None                # 새 창이 열리는 중: {'action', 'name'(창 제목), 'url', 'rect'(시작 칸, 월드), 'color', 't'}
checkpoint = None             # 지금 사이트에 들어올 때의 {몸, 데이터, 저장 조각} — 죽으면 여기서 다시
stage_order = config.STAGE_ORDER   # 이번 판의 사이트 순서 (데모 판이면 DEMO_ORDER)
boss_phase0 = [1]                    # 보스가 시작하는 페이즈 (보스 데모면 BOSS_DEMO_PHASE)
wiz_seen = [False]            # 설치 마법사 준비 창(로딩)은 처음 한 번만
wiz = None                    # 크롤러 설치 마법사 상태 (crawl://install에 있는 동안) — 아래 open_install
crawler_kind = 'box'          # 이번 판의 크롤러 종류 ('box' 사각형 / 'tri' 삼각형 / 'orb' 원형) — python main.py tri
feed = {'k': 0, 't': 0.0, 'move': None, 'from': 0.0, 'cut': 0.0}   # 쇼츠 화면: 지금 카드 · 재생 시간 · 넘어가는 중(지난 시간) · 다리 잘림 간격
hook = [None]                 # 피싱 낚싯줄 {줄 끝 화면 좌표·속도·목적지, 't', 'drain'} (메일) — 걸려 있지 않으면 None
site_unlocks = []             # 방금 넘긴 사이트로 새로 해금된 크롤러 (전송 창·최종 화면에 표시)
darkness = Darkness()         # 암흑 모드 (사이트 설정 darkness) — 발 주변 빛·착지 섬광
music = [None]                # 지금 켜 둔 배경음 층 (바뀔 때만 sound.set_layers)
run_log = []                  # 이번 판 사이트별 기록 [{name, time, par, data, legs}] — 깔때기 영수증·등급
warm_canvas = [None]          # 문서를 미리 그려 보는 빈 텍스처 (S19-3)
goal_reveal = [None]          # 목표 키워드 등장 연출이 시작된 뒤 지난 시간 (None = 연출 없음)
home_deco = [None]            # 홈 꾸밈 (블록 글자 로고, 사이트 창 더미) — 홈에서만
dev_god = [False]             # 디버그 메뉴 무적
still_ready = [False]         # 웹: 죽어서 멈춘 화면을 그려 두었는지 (draw)
grinder = None                # crawl://final의 데이터 깔때기 (완전 클리어 때만)
final_time = None             # 크롤러가 다 갈린 순간의 전체 시간 (이때 시간이 멈춤)
respawn_t = 0.0               # 다 짜낸 뒤 눈이 튀어나오기까지 남은 시간
site_time = 0.0               # 지금 사이트에 머문 시간 — par_time을 넘기면 완전 백신
paused = [False]              # ESC 일시정지 중 (세상과 몸은 멈추고, 머리에서 빠져나온 눈이 칸을 고름)
pause_eye = None              # 일시정지 때 머리에서 빠져나온 네모 눈 (Eye)
purge = None                  # 완전 백신 NULL.EXE (FullVaccine) — 나타났으면
installer = None              # NULL.EXE 설치 창 (Installer, 벽) — 게이지가 차는 중이면
play_time = 0.0               # 플레이 시간 (출구 깜빡임 등)
fade = 0.0                    # 문서를 옮긴 뒤 남은 밝아짐 시간
hit_stop = 0.0                # 피격 순간 멈칫이 남은 시간 (이동안 게임이 멈춤)
shake = 0.0                   # 화면 흔들림이 남은 시간
data_flash = 0.0              # 데이터를 잃어 띠의 DATA가 빨갛게 깜빡이는 시간
charge = {'key': None, 'fill': 0.0, 'tick': 0.0}   # 칸·껍데기 채우기: 어느 자리 위에, 몇 초 서 있었는지, 다음 갉기 연출까지


def make_body(x, y):
    # 이번 판의 크롤러 종류로 몸을 만든다 (□ 사각형 Body / △ 삼각형 TriBody / ○ 원형 OrbBody)
    return {'tri': TriBody, 'orb': OrbBody}.get(crawler_kind, Body)(x, y)


def init(start='home', kind=None):
    # 새 판: crawl://home에서 시작 (개발용으로 사이트 이름을 주면 그 사이트부터).
    # 몸·데이터·시간은 판 전체에 이어진다 — 사이트를 넘어가도 그대로 (S10-7). kind: 크롤러 종류 (없으면 그대로)
    global mouse_x, mouse_y, left_down, body, data_count, ingest, play_time, crawler_kind
    global wiz
    wiz = None
    if kind is not None:
        crawler_kind = kind
    elif start == 'home':
        save.load()
        theme.apply(save.data['mode'])              # 저장된 화면 모드 (다크/화이트)
        last = save.data['kind']
        crawler_kind = last if last in config.CRAWLER_KINDS and save.unlocked(last) else 'box'   # 마지막으로 설치한 크롤러
    left_down = False
    body = None                                     # 새 판: 시작 마디 수로
    data_count, play_time = 0, 0.0
    ingest = Ingest()                               # 새 판: 몸은 비어서 시작
    random.seed(config.RANDOM_SEED)                 # None이면 매번 다른 판
    mouse_x, mouse_y = config.SCREEN_W / 2, config.SCREEN_H / 2   # 첫 마우스 이벤트 전에는 화면 가운데
    global stage_order
    if start == 'demo':                             # 데모 판: 사이트마다 바로 넘어가는 짧은 경로 (python main.py demo)
        stage_order = config.DEMO_ORDER
        start = stage_order[0]
    elif start == 'bossdemo':                       # 보스 데모: 짧은 404(어둠) → 가로채기 → 3페이즈 보스 (python main.py bossdemo)
        stage_order = config.BOSS_DEMO_ORDER
        start = stage_order[0]
    elif start in config.STAGE_ORDER or start == 'home':
        stage_order = config.STAGE_ORDER
    boss_phase0[0] = config.BOSS_DEMO_PHASE if stage_order is config.BOSS_DEMO_ORDER else 1
    if start == 'home':
        open_home()
    else:
        enter_site(start)
    music[0] = None                                 # 배경음: 다음 프레임에 지금 장소의 층으로
    run_log.clear()                                 # 새 판: 사이트별 기록 비움


def reset_site(site_id):
    # 사이트 하나의 상태를 새로 (몸·데이터·시간은 건드리지 않음)
    global site, frontier, visited, pages, history, next_doc, opening, cleared, messages, clear_timer, clear_spot, lost, lost_timer
    global grinder, final_time, site_time, purge, installer
    grinder, final_time = None, None
    site_time, purge, installer = 0.0, None, None
    goal_reveal[0] = None
    paused[0] = False
    chew_jolt[0] = 0.0
    site = load_site(site_id)
    if 'kind_words' in site:                        # 튜토리얼: {이름}·{능력} 같은 자리를 지금 크롤러의 글로
        words = site['kind_words'][crawler_kind]

        def fill(s):
            for k, v in words.items():
                s = s.replace('{%s}' % k, v)
            return s
        site['docs'] = {t: rewrite(d, fill) for t, d in site['docs'].items()}
    frontier, visited, pages, history, next_doc, opening = [], [], {}, [], None, None
    cleared, messages, clear_timer, clear_spot = False, [], 0.0, None
    lost, lost_timer = False, 0.0
    frozen[0] = False
    home_deco[0] = None                             # 홈 꾸밈은 홈에서만 (open_home이 만듦)


def enter_site(site_id):
    # 사이트에 들어간다: 목표를 새로 뽑고, 들어오는 순간의 몸·데이터를 체크포인트로 (죽으면 여기서 다시)
    global goal, checkpoint
    reset_site(site_id)
    goal = pick_goal(site)                          # 시작에서 min_hops단계 이상 떨어진 후보 중 하나
    goal_reveal[0] = 0.0 if goal['page'] else None  # 목표가 가운데 크게 떴다가 띠로 (S10-7c)
    checkpoint = {'body': copy.deepcopy(body), 'data': data_count, 'stored': list(ingest.stored),
                  'legs': len(body.all_legs()) if body is not None else None}   # 다리 수 (새 판 첫 사이트는 몸이 아직 없음)
    open_doc(site['start'])                         # 시작 문서 맨 위에서 출발


def restart_site():
    # 다시 크롤링: 이 사이트에 들어올 때의 몸·데이터로 처음부터 (시간은 계속 흐름)
    global body, data_count, ingest
    body = copy.deepcopy(checkpoint['body'])        # None이면 시작 몸
    data_count = checkpoint['data']
    ingest = Ingest()
    ingest.stored = list(checkpoint['stored'])
    enter_site(site['id'])
    boss = boss_here()
    if boss is not None and boss.intro is not None:
        boss.intro_speed = config.INTRO_RETRY_SPEED   # 보스 다시 하기: 등장 연출을 빠르게


def next_site():
    # 다음 사이트로: 몸·데이터를 그대로 가지고 (이번 판의 사이트 순서). 다리만 잘린 마디에는 다리가 다시 자람 (S19)
    order = stage_order
    healed = body.heal_legs() if body is not None else 0
    enter_site(order[order.index(site['id']) + 1])     # (체크포인트는 다시 자란 몸으로)
    if healed:
        head = body.segs[0]
        messages.append([head.x, head.y + 30, '다리 회복 +%d' % healed, 0.0])
        sound.play('grow')


def open_home():
    # crawl://home — 게임의 시작 페이지 (S19 새 디자인): 버튼 상자 대신 먹을 수 있는 페이지 한 장.
    # 글 속 파란 링크('크롤링을 시작한다'·'새 크롤러를 설치한다'·'잠든다')를 밟아 먹고 그 껍데기를 갉으면 그 일을 한다
    global goal
    reset_site('home')
    goal = {'page': None, 'keyword': '-', 'hops': 0}
    goal_reveal[0] = None
    doc = site['docs']['home']
    # 홈 문장 (글: data/texts/home.json — 문장 속 [[@할 일|보일 글]] 링크가 메뉴)
    lines = texts.get('home', 'menu', ['배가 고프다면 [[@start|크롤링을 시작한다]].', '처음이라면 [[@tutorial|기어가는 법부터 배운다]].',
                                       '몸을 바꾸고 싶다면 [[@install|새 크롤러를 설치한다]].', '[[@codex|지금까지 마주친 것들을 펼쳐 본다]].'])
    mode_line = (texts.get('home', 'mode_to_light', '눈이 침침하다면 [[@mode|화면을 하얗게 바꾼다]] (쉬움).') if not theme.light() else
                 texts.get('home', 'mode_to_dark', '익숙해졌다면 [[@mode|화면을 어둡게 되돌린다]] (점수 +%d%%).') % round(config.DARK_BONUS * 100))
    doc['lines'] = list(lines) + [mode_line, texts.get('home', 'quit', '지쳤다면 [[@quit|잠든다]].')]
    doc['hint'] = texts.get('home', 'hint', '파란 글자를 밟아 먹고, 먹은 껍데기 위에 잠시 서서 갉으면 그곳으로 떨어진다')
    best = save.data['best']
    doc['best'] = ('최고 기록 %s점 · %s등급 · %s · %d:%02d' % ('{:,}'.format(best['score']), best.get('grade', '-'),
                   config.KIND_INFO[best['kind']]['name'], best['time'] // 60, best['time'] % 60)) if best else ''
    open_doc('home')
    sites = []
    for sid in stage_order:                                  # 오른쪽 창 더미: 이번 판에 지나갈 사이트의 첫 페이지
        s = load_site(sid)
        d = s['docs'][s['start']]
        sites.append((s['name'], s['url'] + s['start'], Page(d, set(s['docs']), LAYOUTS[d.get('layout', s['layout'])])))
    home_deco[0] = (HomeTitle(page.height), SiteStack(sites, page.height))


def open_codex():
    # crawl://codex — 도감 (S19): 마주친 적의 목차 · 항목 · 관찰 문서를 지금 저장 기록으로 새로 만든다
    global goal
    reset_site('codex')
    goal = {'page': None, 'keyword': '-', 'hops': 0}
    goal_reveal[0] = None
    docs, setups = codex.build(save.seen)
    site['docs'] = docs
    site['pages'] = setups                          # 관찰 문서: 그 적만 배치
    open_doc(codex.INDEX)


def note_seen():
    # 화면에 나타난 적을 도감에 적음 (처음이면 '도감에 기록' 알림)
    found = [codex.SEEN.get(type(e).__name__) for e in page.enemies if e.active(camera)]
    if purge is not None or installer is not None:
        found.append('purge')
    top = camera.y + config.SCREEN_H
    if any(camera.y <= y <= top for x, y, w, h, bid in page.baits):
        found.append('bait' if page.style.BAIT_PREFIX else 'phish')   # 뉴스 낚시 링크 / 메일 피싱 링크
    for entry in found:
        if entry and save.see(entry):
            head = body.segs[0]
            messages.append([head.x, head.y + 44, '도감에 기록: ' + codex.load()['entries'][entry]['name'], 0.0])


def show_page(new_page):
    # 페이지를 화면에 띄우고 그 페이지 맨 위에 크롤러를 세운다 (문서·crawl:// 페이지 공통)
    global page, camera, body, target_x, target_y, fade, charge, footprints
    if isinstance(new_page, CrawlPage):
        goal_reveal[0] = None                       # 사이트를 떠남: 목표 등장 연출도 끝
    charge = {'key': None, 'fill': 0.0, 'tick': 0.0}
    chew_ready[0] = None                            # 새 문서는 다시 링크를 먹어야 갉을 수 있음
    leak.bits.clear()
    footprints = []                                 # 발자국은 문서마다 새로
    page = new_page
    camera = Camera(page.height)                    # 페이지 맨 위에서 시작
    feed.update({'k': 0, 't': 0.0, 'move': None, 'cut': 0.0})   # 쇼츠 화면이면 첫 카드부터
    hook[0] = None                                  # 문서를 옮기면 낚싯줄은 풀림
    dark = page.darkness if not isinstance(page, CrawlPage) else False
    darkness.enter(dark if isinstance(dark, str) else 'feet')   # 어둠 종류 (발 주변 / 꺼져 가는 빛)
    target_x, target_y = mouse_world()
    if body is None:
        body = make_body(*page.spawn())             # 새 판: 시작 몸 (이번 판의 크롤러 종류로)
    else:
        body.place(*page.spawn())                   # 문서 이동: 같은 몸을 맨 위에 다시 세움 (자란 마디·잃은 다리 유지)
    body.on_land = on_land                          # 착지 이벤트 연결
    body.safe = (site is not None and site['id'] == 'codex' and not isinstance(new_page, CrawlPage)) or dev_god[0]   # 도감 관찰·디버그 무적: 안 맞음
    if not isinstance(new_page, CrawlPage):
        body.iframe = max(body.iframe, config.ARRIVE_IFRAME)   # 새 문서에 들어오면 잠깐 무적 (들어오자마자 맞지 않게)
    fade = config.PAGE_FADE_TIME


def open_doc(title):
    # 사이트 문서를 연다. 처음 여는 문서면 Page를 만들어 보관
    if title not in pages:
        doc = site['docs'][title]
        if title == goal['page']:
            doc = mark_goal(doc, goal['keyword'], goal.get('slot'))   # 목표 문서: 키워드 자리 중 하나를 금색 키워드로 (데모는 정해 둔 자리)
        layout = LAYOUTS[doc.get('layout', site['layout'])]   # 문서에 layout이 있으면 그 모양 (404: 지나온 사이트들의 잔해)
        titles = set(site['docs']) | set(site.get('actions', [])) | set(doc.get('link_titles', []))   # 홈: '@start' 같은 할 일도 · 도감 관찰: 그 사이트 문서도 파랗게
        pages[title] = Page(doc, titles, layout)  # 링크 색은 사이트의 문서 제목으로, 모양은 사이트(또는 문서) layout으로
        if warm_canvas[0] is None:
            warm_canvas[0] = new_canvas()
        pages[title].quota = doc.get('quota')      # 문서마다 먹어야 할 수 (없으면 사이트의 page_quota)
        pages[title].prewarm(warm_canvas[0])         # 그림·글자를 미리 (처음 화면에 나올 때 멈칫하지 않게)
        setup = site['pages'].get(title, {})
        counts = setup.get('enemies', {})           # 이 문서의 적 종류별 개수
        if title == site['start'] and site.get('safe_start', True):   # 사이트 첫 문서에는 적이 없다 (숨 돌리기) — 보너스(타임딜)만 남김 (데모는 끌 수 있음)
            counts = {k: n for k, n in counts.items() if k in config.START_SAFE_KINDS}
            setup = {}
        pages[title].enemies = place_enemies(pages[title], counts)
        for e in pages[title].enemies:
            if isinstance(e, VaccineCore):
                e.phase = boss_phase0[0]              # 보스 데모: 3페이즈부터
        pages[title].enemies += place_walls(pages[title], setup.get('protect', 0))   # 보호된 문단
        for beam in setup.get('beams', []):         # 새로 고침 띠 (주기·어긋남은 문서 설정)
            pages[title].enemies.append(RefreshBand(beam.get('period', config.BAND_PERIOD), beam.get('offset', 0.0)))
        # 다리 파츠: 보호된 문단을 정한 뒤 그 위는 피해서 무작위로 (보호된 문단 위에선 디디면 다리가 잘려 못 먹음)
        walls = [e.rect() for e in pages[title].enemies if isinstance(e, ProtectedBlock)]
        parts = site['pages'].get(title, {}).get('parts', {})   # 이 문서의 파츠 종류별 개수 (사이트 JSON)
        pages[title].parts = place_parts(pages[title], parts, walls)   # 위치는 무작위 (처음 열 때 한 번)
    if title not in visited:
        visited.append(title)                       # 방문 수 (HUD 방문 k/K)
    if title in frontier:
        frontier.remove(title)                      # 갔으니 방문 대기열에서 뺀다
    for enemy in pages[title].enemies:
        if isinstance(enemy, RefreshBand):
            enemy.reset()                           # 띠는 들어올 때마다 처음부터 (경고 없이 오지 않게)
    show_page(pages[title])
    boss = boss_here()
    if boss is not None and boss.hidden:
        boss.come_back()                              # 추격을 마치고 돌아옴: 코어가 다시 조립됨
        history.clear()
        healed = body.heal_legs()                     # 어둠 추격을 통과한 보상: 다리만 잘린 마디에 다리가 다시 자람 (S19)
        if healed:
            head = body.segs[0]
            messages.append([head.x, head.y + 30, '다리 회복 +%d' % healed, 0.0])
            sound.play('grow')
    if page.trail and history and history[-1] == site['start']:
        history.clear()                               # 추격 첫 페이지: '뒤로'로 아레나에 돌아가지 못하게
    if purge is not None:
        purge.enter(*page.spawn())                  # 완전 백신은 몇 초 뒤 같은 자리로 따라 들어옴
    if installer is not None:
        installer.place(camera)                     # 설치 창은 새 화면 구석에 다시 뜸 (게이지는 이어서)


def is_last_site():
    order = stage_order
    return site['id'] not in order or order.index(site['id']) == len(order) - 1


def open_transfer():
    # crawl://transfer — 파일 복사 창처럼 '다음 장소로 이동 중'. 크롤러는 그 위를 걸어 다니고, 막대가 다 차면 다음 사이트로
    order = stage_order
    nxt = load_site(order[order.index(site['id']) + 1])
    info = {'from': 'crawl:/' + site['url'], 'to': 'crawl:/' + nxt['url'], 'items': data_count, 'names': list(visited),
            'time': site.get('transfer_time', config.TRANSFER_TIME),   # 데모 사이트는 짧게
            'unlocks': [config.KIND_INFO[k]['name'] for k in site_unlocks],   # 이 사이트를 넘겨 새로 해금된 크롤러
            'hijack': nxt.get('hijack', False)}       # 다음이 보스: 전송이 중간에 멈추고 오류 창 → 빨간 화면 전환
    show_page(CrawlPage('transfer', [], [], 'transfer', info))


def open_final():
    # crawl://final (S10-7d) — 마지막 사이트까지 깸: 화면 위쪽에 나타난 크롤러를 플레이어가 아래쪽 깔때기 입구로 몰면
    # 짓눌리며 빨려 들어가고 데이터가 주둥이로 주르륵 흘러나온다. 다 짜내야 시간이 멈추고 최종 점수. 그 뒤 새 크롤러가 나와 칸을 밟음
    global grinder, final_time
    par_total = sum(load_site(s)['par_time'] for s in stage_order)
    grinder = Grinder(data_count, par_total, run_log, any(r['id'] == 'core' for r in run_log), len(stage_order))
    final_time = None
    final = CrawlPage('final', [('ALL SITES CRAWLED', 34, config.COLOR_GOLD, True)], [])
    final.slot_y = config.FINAL_SLOT_Y                # 칸은 깔때기 위에 (다 짜낸 뒤 생김)
    show_page(final)


def update_purge(dt):
    # 사이트에 머문 시간이 par_time − PURGE_INSTALL이 되면 화면 구석에 NULL.EXE 설치 창(벽)이 떠서 게이지가 차고,
    # 다 차면(= par_time) 창이 닫히며 그 자리에서 검은 구체가 나와 쫓아옴. 닿으면 다리가 전부 떨어짐 → 끝
    global site_time, purge, installer
    if isinstance(page, CrawlPage) or cleared or lost:
        return
    site_time += dt
    if site.get('no_purge'):
        return                                        # 보스 사이트: 완전 백신 없음 (시간은 기록용으로만 셈)
    head = body.segs[0]
    if purge is None and installer is None and site_time >= site['par_time'] - config.PURGE_INSTALL:
        installer = Installer(camera)
        sound.play('error')                           # NULL.EXE 설치 창: 삑삑
    if installer is not None:
        installer.update(dt)
        if installer.progress() >= 1:
            purge = FullVaccine(*installer.center())  # 설치 끝: 창 자리에서 나옴
            installer = None
    if purge is None:
        return
    purge.update(dt, head)
    if purge.touches(body):
        for leg in list(body.all_legs()):
            body.cut_leg(leg, purge.x, purge.y)       # 격리: 다리가 한꺼번에 떨어져 나감 → check_lost가 죽음 연출
        messages.append([head.x, head.y + 30, '격리됨', 0.0])




def update_final():
    # 깔때기 진행. 다 짜내면 시간을 멈추고, 잠시 뒤 데이터 주스에서 크롤러의 네모 눈이 튀어나와 '처음부터'·'홈' 칸이 생긴다
    global final_time, respawn_t
    if grinder is None or not isinstance(page, CrawlPage) or page.title != 'final':
        return
    grinder.update(game_framework.frame_time, body, target_x, target_y)
    if grinder.state == 'done' and final_time is None:
        final_time = play_time                        # 다 짜냄: 여기서 시간이 멈춤
        respawn_t = config.EYE_POP_DELAY
        total = grinder.total(final_time)
        grade = grinder.grade(final_time)[0]
        sound.play('clear')                           # 최종 점수·등급 쾅
        if not save.dev_unlock[0] and not save.dev_used[0] and stage_order is not config.BOSS_DEMO_ORDER:   # 보스 데모 점수는 기록 안 함
            grinder.best, new = save.record_run(crawler_kind, total, final_time, grade)   # 최고 기록·등급·해금 저장
            grinder.unlocks = list(site_unlocks) + new                # 마지막 사이트(메일)를 넘겨 해금된 것도 함께
    if final_time is not None:
        grinder.stamp_t += game_framework.frame_time   # 등급 도장 연출
    if final_time is not None and respawn_t > 0:
        respawn_t -= game_framework.frame_time
        if respawn_t <= 0:
            grinder.spawn_eye()                       # 눈알이 남아 화면에서 크롤러가 사라진 채 끝나지 않음
            page.slots = [{'label': '처음부터', 'key': 'start', 'action': ('start',), 'enabled': True},
                          {'label': '홈', 'key': 'home', 'action': ('home',), 'enabled': True}]
            page.lines = []                           # 칸이 제목 자리에 오므로 제목은 치움 (점수판은 남음)


def kind_locked(kind):
    return not save.unlocked(kind)


def new_crawler(kind, x, y):
    return {'tri': TriBody, 'orb': OrbBody}.get(kind, Body)(x, y)


def make_preview(kind):
    # 미리보기 크롤러: 미리보기 칸 가운데에서 혼자 움직이는 몸 (착지 이벤트 없음)
    x, y, w, h = page.wizard.preview_rect()
    return new_crawler(kind, x + w / 2, y + h / 2 + 30)


def open_install():
    # crawl://install — 크롤러 설치 마법사 (S13). 옛 몸은 마디째 흩어지고 눈만 남아 버튼 위에 서서 누른다
    # 단계: loading(준비 창) → opening(창이 커짐) → welcome → select → confirm → build → done
    global wiz
    wpage = CrawlPage('install', [], [], 'install', {})
    wpage.wizard = Wizard(wpage.height)
    show_page(wpage)
    head = body.segs[0]
    debris = [[seg.x, seg.y, random.uniform(-160, 160), random.uniform(40, 200), seg.angle, body.seg_size(i), 0.0]
              for i, seg in enumerate(body.segs)]
    body.hide_below = float('inf')                  # 옛 몸은 안 보임 (흩어지는 조각으로 대신 그림)
    body.eye_out = True
    first = not wiz_seen[0]                          # 준비 창(로딩)은 처음 한 번만, 그 뒤엔 창이 바로 열림
    wiz_seen[0] = True
    wiz = {'sel': config.CRAWLER_KINDS.index(crawler_kind), 'state': 'loading' if first else 'opening', 't': 0.0,
           'old_body': body,
           'eye': Eye(head.x, head.y, splash=False), 'debris': debris, 'preview': None, 'pt': 0.0, 'new': None,
           'fly': None, 'log': []}
    wizard_info()


def wizard_go(state):
    # 단계 바꾸기 + 그 단계의 칸(버튼·목록 줄)
    wiz['state'], wiz['t'] = state, 0.0
    kind = config.CRAWLER_KINDS[wiz['sel']]
    if state in ('select', 'confirm') and (wiz['preview'] is None or wiz.get('preview_kind') != kind):
        wiz['preview'], wiz['preview_kind'], wiz['pt'] = make_preview(kind), kind, 0.0
    page.slots = page.wizard.slots(state, wiz['sel'], kind_locked(kind))
    wizard_info()


def wizard_info():
    # 마법사가 그릴 값 (world/wizard.py가 읽음)
    kind = config.CRAWLER_KINDS[wiz['sel']]
    st = wiz['state']
    new = wiz['new']
    status, prog = '', 0.0
    if st == 'build':
        total = new.build_total()
        built = new.built if new.built is not None else total
        status = '%s 설치하는 중... (%d/%d)' % (config.KIND_INFO[kind]['name'], built, total + 1)
        prog = min(1.0, (built + (1 if wiz['fly'] is not None else 0)) / (total + 1))
    legs = len(new_crawler(kind, 0, 0).all_legs())
    segs = 1 if kind == 'orb' else config.BOX_START_SEGS
    page.info = {'kind': kind, 'sel': wiz['sel'], 'state': st, 'locked': kind_locked(kind) and st == 'select',
                 'locked_kinds': [k for k in config.CRAWLER_KINDS if kind_locked(k)], 'unlock': save.unlock_text(kind),
                 'kind_best': dict(save.data.get('kind_best', {})),
                 'progress': prog, 'status': status, 'log': wiz['log'], 'dev': save.dev_unlock[0],
                 'load': min(1.0, wiz['t'] / config.WIZ_LOAD), 'open': min(1.0, wiz['t'] / config.WIZ_OPEN),
                 'parts': '마디 %d · 다리 %d · 눈 1' % (segs, legs)}


def wizard_action(action, rect):
    # 칸(버튼·목록 줄)을 눌렀을 때
    global wiz, body
    what = action[1]
    st = wiz['state']
    if what == 'pick':
        wiz['sel'] = action[2]
        wizard_go('select')
    elif what == 'next':
        wizard_go({'welcome': 'select', 'select': 'confirm'}[st])
    elif what == 'back':
        wizard_go({'select': 'welcome', 'confirm': 'select'}[st])
    elif what == 'install':
        kind = config.CRAWLER_KINDS[wiz['sel']]
        if kind_locked(kind):
            return
        x, y, w, h = page.wizard.preview_rect()
        new = new_crawler(kind, x + w / 2, y + h / 2 + 30)
        new.built, new.eye_out = 0, True              # 처음엔 아무것도 없음 → 조각이 하나씩
        wiz.update({'new': new, 'preview': None, 'kind': kind, 'log': []})
        wizard_go('build')
    elif what == 'cancel':
        body = wiz['old_body']                        # 원래 크롤러로 홈에
        body.hide_below, body.eye_out = None, False
        wiz = None
        start_opening(('home',), rect, config.COLOR_ORANGE)
    elif what == 'finish':
        wiz = None
        start_opening(('home',), rect, config.COLOR_ORANGE)


def wizard_fill():
    # 마법사 버튼이 차오른 정도: 완료 단계의 '마침'은 서 있지 않아도 잠시 뒤 저절로 차오름 (연출용 버튼)
    if wiz is not None and wiz['state'] == 'done':
        return 'finish', max(0.0, min(1.0, (wiz['t'] - config.WIZ_AUTO_FINISH) / config.SLOT_HOLD))
    return exit_fill()


def update_wizard_done(dt):
    # 완료 단계: 새 크롤러를 움직이는 동안 '마침'이 저절로 차고, 다 차면 홈으로
    wiz['t'] += dt
    if wiz['t'] >= config.WIZ_AUTO_FINISH + config.SLOT_HOLD and opening is None:
        wizard_action(('wiz', 'finish'), page.slots[0]['rect'])


def build_part_name(new, k):
    # 설치 기록에 보일 파일 이름 (k번째 조각)
    if isinstance(new, OrbBody):
        return 'body.orb' if k == 0 else 'leg_%02d.ik' % k
    return 'head.seg' if k == 0 else 'segment_%02d.seg + leg x2' % k


def update_wizard(dt):
    # 입장(준비 창 → 창 열림) · 흩어지는 옛 몸 · 눈 · 미리보기 · 설치 진행 (조각이 WIZ_STEP마다, 다 되면 눈이 머리로)
    global body, crawler_kind
    wiz['t'] += dt
    st = wiz['state']
    if st == 'loading' and wiz['t'] >= config.WIZ_LOAD:
        wiz['state'], wiz['t'] = 'opening', 0.0
    elif st == 'opening' and wiz['t'] >= config.WIZ_OPEN:
        wizard_go('welcome')
    for d in wiz['debris']:
        d[6] += dt
        d[0] += d[2] * dt
        d[1] += d[3] * dt
        d[3] -= 500 * dt
        d[4] += 6 * dt
    wiz['debris'] = [d for d in wiz['debris'] if d[6] < config.WIZ_SCATTER]
    eye = wiz['eye']
    if wiz['fly'] is None:
        eye.update(dt, target_x, target_y)
    prev = wiz['preview']
    if prev is not None:
        # 미리보기: 사각형은 원을 그리며 걷고, 삼각형은 좌우로 돌진(가끔 FOLD), 원형은 원을 그리며 구름
        wiz['pt'] += dt
        t = wiz['pt']
        x, y, w, h = page.wizard.preview_rect()
        cx, cy = x + w / 2, y + h / 2
        if isinstance(prev, TriBody):
            if not prev.dashing and prev.stun <= 0 and prev.fold_t is None:
                side = 1 if int(t / 1.2) % 2 == 0 else -1
                prev.order_dash(cx + side * 60, cy + 10 * side)
            if int(t * 10) % 50 == 25 and prev.fold_t is None and prev.fold_cool <= 0:
                prev.start_wave(cx - 50, cy)
            prev.update(cx, cy, dt)
        else:
            prev.update(cx + math.cos(t * 1.3) * 55, cy + math.sin(t * 1.3) * 55, dt)
    if wiz['state'] == 'build':
        new = wiz['new']
        total = new.build_total()
        want = min(total, 1 + int(wiz['t'] / config.WIZ_STEP))
        while new.built < want:                      # 조각 하나 톡: 생긴 자리가 납작했다 펴지고 먼지, 기록에 한 줄
            seg = new.segs[min(new.built, len(new.segs) - 1)]
            wiz['log'].append('복사 %s ... 완료' % build_part_name(new, new.built))
            new.built += 1
            seg.squash = config.GROW_POP
            new.effects.add_puff(seg.x, seg.y)
        if new.built >= total and wiz['fly'] is None and wiz['t'] >= total * config.WIZ_STEP + 0.2:
            wiz['fly'] = 0.0
            wiz['fly_from'] = (eye.x, eye.y)
            wiz['log'].append('설치 eye.core ...')
        if wiz['fly'] is not None:                   # 화룡점정: 눈이 머리로 포물선을 그리며 뛰어올라 박힘
            wiz['fly'] += dt
            u = min(1.0, wiz['fly'] / config.WIZ_EYE_FLY)
            head = new.segs[0]
            fx, fy = wiz['fly_from']
            eye.x, eye.y = fx + (head.x - fx) * u, fy + (head.y - fy) * u
            eye.z = 90 * math.sin(math.pi * u)
            eye.vz = 0.0
            if u >= 1:
                new.built, new.eye_out = None, False
                new.digest()                          # 눈이 박히는 순간 몸 전체에 빛이 흐름
                new.height_v -= config.WAVE_LAND_KICK * 2
                new.on_land = on_land
                body = new
                crawler_kind = wiz['kind']
                save.set_kind(crawler_kind)           # 다음에 켜면 이 크롤러로
                wiz['fly'] = None
                wiz['log'].append('설치 완료')
                wizard_go('done')
                return
    wizard_info()


def draw_wizard():
    # 마법사 페이지 위에: 흩어지는 옛 몸 조각, 미리보기 크롤러, 만들어지는 새 몸, 눈
    for x, y, vx, vy, angle, size, age in wiz['debris']:
        k = 1 - age / config.WIZ_SCATTER
        fill_rect_rotated(x, y - camera.y, size * k, size * k, angle, config.COLOR_BODY_LIGHT, 0.8 * k)
    if wiz['preview'] is not None and wiz['state'] in ('select', 'confirm') and not page.info.get('locked'):
        wiz['preview'].draw(camera)
    if wiz['state'] == 'build':
        wiz['new'].draw(camera)
    if wiz['state'] != 'done':
        wiz['eye'].draw(camera)


def open_lost():
    # 결과 페이지 crawl://lost — 크롤러는 시작 몸으로 다시 나타나 '다시 크롤링' 칸을 밟는다 (사라지지 않음)
    global body
    lines = [('예외', 'LegNotFound: 남은 다리 0개', config.COLOR_RED),
             ('상태', 'CRAWL.EXE가 응답하지 않아 종료되었습니다', config.WIKI_TEXT),
             ('위치', site['url'] + lost_doc, config.WIKI_TEXT),
             ('시간', '%d:%02d' % (play_time // 60, play_time % 60), config.WIKI_TEXT),
             ('데이터', '%d개 유실' % data_count, config.COLOR_SKY),
             ('경로', ' → '.join(visited), config.HUD_LABEL)]
    slots = [{'label': '다시 크롤링', 'key': 'restart', 'action': ('restart',), 'enabled': True},
             {'label': '홈', 'key': 'home', 'action': ('home',), 'enabled': True}]
    body = None                                     # 시작 몸으로 다시 나타남
    frozen[0] = False                               # '응답 없음' 풀림
    show_page(CrawlPage('lost', lines, slots, 'report'))
    global fade
    fade = 0.0                                      # 찢어진 화면 뒤 곧바로 (밝아지는 연출 없이)


def exit_need():
    # 출구가 열리려면 이 문서에서 더 먹어야 할 링크 수 (문서의 링크가 page_quota보다 적으면 전부)
    need = getattr(page, 'quota', None)
    quota = min(site['page_quota'] if need is None else need, len(page.groups))
    return max(0, quota - page.eaten_count())


def exit_choices():
    # 다음 문서 상자의 칸들 [(글, 문서, 뒤로인지)]: 방문 대기열(먹은 순서) + 뒤로(지나온 문서가 있으면)
    n = config.EXIT_ROWS * config.EXIT_COLS
    choices = [('→ ' + t, t, False) for t in frontier[:n - 1]]
    if history:
        choices.append(('← 뒤로: ' + history[-1], history[-1], True))
    return choices


PAUSE_SLOTS = [('resume', '계속'), ('restart', '다시 크롤링'), ('home', '홈')]


def can_pause():
    # 지금 일시정지를 쓸 수 있는지 — 사이트 문서에서만 (홈·도감·crawl:// 페이지·창이 열리는 중·탈출·죽음엔 없음)
    return paused[0] or not (isinstance(page, CrawlPage) or opening is not None or lost or cleared or frozen[0]
                             or site['id'] in ('home', 'codex'))


def toggle_pause():
    # ESC (S10-8): 사이트 문서에서만. 머리에서 네모 눈이 톡 빠져나와 칸을 고르고, 몸은 멈춘 자리에 그대로. 다시 누르면 계속
    global pause_eye, charge
    if paused[0]:
        resume_play()
        return
    if not can_pause():
        return                                        # (홈 페이지에선 일시정지 없음)
    paused[0] = True
    head = body.segs[0]
    pause_eye = Eye(head.x, head.y, splash=False)
    body.eye_out = True
    charge = {'key': None, 'fill': 0.0, 'tick': 0.0}


def resume_play():
    # 일시정지 끝: 눈이 머리로 돌아감
    global pause_eye, charge
    paused[0] = False
    pause_eye = None
    body.eye_out = False
    charge = {'key': None, 'fill': 0.0, 'tick': 0.0}


def pause_rects():
    # 일시정지 칸 위치 (월드) — 화면 가운데 한 줄 (카메라가 멈춰 있으므로 화면에 고정)
    w, h, gap = config.CRAWL_SLOT_W, config.CRAWL_SLOT_H, config.CRAWL_SLOT_GAP
    n = len(PAUSE_SLOTS)
    x0 = (config.SCREEN_W - (n * w + (n - 1) * gap)) / 2
    y = camera.y + (config.SCREEN_H - config.HUD_BAR_H) / 2 - h - 20
    return [(x0 + i * (w + gap), y, w, h) for i in range(n)]


def slot_list():
    # 지금 페이지에서 밟을 수 있는 칸들 → ([(구분 이름, 할 일, 열렸는지)], [칸 위치]) — crawl:// 페이지의 메뉴 칸
    if paused[0]:
        return [(key, (key,), True) for key, label in PAUSE_SLOTS], pause_rects()
    if isinstance(page, CrawlPage):
        return [(s['key'], s['action'], s['enabled']) for s in page.slots], page.slot_rects()
    return [], []


def chew_spots():
    # 갉을 수 있는 곳 [(구분 이름, 상자 (x, y, w, h), 할 일, 보일 글)]: 이 문서에서 링크를 page_quota개 먹으면
    # 먹은 링크 껍데기마다 그 링크의 문서로 가는 구멍 자리가 된다. 지나온 문서가 있으면 왼쪽 위에 '← 뒤로' 껍데기
    if isinstance(page, CrawlPage) or exit_need() > 0 or chew_ready[0] is None or play_time < chew_ready[0]:
        return []                                    # 아직 덜 먹었거나, 다 먹은 직후의 텀 (먹자마자 떠나지 않게)
    if robot_check() is not None or paused[0]:
        return []                                    # 로봇 확인 중·일시정지 중엔 갉을 수 없음
    boxes = {}
    for x, y, w, h, text, target, lid in page.links:
        group = page.groups[lid]
        if target not in site['docs'] and not target.startswith('@'):
            continue                                 # 갈 문서가 없음 (도감 관찰 문서의 원래 사이트 링크)
        if group['eaten'] and group['age'] >= config.CHEW_FRESH and target != page.title:   # 막 먹은 링크는 아직
            if lid in boxes:                         # 여러 조각 링크: 상자를 합침
                bx, by, bw, bh, t, tg = boxes[lid]
                x2, y2 = max(bx + bw, x + w), max(by + bh, y + h)
                bx, by = min(bx, x), min(by, y)
                boxes[lid] = (bx, by, x2 - bx, y2 - by, t + ' ' + text, tg)
            else:
                boxes[lid] = (x, y, w, h, text, target)
    spots = [(lid, (x, y, w, h), (target[1:],) if target.startswith('@') else ('doc', target, False), text)   # 홈: '@start' → 할 일
             for lid, (x, y, w, h, text, target) in boxes.items()]
    if history:
        bx, from_top, bw, bh = config.BACK_SPOT
        spots.append(('back', (bx, page.height - from_top, bw, bh), ('doc', history[-1], True), '← 뒤로: ' + history[-1]))
    return spots


def finish():
    global body, camera, page, site
    body = None
    camera = None
    page = None
    site = None


def handle_events():
    global mouse_x, mouse_y, left_down
    for event in get_events():
        if event.type == SDL_QUIT:
            game_framework.quit()
        elif event.type == SDL_KEYDOWN and event.key == SDLK_F3:
            dev_menu.toggle()                         # 디버그 메뉴 (개발용)
        elif dev_menu.is_open() and event.type in (SDL_MOUSEBUTTONDOWN, SDL_FINGERDOWN, SDL_FINGERUP, SDL_MOUSEMOTION):
            if event.type == SDL_MOUSEMOTION:
                mouse_x, mouse_y = event.x, config.SCREEN_H - 1 - event.y
            elif event.type == SDL_FINGERUP:
                touch.up(event.finger)
            else:
                if event.type == SDL_FINGERDOWN:
                    touch.down(event.finger, event.x, config.SCREEN_H - 1 - event.y, crawler_kind, True, False)
                action = dev_menu.click(event.x, config.SCREEN_H - 1 - event.y, dev_ctx())
                if action is not None:
                    dev_do(action)
        elif event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
            toggle_pause()                             # 일시정지 (종료는 홈의 '종료' 칸 또는 창 닫기)
        elif event.type == SDL_KEYDOWN and event.key == SDLK_m:
            sound.toggle_mute()                       # M: 소리 켜기·끄기
        elif event.type == SDL_KEYDOWN and event.key == SDLK_F1:
            debug_view.toggle()
        elif event.type == SDL_KEYDOWN and event.key == SDLK_F12:
            if (isinstance(page, CrawlPage) and page.title == 'install') or (site and site['id'] == 'home'):
                save.dev_unlock[0] = not save.dev_unlock[0]   # 개발자 임시 전체 해금 (저장 안 함)
                if wiz is not None:
                    wizard_info()
        elif event.type == SDL_KEYDOWN and event.key == SDLK_F2:
            toggle_hazard(*mouse_world())   # 시험용 위험 지점 만들기/지우기 (S08) — 누른 순간의 커서 자리
        elif event.type in (SDL_FINGERDOWN, SDL_FINGERUP, SDL_FINGERMOTION) and getattr(event, 'finger', None) is not None:
            touch_event(event)                        # 웹 터치 조작 (ui/touch.py)
        elif event.type == SDL_MOUSEMOTION:
            # 마우스 이벤트 y는 위가 0 → 아래가 0인 pico2d 좌표로 뒤집는다
            mouse_x = event.x
            mouse_y = config.SCREEN_H - 1 - event.y
            touch.on[0] = False                       # 마우스를 쓰면 터치 조작은 숨김
        elif event.type == SDL_MOUSEBUTTONDOWN and event.button == SDL_BUTTON_LEFT and isinstance(body, TriBody):
            if not paused[0] and wiz is None:
                body.order_dash(*mouse_world())   # △ 좌클릭: 클릭 지점까지 직진 돌진 (일시정지·설치 마법사 중엔 눈만 움직임)
        elif event.type == SDL_MOUSEBUTTONDOWN and event.button == SDL_BUTTON_LEFT:
            left_down = True
        elif event.type == SDL_MOUSEBUTTONUP and event.button == SDL_BUTTON_LEFT:
            left_down = False
        elif event.type == SDL_MOUSEBUTTONDOWN and event.button == SDL_BUTTON_RIGHT:
            dash(target_x, target_y)


def dash(tx, ty):
    # 우클릭 능력 (□ WAVE · △ FOLD · ○ BALL) — (tx, ty) 쪽으로
    if body.start_wave(tx, ty):                       # 재사용 대기 중이면 무시
        sound.play('jump')                            # 휙
        footprints.append(None)                       # 뛰면 발자국이 끊긴다 (되돌리기 봇이 길을 잃음)


def touch_event(event):
    # 손가락 하나의 닿음·움직임·뗌 → 조이스틱·버튼 (ui/touch.py가 판단, 여기선 그 결과를 게임 동작으로)
    global mouse_x, mouse_y, left_down
    x, y = event.x, config.SCREEN_H - 1 - event.y     # 위가 0 → 화면 좌표(y 위로)
    eye = eye_picking()
    if not eye:
        touch.tap[0] = None
    if event.type == SDL_FINGERDOWN:
        go_fullscreen()                               # 폰: 전체 화면 리스너 (처음 한 번)
        what = touch.down(event.finger, x, y, crawler_kind, eye, can_pause())
    elif event.type == SDL_FINGERMOTION:
        what = touch.move(event.finger, x, y, crawler_kind)
    else:
        touch.up(event.finger)
        what = None
    if what == 'pause':
        toggle_pause()
    elif what == 'dash' and not paused[0] and wiz is None:
        hx, hy = body.segs[0].x, body.segs[0].y
        vx, vy = touch.vector()
        if vx == 0 and vy == 0:                        # 조이스틱을 안 밀었으면 머리가 향한 쪽으로
            a = body.segs[0].angle
            vx, vy = math.cos(a), math.sin(a)
        if isinstance(body, TriBody):
            dash(*mouse_world())                       # △: 조준점 쪽으로 FOLD
        else:
            dash(hx + vx * config.TOUCH_REACH, hy + vy * config.TOUCH_REACH)
    elif isinstance(what, tuple):                      # △: 톡 = 그 자리로 돌진, 끌기 = 조준점만
        mouse_x, mouse_y = what[1], what[2]
        if what[0] == 'tap' and not paused[0] and wiz is None:
            body.order_dash(*mouse_world())
    left_down = touch.running()                        # [달리기]를 누르는 동안 질주


def dev_ctx():
    # 디버그 메뉴에 줄 지금 상태
    from world.enemies import KINDS
    names = codex.load()['entries']
    return {'sites': [(sid, load_site(sid)['name']) for sid in config.STAGE_ORDER],
            'docs': list(site['docs']) if site is not None else [],
            'enemies': [(k, names[k]['name'] if k in names else k) for k in KINDS if k != 'core'],
            'god': dev_god[0], 'boss': boss_here() is not None}


def dev_do(action):
    # 디버그 메뉴 버튼의 할 일. 한 번이라도 쓰면 이번 실행 동안 기록·해금 저장 안 함
    global body, crawler_kind, data_count, cleared, clear_timer, clear_spot
    kind = action[0]
    if kind == 'close':
        dev_menu.toggle(False)
        return
    save.dev_used[0] = True
    msg = ''
    go = kind in ('home', 'codex', 'site', 'bossdemo', 'doc', 'goal_doc', 'clear')   # 화면이 바뀌는 것 → 메뉴 닫음
    if kind == 'home':
        open_home()
    elif kind == 'codex':
        open_codex()
    elif kind == 'bossdemo':
        init('bossdemo')
    elif kind == 'site':
        if action[1] == 'tutorial':
            init('tutorial')
        else:
            enter_site(action[1])                     # 지금 몸·데이터 그대로 그 사이트 입구로
    elif kind == 'doc' and not isinstance(page, CrawlPage):
        go_to(action[1], False)
    elif kind == 'goal_doc' and goal['page'] and not isinstance(page, CrawlPage):
        go_to(goal['page'], False)
    elif kind == 'clear' and not isinstance(page, CrawlPage) and page.goals:
        cleared, clear_timer, clear_spot = True, config.CLEAR_DELAY, page.goals[0]
        sound.play('clear')
    elif kind == 'heal':
        msg = '다리 회복 +%d' % body.heal_legs()
    elif kind == 'grow':
        if body.can_grow():
            body.grow(action[1])
            msg = '자람' + (' (' + action[1].upper() + ')' if action[1] else '')
        else:
            msg = '더 못 자람 (최대)'
    elif kind == 'god':
        dev_god[0] = not dev_god[0]
        body.safe = dev_god[0]
        msg = '무적 ' + ('켬' if dev_god[0] else '끔')
    elif kind == 'data':
        data_count += 10
        msg = 'DATA +10'
    elif kind == 'kind':
        head = body.segs[0]
        crawler_kind = action[1]
        body = make_body(head.x, head.y)             # 그 자리에서 새 몸 (시작 크기)
        body.on_land = on_land
        body.safe = dev_god[0]
        msg = config.KIND_INFO[crawler_kind]['name'] + '(으)로'
    elif kind == 'spawn':
        msg = dev_spawn(action[1])
    elif kind in ('phase', 'gold', 'kill'):
        boss = boss_here()
        if boss is None:
            msg = '보스가 없음'
        elif kind == 'phase':
            boss.phase, boss.intro = action[1], None
            msg = '페이즈 %d' % action[1]
        elif kind == 'gold':
            boss.intro = None
            boss.bits = boss.need()
            boss.place_gold()
            msg = '과부하 링크'
        else:
            boss.defeated = True
            boss.start_dying()
            msg = '격파'
    elif kind == 'f1':
        debug_view.toggle()
    if go:
        dev_menu.toggle(False)
    dev_menu.state['msg'] = msg


def dev_spawn(key):
    # 적 하나를 지금 문서에 — 자리를 스스로 고르는 적은 그 규칙대로, 아니면 크롤러 오른쪽 위에
    from world.enemies import KINDS
    if isinstance(page, CrawlPage):
        return '사이트 문서에서만'
    cls = KINDS[key]
    try:
        if hasattr(cls, 'place'):
            enemy = cls.place(page, page.enemies)
        else:
            head = body.segs[0]
            enemy = cls(min(config.SCREEN_W - 80, head.x + 180), head.y + 80)
    except Exception:
        enemy = None
    if enemy is None:
        return '이 페이지에선 못 놓음'
    page.enemies.append(enemy)
    return '소환: ' + key


def eye_picking():
    # 눈알로 칸을 고르는 중인지 (일시정지 · 설치 마법사 · 깔때기 뒤)
    return paused[0] or wiz is not None or (grinder is not None and getattr(grinder, 'eye', None) is not None)


def in_view(x, y):
    # 조준점을 화면(보이는 창) 안으로 — 조이스틱은 '크롤러 앞'이 목표라 가장자리에서 화면 밖으로 나가지 않게.
    # 아래·위로 가면 카메라가 따라가며 보이는 창이 옮겨 가므로 계속 내려갈 수는 있음
    m = config.TOUCH_EDGE
    view_h = config.SCREEN_H - config.HUD_BAR_H
    return (max(m, min(config.SCREEN_W - config.SCROLL_W - m, x)),
            max(camera.y + m, min(camera.y + view_h - m, y)))


def aim(ax, ay, eye=False):
    # 조준점(월드). 마우스면 커서가 가리키는 곳. 터치면:
    #   조이스틱을 밀고 있으면 (ax, ay)에서 민 방향·세기만큼 앞 (□·○, 그리고 눈알 고르기에선 △도)
    #   눈알 고르기에서 톡 했으면 그 자리 · △는 톡·끈 자리(커서) · 아무것도 안 하면 제자리
    global mouse_x, mouse_y
    if not touch.on[0]:
        return mouse_world()
    vx, vy = touch.vector()
    if (vx or vy) and (eye or crawler_kind != 'tri'):
        touch.tap[0] = None
        return in_view(ax + vx * config.TOUCH_REACH, ay + vy * config.TOUCH_REACH)
    if eye and touch.tap[0] is not None:
        mouse_x, mouse_y = touch.tap[0]
        return mouse_world()
    if crawler_kind == 'tri':
        return mouse_world()
    return ax, ay


def check_hits():
    # 위험 지점에 닿은 다리를 자르거나(−1) 마디에 닿으면 다리 2개를 잃는다 (PRD 5.4)
    # 한 번 맞으면 멈칫 + 화면 흔들림 + 1초 무적(깜빡임) — 무적 동안·WAVE 공중 마디는 안 맞음
    global hit_stop, shake
    # 위험한 것: 원 (x, y, r) — F2 위험 지점·되돌리기 봇 / 사각형 (x, y, w, h) — 새로 고침 띠
    dangers = [('circle', (x, y, r), None) for x, y, r in page.hazards]
    for e in page.enemies:
        if isinstance(e, RevertBot):
            dangers.append(('circle', (e.x, e.y, config.REVERT_R), e))
        elif isinstance(e, (RefreshBand, ProtectedBlock)) and e.rect(camera) is not None:
            dangers.append(('rect', e.rect(camera), e))
        elif isinstance(e, AdSpawner):
            dangers += [('rect', ad.rect(), ad) for ad in e.slamming()]   # 광고가 떨어지는 순간만 맞음
        elif isinstance(e, StarThrower):
            dangers += [('circle', (s.x, s.y, config.STAR_R), s) for s in e.shots]   # 날아오는 화난 별
        elif isinstance(e, CartRush):
            dangers += [('rect', c.rect(), c) for c in e.rolling()]     # 굴러오는 카트
        elif isinstance(e, Captcha):
            dangers += [('circle', (*v.tip(), config.VAC_TIP_R), v) for v in e.stabbing()]   # 찌르러 오는 백신 바늘
        elif isinstance(e, AdBar):
            dangers += [('rect', b.rect(), b) for b in e.slamming()]     # 광고 바가 생기는 순간만 맞음
        elif isinstance(e, MiniPlayer):
            dangers += [('rect', w.rect(camera), w) for w in e.flying()]   # 떠다니는 미니 플레이어 창
        elif isinstance(e, DoubleTap):
            dangers += [('circle', (h.x, h.y, config.LIKE_R), h) for h in e.popping()]   # 펑 하는 하트
        elif isinstance(e, SpamSwarm):
            dangers += [('circle', (x, y, r), t) for x, y, r, t in e.hits()]   # 쫓아오는 봉투 행렬
        elif isinstance(e, BossEye):
            dangers += [('circle', (x, y, r), s) for x, y, r, s in e.hits()]   # 추격 페이지 보스 눈의 탄
        elif isinstance(e, VaccineCore):
            dangers += [('circle', (x, y, r), s) for x, y, r, s in e.hits()]   # 격리 탄 · 빔 · 격리 구역
            dangers += [('circle', (*v.tip(), config.VAC_TIP_R), v) for v in e.stabbing()]   # 소환한 백신 바늘
        elif isinstance(e, AttachBomb) and e.ring() is not None:
            dangers.append(('ring', e.ring(), e))     # 퍼지는 충격파 고리
        elif isinstance(e, SubscribeButton) and e.slamming():
            dangers.append(('circle', (e.x, e.y, config.SUB_R), e))     # 내려찍는 구독 단추
    for shape, d, enemy in dangers:
        if shape == 'circle':
            hit_seg = lambda seg, r_seg, d=d: circle_circle(d[0], d[1], d[2], seg.x, seg.y, r_seg)
            hit_leg = lambda leg, d=d: leg_hit(leg, *d)
            cx, cy = d[0], d[1]                             # 잘린 다리가 튕겨 나갈 기준
        elif shape == 'ring':
            # 고리 (x, y, 반지름 r, 두께 b): 가운데까지 거리가 r ± b/2 안이면 닿음 (마디는 마디 반지름만큼 더)
            ring_d = lambda px, py, d=d: abs(math.hypot(px - d[0], py - d[1]) - d[2])
            hit_seg = lambda seg, r_seg, d=d: ring_d(seg.x, seg.y) <= d[3] / 2 + r_seg
            hit_leg = lambda leg, d=d: ring_d(leg.knee_x, leg.knee_y) <= d[3] / 2 or ring_d(leg.foot_x, leg.foot_y) <= d[3] / 2
            cx, cy = d[0], d[1]                             # 고리 가운데에서 바깥으로 튕김
        else:
            hit_seg = lambda seg, r_seg, d=d: circle_rect(seg.x, seg.y, r_seg, *d)
            hit_leg = lambda leg, d=d: leg_hit_rect(leg, *d)
            cx, cy = None, d[1] + d[3] / 2                  # 띠: 위아래 방향으로 튕김
        for i, seg in enumerate(body.segs):
            if not body.hit_ok(i):
                continue
            fx = seg.x if cx is None else cx
            if hit_seg(seg, body.seg_size(i) / 2):
                body.lose_legs(config.BODY_HIT_LEGS, fx, cy)  # 몸통 피격: 꼬리 쪽 다리부터 2개
                seg.flash = config.HIT_FLASH                # 맞은 마디가 번쩍
            else:
                legs = [leg for leg in seg.legs if hit_leg(leg)]
                if not legs:
                    continue
                body.cut_leg(legs[0], legs[0].knee_x if cx is None else cx, cy)   # 다리 피격: 닿은 다리 하나
            body.iframe = config.HIT_IFRAME
            hit_stop, shake = config.HIT_STOP, config.SHAKE_TIME
            sound.play('hit')
            if isinstance(enemy, RevertBot):
                enemy.react(config.REVERT_HIT_PAUSE)        # 봇: 잘라 낸 뒤 한동안 멈춤
            if isinstance(enemy, ProtectedBlock):
                body.knock(*enemy.push_dir(seg.x, seg.y))   # 보호된 문단: 바깥쪽으로 튕겨 나감
            if isinstance(enemy, (StarShot, Shot)):
                enemy.dead = True                           # 맞힌 별·격리 탄은 사라짐
            if isinstance(enemy, MiniWindow):
                enemy.hit(seg.x, seg.y, camera)             # 미니 플레이어: 크롤러 반대쪽으로 튕겨 나감
            if isinstance(enemy, Cart):
                enemy.grab()                                # 카트에 실려 화면 끝까지 밀려감
            if isinstance(enemy, Vaccine):
                enemy.hit()                                 # 찌른 백신은 멈칫
            return                                          # 한 번에 한 번만 맞음


def mouse_world():
    # 마우스가 가리키는 월드 좌표. 보스 아레나에선 화면이 확대·이동돼 있으니 카메라를 거꾸로 거쳐 구한다
    boss = boss_here() if not lost else None
    if boss is None:
        return camera.to_world(mouse_x, mouse_y)
    fx, fy, scale, ox, oy = boss.cam_view()
    return camera.to_world(*view_to_texture(mouse_x, mouse_y, fx, fy - camera.y, scale, ox, oy))


def draw_trail():
    # 보스가 지나간 링크: 빨간 점선 밑줄이 깜빡이고 위에 '격리 경로' 꼬리표 + 빛 — 이 링크를 먹고 갉아야 따라감
    if isinstance(page, CrawlPage) or not page.trail:
        return
    blink = 0.5 + 0.5 * math.sin(play_time * 6)
    labeled = set()                                   # 링크가 단어 여러 조각이어도 빛·꼬리표는 첫 조각에 한 번만
    for x, y, w, h, text, target, lid in page.links:
        if target != page.trail:
            continue
        sy = y - camera.y
        for k in range(0, int(w), 10):
            fill_rect(x + k, sy - 4, 6, 2, config.COLOR_RED, 0.5 + 0.5 * blink)
        if lid in labeled:
            continue
        labeled.add(lid)
        blend_add(True)
        fill_circle(x + w / 2, sy + h / 2, 40, (255, 40, 40), 0.12 + 0.1 * blink)
        blend_add(False)
        draw_static_text(x, sy + h + 4, '격리 경로', 11, config.COLOR_RED, 0.6 + 0.4 * blink, 'bold')


def update_boss_flow():
    # 보스 흐름 (S16-5): 도망 연출이 끝나면 추격 경로 첫 문서로, 격파 연출이 끝나면 탈출(마지막 사이트 → 깔때기)
    boss = boss_here()
    if boss is None or opening is not None or lost:
        return
    if boss.escape_done():
        routes = config.CHASE_ROUTES[min(boss.phase - 2, len(config.CHASE_ROUTES) - 1)]   # 과부하로 이미 다음 페이즈
        route = random.choice(routes)                 # 여러 갈래 중 하나 (S20) — 다시 해도 다른 길
        boss.hide()
        start_opening(('doc', route[0], False), (boss.x - 20, boss.y - 20, 40, 40), config.COLOR_RED)
    elif boss.defeat_done():
        boss.dying = None
        start_opening(('complete',), (boss.x - 40, boss.y - 40, 80, 80), config.COLOR_GOLD)


def music_now():
    # 지금 켤 배경음 층과 바뀌는 시간 → (층 목록, 초, 크기 배율)
    if paused[0]:
        return config.BGM_REST, config.BGM_PAUSE_FADE, 1.0   # ESC 일시정지: 첫 층(pad)만
    if isinstance(page, CrawlPage):
        if page.style == 'transfer':
            if page.info.get('hijack') and page.time >= page.hijack_stop():
                t, dt = page.time - page.hijack_stop() - config.HIJACK_STALL, game_framework.frame_time
                if t >= 0 and (t < dt or int(t / config.HIJACK_BEEP) != int((t - dt) / config.HIJACK_BEEP)):
                    sound.play('error')               # 오류 창: HIJACK_BEEP초마다 삑삑
                return [], 0.12, 1.0                   # 가로채기: 전송이 멈추는 순간 음악이 툭 끊김
            return config.BGM_REST, None, 1.0          # 스테이지를 넘어가는 전송 창: 첫 층(pad)만
        return config.BGM_SITES['final' if page.title == 'final' else 'home'], None, 1.0
    boss = boss_here()
    if site and site['id'] == 'core':
        if boss is None:
            return config.BGM_DARK, None, 1.0          # 어두운 추격 페이지
        if boss.dying is not None or boss.defeated and boss.overload is None:
            return ['pad'], 4.0, 1.0                   # 격파: 천천히 pad만
        if boss.intro is not None and boss.intro < config.INTRO_NAME:
            return config.BGM_DARK, None, 1.0          # 등장 어둠
        if boss.escape is not None or boss.hidden:
            return config.BGM_DARK, config.BGM_DROP, 1.0   # 도망: 가라앉음
        n = boss.phase
        if boss.overload is not None and boss.overload['done'] and not boss.defeated:
            n -= 1                                     # 과부하 직후(페이즈는 이미 올랐음): 도망·복귀 전까지 이전 파트 유지
        part = config.BGM_BOSS[min(n, len(config.BGM_BOSS)) - 1]
        return part, config.BGM_BURST, 1.0              # 이름·복귀 순간 '확'
    return config.BGM_SITES.get(site['id'] if site else 'home', config.BGM_SITES['home']), None, 1.0


def update_music():
    layers, fade, duck = music_now()
    key = (tuple(layers), duck)
    if music[0] != key:
        was_dark = music[0] is not None and music[0][0] == tuple(config.BGM_DARK)
        if tuple(layers) == tuple(config.BGM_DARK) and not was_dark and site and site['id'] == 'core':
            sound.play('dark_in')                     # 어둠으로 빨려 들어감 — 슈욱 (보스 도망·추격)
        elif was_dark and layers and fade == config.BGM_BURST:
            sound.play('dark_out')                    # 어둠에서 튀어나옴 — 음악이 확 들어오는 순간
        music[0] = key
        sound.set_layers(layers, fade)
        sound.duck(duck)


def boss_here():
    # 지금 문서의 보스 코어 (아레나가 아니면 None)
    if isinstance(page, CrawlPage):
        return None
    return next((e for e in page.enemies if isinstance(e, VaccineCore)), None)


def is_dark():
    # 지금 문서가 암흑 모드인지 (사이트 설정 darkness, crawl:// 페이지는 아님)
    return site is not None and not isinstance(page, CrawlPage) and (site.get('darkness') or page.darkness)


def update_autoplay():
    # 자동재생 카드: 뜨면 끌려갈 영상을 정해 카드에 쓰고, 카운트다운이 끝나면 그 영상으로 끌려감 (방문 수에는 안 셈)
    if cleared or lost or next_doc is not None or opening is not None:
        return
    for e in page.enemies:
        if not isinstance(e, Autoplay):
            continue
        if e.card is not None and not e.card['title']:
            far = [t for t, d in site['docs'].items() if d.get('kind') == 'watch' and t not in (page.title, goal['page'])
                   and site['id'] != 'codex']        # 도감 관찰: 같은 영상으로 다시
            fresh = [t for t in far if t not in visited] or far
            e.card['title'] = random.choice(fresh) if fresh else page.title
        if e.card is not None and e.go:
            c = e.card                                # 카드 자리에서 빨간 창이 열리며 끌려감
            e.fired()
            start_opening(('doc', c['title'], False, 'auto'), (c['x'], c['y'], config.AUTO_W, config.AUTO_H), config.COLOR_RED)
            return


def push_out_walls():
    # 보호된 문단은 벽: 무적 중이라도 머리가 안으로 파고들면 가장 가까운 변 바깥으로 밀어낸다
    head = body.segs[0]
    r = body.seg_size(0) / 2
    walls = [e for e in page.enemies if isinstance(e, ProtectedBlock)]
    for e in page.enemies:
        if isinstance(e, (AdSpawner, Recommender, AdBar, VaccineCore)):
            walls += e.walls()                        # 떨어진 광고·추천 상품 카드도 벽
    if installer is not None and not isinstance(page, CrawlPage):
        walls.append(installer)                       # NULL.EXE 설치 창도 벽
    for e in walls:
        if circle_rect(head.x, head.y, r, *e.rect()):
            dx, dy = e.push_dir(head.x, head.y)
            if dx:
                head.x = e.x - r if dx < 0 else e.x + e.w + r
            else:
                head.y = e.y - r if dy < 0 else e.y + e.h + r


def link_pieces(group):
    # 링크 하나(여러 조각일 수 있음)의 조각들 [(x, y, 글, 크기)] — 섭취·되돌림 글자 연출용
    lids = [lid for lid, g in page.groups.items() if g is group]
    sizes = {item[7]: item[6] for item in page.items if item[0] == 'link'}
    return [(x, y, text, sizes.get(lid, config.WIKI_FONT_BODY)) for x, y, w, h, text, target, lid in page.links if lid in lids]


def robot_check():
    # 이 문서에 떠 있는 캡차 판 (없으면 None)
    for e in page.enemies:
        if isinstance(e, Captcha) and e.blocking():
            return e
    return None


def shop_eat(group):
    # 쇼핑몰 적이 링크 먹기에 반응: 캡차는 먹은 시각을 세고, 타임딜 링크면 보너스
    global data_count
    for e in page.enemies:
        if isinstance(e, Captcha):
            e.note_eat(play_time, body, page)
        elif isinstance(e, TimeDeal) and not e.done and page.groups[e.lid] is group:
            e.done = True
            data_count += config.DEAL_BONUS
            messages.append([e.x + 40, e.y + 24, '타임딜! +%d' % (1 + config.DEAL_BONUS), 0.0])


def spike(leg):
    # SPIKE (S14): 반경 SPIKE_R 안의 적을 SPIKE_STOP초 멈춤 — 되돌리기 봇 · 댓글 벌레 · 별 던지는 리뷰 · 백신 프로그램
    x, y = leg.foot_x, leg.foot_y
    near = lambda ex, ey: math.hypot(ex - x, ey - y) <= config.SPIKE_R
    hit = False
    for e in page.enemies:
        if isinstance(e, RevertBot) and near(e.x, e.y):
            e.react(config.SPIKE_STOP)
            hit = True
        elif isinstance(e, CommentNest):
            for b in e.bugs:
                if b.state in ('chase', 'stuck') and near(b.x, b.y):
                    b.fling(math.atan2(b.y - y, b.x - x), config.COMMENT_FLING * 0.4)
                    b.daze = config.SPIKE_STOP
                    hit = True
        elif isinstance(e, StarThrower) and near(e.x, e.y):
            e.timer = max(e.timer, config.SPIKE_STOP + config.STAR_WARN)
            hit = True
        elif isinstance(e, Captcha):
            for v in e.vaccines:
                if near(v.x, v.y):
                    v.state, v.t = 'rest', config.VAC_REST - config.SPIKE_STOP   # 멈칫을 SPIKE_STOP초로
                    hit = True
        elif isinstance(e, SpamSwarm) and e.stun(x, y, config.SPIKE_R, config.SPIKE_STOP):
            hit = True                                # 스팸 행렬: 멈춤
        elif isinstance(e, VaccineCore):
            for v, life in e.vaccines:
                if near(v.x, v.y):
                    v.state, v.t = 'rest', config.VAC_REST - config.SPIKE_STOP   # 소환한 백신도 멈칫
                    hit = True
        elif isinstance(e, SubscribeButton) and near(e.x, e.y):
            e.stun(config.SPIKE_STOP)                 # 구독 단추: 그 자리에 내려앉아 멈춤
            hit = True
    ability_fx.append([x, y, 0.0, 'spike', hit])


def magnet(leg):
    # MAG (S14): 반경 MAG_R 안에서 가장 가까운 안 먹은 링크 하나를 먹는다 (글자가 발 쪽으로 끌려와 머리로)
    x, y = leg.foot_x, leg.foot_y
    best, best_d = None, config.MAG_R
    for lx, ly, w, h, text, target, lid in page.links:
        group = page.groups[lid]
        if group['eaten']:
            continue
        cx, cy = max(lx, min(x, lx + w)), max(ly, min(y, ly + h))         # 링크 상자에서 발에 가장 가까운 점
        d = math.hypot(cx - x, cy - y)
        if d <= best_d:
            best, best_d = group, d
    if best is None:
        return None
    best['eaten'], best['age'] = True, 0.0
    page.bursts.append([x, y, 0.0])
    ability_fx.append([x, y, 0.0, 'mag', True])
    return best


def bitten(leg):
    # 낚시 링크를 밟음 (PRD 9 뉴스): 턱이 다물려 그 다리가 잘리고, 이 문서에서 먹은 링크 하나를 토해 낸다 (데이터 -1)
    global hit_stop, shake
    seg_i = next((i for i, seg in enumerate(body.segs) if leg in seg.legs), 0)
    if body.hit_ok(seg_i):                            # 무적·공중이면 다리는 무사 (데이터는 그래도 뺏김)
        body.cut_leg(leg, leg.foot_x, leg.foot_y + 10)
        body.iframe = config.HIT_IFRAME
        hit_stop, shake = config.HIT_STOP, config.SHAKE_TIME
        sound.play('hit')
    eaten = [g for g in page.groups.values() if g['eaten']]
    if eaten:
        lose_link(min(eaten, key=lambda g: g['age']))   # 가장 최근에 먹은 링크
        messages.append([leg.foot_x, leg.foot_y + 20, '낚였다! -1', 0.0])
    else:
        messages.append([leg.foot_x, leg.foot_y + 20, '낚였다!', 0.0])


def hooked(leg):
    # 피싱 링크를 먹음 (S15-5): 화면 밖에서 낚싯줄이 머리를 꿰어 끌어당김. 당기는 곳(줄 끝)은 화면 밖 둘레를 미끄러지듯 옮겨 다님.
    # 게이지(HOOK_TIME)는 당기는 반대쪽으로 버틸 때만 줄고(질주·돌진이면 더 빨리), 안 버티면 다시 참. 0이 되어야 끊김
    global shake
    if hook[0] is None:
        head = body.segs[0]
        sx, sy = camera.to_screen(head.x, head.y)
        p = edge_param(sx, sy)
        hook[0] = {'p': p, 'v': 0.0, 'tp': p, 'pick': 0.0, 'gauge': config.HOOK_TIME,
                   'drain': config.HOOK_DRAIN * 0.5, 'resist': 0.0, 't': 0.0}
        shake = config.SHAKE_TIME * 0.6
        sound.play('error')
        messages.append([leg.foot_x, leg.foot_y + 20, '피싱! 낚였다', 0.0])


def edge_len():
    # 줄 끝이 다니는 길 = 화면보다 HOOK_OUT만큼 큰 사각형의 둘레 길이
    view_h = config.SCREEN_H - config.HUD_BAR_H
    return 2 * (config.SCREEN_W + view_h + 4 * config.HOOK_OUT)


def edge_point(p):
    # 둘레 위 거리 p(0 ~ edge_len) → 화면 좌표. 왼쪽 아래 모서리에서 시계 반대 방향(아래 → 오른쪽 → 위 → 왼쪽)
    o = config.HOOK_OUT
    view_h = config.SCREEN_H - config.HUD_BAR_H
    w, h = config.SCREEN_W + 2 * o, view_h + 2 * o
    p %= edge_len()
    if p < w:
        return -o + p, -o
    if p < w + h:
        return config.SCREEN_W + o, -o + (p - w)
    if p < 2 * w + h:
        return config.SCREEN_W + o - (p - w - h), view_h + o
    return -o, view_h + o - (p - 2 * w - h)


def edge_param(sx, sy):
    # 화면 좌표 (sx, sy)에서 가장 가까운 둘레 자리의 p (처음 걸릴 때: 머리에서 가장 가까운 화면 밖)
    n = 96
    return min((edge_len() * k / n for k in range(n)),
               key=lambda p: math.hypot(edge_point(p)[0] - sx, edge_point(p)[1] - sy))


def update_hook(dt):
    # 줄 끝: HOOK_GLIDE마다 둘레 위 새 목적지(지금 자리에서 ±HOOK_SWING 안)를 골라 관성 있게 미끄러짐.
    # 머리: 줄 끝 쪽으로 HOOK_PULL로 끌림 (화면 밖으로는 안 나감). 반대로 버티면 덜 끌리고 게이지가 빨리 줄어듦
    global data_count, data_flash
    h = hook[0]
    if h is None:
        return
    if isinstance(page, CrawlPage) or lost:
        hook[0] = None                                # 문서를 떠남
        return
    h['t'] += dt
    h['pick'] -= dt
    if h['pick'] <= 0:
        h['pick'] = config.HOOK_GLIDE
        h['tp'] = h['p'] + random.uniform(-config.HOOK_SWING, config.HOOK_SWING)
    h['v'] += (h['tp'] - h['p']) * 4 * dt                    # 목적지 쪽으로 가속
    h['v'] = max(-config.HOOK_GLIDE_SPEED, min(config.HOOK_GLIDE_SPEED, h['v'])) * (1 - 1.5 * dt)   # 최대 속도 + 약한 감속
    h['p'] += h['v'] * dt
    head = body.segs[0]
    ax, ay = camera.to_world(*edge_point(h['p']))
    dx, dy = ax - head.x, ay - head.y
    d = math.hypot(dx, dy) or 1.0
    ux, uy = dx / d, dy / d                                  # 당기는 방향 (단위 벡터)
    # 버팀: 커서가 당기는 반대쪽에 있으면 (cos > HOOK_RESIST_COS) — 질주·돌진·BALL 중이면 '대쉬'
    cx, cy = target_x - head.x, target_y - head.y
    cd = math.hypot(cx, cy) or 1.0
    against = -(cx * ux + cy * uy) / cd > config.HOOK_RESIST_COS
    dash = against and (left_down or body.busy() or body.invincible(0))
    if against:
        h['gauge'] -= dt * (config.HOOK_DASH_RATE if dash else config.HOOK_RESIST_RATE)   # 버팀: 줄어듦
    else:
        h['gauge'] = min(config.HOOK_TIME, h['gauge'] + dt * config.HOOK_REFILL)        # 안 버팀: 다시 참
    h['resist'] = 1.0 if dash else (0.5 if against else 0.0)  # 그리기용 (게이지 막대 색)
    pull = config.HOOK_PULL * (0.5 if against else 1.0)
    head.x += ux * pull * dt
    head.y += uy * pull * dt
    m = config.HOOK_KEEP                                     # 크롤러는 화면 밖으로 나가지 않음 (가장자리까지만 끌림)
    head.x = max(m, min(config.SCREEN_W - m, head.x))
    head.y = max(camera.y + m, min(camera.y + config.SCREEN_H - config.HUD_BAR_H - m, head.y))
    h['drain'] -= dt
    if h['drain'] <= 0:
        h['drain'] = config.HOOK_DRAIN
        eaten = [g for g in page.groups.values() if g['eaten']]
        if eaten:
            lose_link(min(eaten, key=lambda g: g['age']))   # 가장 최근에 먹은 링크가 줄을 타고 빠져나감
        elif data_count > 0:
            data_count -= 1
            data_flash = config.DATA_FLASH
    if h['gauge'] <= 0:
        hook[0] = None


def draw_hook():
    # 화면 밖 줄 끝에서 머리까지 팽팽한 낚싯줄 + 갈고리, 줄을 타고 나가는 0·1, 머리 위 게이지 (버티면 노랑, 대쉬면 초록)
    h = hook[0]
    if h is None:
        return
    head = body.segs[0]
    ex, ey = edge_point(h['p'])
    hx, hy = head.x, head.y - camera.y
    draw_line(ex, ey, hx, hy, 2, (230, 230, 230), 0.9)
    d = math.hypot(ex - hx, ey - hy) or 1.0
    ux, uy = (ex - hx) / d, (ey - hy) / d
    draw_line(hx, hy, hx - uy * 8, hy + ux * 8, 3, (200, 200, 210))   # 갈고리 끝
    for k in range(4):                                                 # 빠져나가는 데이터
        u = (h['t'] * 1.2 + k / 4) % 1
        draw_static_text(hx + (ex - hx) * u + 4, hy + (ey - hy) * u, '01'[k % 2], 12, config.COLOR_GOLD, 1 - u)
    # 가장자리 화살표: 당기는 곳이 화면 밖 어디인지 (화면 안쪽 가장자리에 표시)
    view_h = config.SCREEN_H - config.HUD_BAR_H
    ax = max(14, min(config.SCREEN_W - 14, ex))
    ay = max(14, min(view_h - 14, ey))
    fill_rect(ax - 6, ay - 6, 12, 12, config.COLOR_RED, 0.8)
    k = max(0.0, h['gauge'] / config.HOOK_TIME)
    color = (120, 220, 120) if h['resist'] >= 1 else ((240, 210, 90) if h['resist'] > 0 else config.COLOR_RED)
    fill_rect(hx - 30, hy + 30, 60, 5, (60, 60, 60))
    fill_rect(hx - 30, hy + 30, 60 * k, 5, color)
    draw_static_text(hx - 46, hy + 39, '반대로 달려 끊기', 11, (230, 230, 230), 0.85)


def link_url_under():
    # 머리에서 HOVER_R 안의 가장 가까운 링크 → (주소, 링크 상자). 진짜 링크는 crawl://…, 피싱은 가짜 주소. 없으면 None
    head = body.segs[0]
    best, best_d = None, config.HOVER_R
    for x, y, w, h, bid in page.baits:
        d = math.hypot(max(x - head.x, 0, head.x - x - w), max(y - head.y, 0, head.y - y - h))
        if d < best_d:
            best, best_d = ('http://' + page.bait_urls.get(bid, ''), (x, y, w, h)), d
    for x, y, w, h, text, target, lid in page.links:
        if page.groups[lid]['eaten']:
            continue
        d = math.hypot(max(x - head.x, 0, head.x - x - w), max(y - head.y, 0, head.y - y - h))
        if d < best_d:
            best, best_d = ('crawl:/' + site['url'] + target, (x, y, w, h)), d
    return best


def draw_status_url():
    # 링크 주소 (메일 사이트만 — 피싱을 알아보는 단서): 가까운 링크 바로 위 말풍선 + 실제 브라우저처럼 왼쪽 아래 표시줄
    if isinstance(page, CrawlPage) or page.style.BAIT_PREFIX or opening is not None or hook[0] is not None:
        return
    found = link_url_under()
    if found is None:
        return
    url, (x, y, w, h) = found
    tw = text_width(url, 12) + 14
    bx = max(4, min(config.SCREEN_W - tw - 4, x))
    by = y + h + 6 - camera.y
    fill_rect(bx, by, tw, 20, (20, 20, 22), 0.92)
    draw_rect(bx, by, tw, 20, 1, (120, 120, 120))
    draw_static_text(bx + 7, by + 4, url, 12, (232, 234, 237))
    w2 = text_width(url, 13) + 20
    fill_rect(0, 0, w2, config.STATUS_H, (32, 33, 36), 0.95)
    draw_rect(0, 0, w2, config.STATUS_H, 1, (90, 90, 90))
    draw_static_text(10, 5, url, 13, (232, 234, 237))


def lose_link(group):
    # 먹은 링크를 잃음 (되돌리기 봇·낚시 링크): 다시 파란 링크로, 데이터 -1, 몸에서 그 단어가 빠져나가 링크로 돌아감
    global data_count, data_flash
    sound.play('lose')
    page.revert(group)
    data_count = max(0, data_count - 1)
    head = body.segs[0]
    ingest.spit(link_pieces(group), head.x, head.y)
    data_flash = config.DATA_FLASH
    # 같은 문서를 가리키는 먹힌 링크가 어디에도 없으면 방문 대기열에서 뺀다
    still = any(g['eaten'] and g['target'] == group['target'] for p in pages.values() for g in p.groups.values())
    if not still and group['target'] in frontier:
        frontier.remove(group['target'])


def check_reverts():
    # 추적 중인 되돌리기 봇이 먹힌 링크 근처를 지나면 그 링크를 되돌린다 (PRD 9): 데이터 −1, 이 문서 수집 −1
    m = config.REVERT_LINK_R
    for enemy in page.enemies:
        if not isinstance(enemy, RevertBot) or enemy.state != 'track' or enemy.pause > 0:
            continue
        for x, y, w, h, text, target, lid in page.links:
            group = page.groups[lid]
            if group['eaten'] and x - m <= enemy.x <= x + w + m and y - m <= enemy.y <= y + h + m:
                lose_link(group)                      # 데이터 -1, 몸에서 그 단어가 빠져나가 링크로 돌아감
                enemy.react()
                messages.append([x + w / 2, y + h + 10, '되돌림 -1', 0.0])   # (− 기호는 굵은 글꼴에 없어 -)
                break


def toggle_hazard(x, y):
    # F2: (x, y)에 위험 지점이 있으면 지우고, 없으면 만든다 — 적이 생기기 전(S09) 피격 시험용
    r = config.HIT_TEST_R
    for h in page.hazards:
        if math.hypot(h[0] - x, h[1] - y) <= h[2]:
            page.hazards.remove(h)
            return
    page.hazards.append([x, y, r])


def draw_hazards():
    # 위험 지점: 빨간 원 두 겹이 숨쉬듯 (바닥에 그려진 판정 범위 그대로)
    pulse = 0.5 + 0.5 * math.sin(play_time * 5)
    for x, y, r in page.hazards:
        sx, sy = camera.to_screen(x, y)
        fill_rect(sx - 2, sy - 2, 4, 4, config.COLOR_RED)
        draw_circle(sx, sy, r, 2, config.COLOR_RED, 0.8)
        draw_circle(sx, sy, r + 3 * pulse, 1, config.COLOR_RED, 0.3)


def on_land(leg):
    # 발이 착지한 순간 한 번: 그 자리의 파란 링크를 먹는다 (몸통은 먹지 못함 — 발 착지만 판정)
    global data_count, next_doc, cleared, clear_timer, clear_spot, shake, hit_stop
    if paused[0]:
        return                                        # 일시정지 중 걸음은 메뉴 고르기일 뿐 (먹기·발자국 없음)
    debug_view.note_landing(leg.foot_x, leg.foot_y)
    sound.step(crawler_kind, leg.foot_x)              # 착지음: 디딘 가로 자리의 펜타토닉 음 (크롤러마다 음색)
    if is_dark():
        darkness.flash(leg.foot_x, leg.foot_y)        # 암흑: 디딘 자리가 잠깐 밝아짐
    # 발자국 = 지나간 길: 착지할 때 머리 자리를, 마지막 발자국에서 FOOTPRINT_GAP 이상 움직였으면 기록
    head = body.segs[0]
    last = footprints[-1] if footprints else None
    if last is None or math.hypot(head.x - last[0], head.y - last[1]) >= config.FOOTPRINT_GAP:
        footprints.append((head.x, head.y))           # (WAVE 끊김 뒤 첫 발자국도 새로 시작)
    for enemy in page.enemies:                        # 떨어져 어리둥절한 댓글 벌레를 밟으면 터짐
        if isinstance(enemy, CommentNest) and enemy.stomp(leg.foot_x, leg.foot_y):
            leak.emit(leg.foot_x, leg.foot_y, 4)
            break
    for enemy in page.enemies:                        # 광고 닫기 칸을 디딤
        if isinstance(enemy, AdSpawner) and any(ad.step_close(leg.foot_x, leg.foot_y) for ad in enemy.ads):
            return
    if home_deco[0] is not None:
        title, stack = home_deco[0]
        if title.step(leg.foot_x, leg.foot_y):
            sound.play('chew', 0.5)                   # 홈 로고 블록을 갉아 먹음
        elif stack.poke(leg.foot_x, leg.foot_y):
            sound.play('click', 0.6)                  # 뒤쪽 사이트 창을 디뎌 앞으로
    if len(footprints) > config.FOOTPRINT_MAX:
        del footprints[0]
        for enemy in page.enemies:                    # 버린 만큼 봇이 읽을 번호도 당긴다
            if isinstance(enemy, RevertBot):
                enemy.step = max(0, enemy.step - 1)
    if page.goal_at(leg.foot_x, leg.foot_y) and not cleared:
        if len(visited) >= site['min_pages']:
            cleared = True                            # 탈출! (PRD 11.3-4) — 잠시 뒤 키워드 자리에서 창이 열린다
            sound.play('clear')                       # 빰빠밤
            clear_timer, clear_spot = config.CLEAR_DELAY, page.goals[0]
        elif not messages:                            # 모자라면 알림만 (키워드는 남아 다시 먹을 수 있음)
            messages.append([leg.foot_x, leg.foot_y + 20, '크롤링이 부족합니다 (방문 %d/%d)' % (len(visited), site['min_pages']), 0.0])
        return
    part = page.part_at(leg.foot_x, leg.foot_y)
    if part is not None and body.can_grow():         # 최대(마디 6)면 줍지 않고 남겨 둔다
        part.taken = True                             # 다리 파츠 획득 → 꼬리에 마디 1 + 다리 2 (능력 파츠면 그 다리에 능력)
        ability = part.kind if part.kind in config.ABILITY else None
        body.grow(ability)
        sound.play('grow')                            # 다리 파츠: 띠리리링
        page.bursts.append([part.x, part.y, 0.0])
        if ability:
            messages.append([part.x, part.y + 24, '+' + config.ABILITY[ability][1], 0.0])
        return
    if not isinstance(page, CrawlPage) and page.bait_at(leg.foot_x, leg.foot_y) is not None:
        if page.style.BAIT_PREFIX:
            bitten(leg)                               # 낚시 링크에 물림
        else:
            hooked(leg)                               # 피싱 링크 (메일): 낚싯줄에 걸려 끌려감
        return
    if robot_check() is not None:
        return                                        # 로봇 확인 중: 링크를 먹을 수 없음 (판의 칸을 골라 풀어야 함)
    boss = boss_here()
    if boss is not None:
        # 보스 아레나: 노란 과부하 링크를 밟으면 과부하, 구멍 속 파란 링크를 밟으면 먹음 (데이터)
        if boss.step_gold(leg.foot_x, leg.foot_y):
            hit_stop = config.HIT_STOP * 2
            return
        pieces = boss.eat_at(leg.foot_x, leg.foot_y)
        if pieces:
            sound.play('eat')
            data_count += 1
            ingest.eat(pieces, leg.foot_x, leg.foot_y)
        return
    if any(isinstance(e, Buffering) and e.inside(leg.foot_x, leg.foot_y) for e in page.enemies):
        return                                        # 버퍼링 중인 자리: 링크가 안 먹힘
    if leg.ability == 'spike':
        spike(leg)                                    # 가시 다리: 둘레의 적을 멈춤
    group = page.eat_at(leg.foot_x, leg.foot_y)
    if group is None and leg.ability == 'mag':
        group = magnet(leg)                           # 자석 다리: 가까운 링크 하나를 끌어와 먹음
    if group is not None:
        data_count += 1
        darkness.feed()                               # 꺼져 가는 빛: 먹으면 다시 커짐
        shop_eat(group)
        sound.play('eat')                             # 링크 먹음: 띠링
        ingest.eat(link_pieces(group), leg.foot_x, leg.foot_y)   # 글자가 떨어져 나와 머리로 빨려 들어감
        for enemy in page.enemies:                    # 링크를 먹으면 되돌리기 봇이 깨어나 지금 발자국부터 따라옴
            if isinstance(enemy, RevertBot):
                enemy.wake(len(footprints) - 1)
        if group['target'] not in visited and group['target'] not in frontier:
            frontier.append(group['target'])          # 먹은 링크의 문서 → 방문 대기열
        return
def standing_spot():
    # 크롤러 몸(마디 어디든)이 올라가 있는 껍데기·칸 → (구분 이름, 상자, 할 일, 글, 갉기인지). 없으면 None
    # 몇 번 밟았는지가 아니라 몸이 그 위에 있는 시간으로 센다 — 다리 수와 상관없이 같은 시간 (S10-7)
    if next_doc is not None or opening is not None or ((cleared or lost) and not isinstance(page, CrawlPage)):
        return None                                   # 탈출 창이 열리기 직전에는 다른 칸을 세지 않게
    eye = pause_eye if paused[0] else (wiz['eye'] if wiz is not None and wiz['state'] != 'done' else
                                       (grinder.eye if grinder is not None else None))
    if eye is not None:
        segs = [eye] if eye.grounded() else []        # 일시정지·다 짜낸 뒤: 네모 눈이 땅에 있을 때만 셈
    else:
        if body.busy():
            return None                               # △ 돌진하며 지나가는 중엔 안 셈 (멈춰 서 있어야 함)
        segs = [seg for i, seg in enumerate(body.segs) if body.air(i) == 0]   # 공중(WAVE·낙하) 마디는 안 셈
    m = config.CHEW_MARGIN
    for key, (x, y, w, h), action, text in chew_spots():
        if any(x - m <= s.x <= x + w + m and y - m <= s.y <= y + h + m for s in segs):
            return key, (x, y, w, h), action, text, True
    slots, rects = slot_list()
    for (key, action, enabled), (x, y, w, h) in zip(slots, rects):
        if enabled and any(x <= s.x <= x + w and y <= s.y <= y + h for s in segs):
            return key, (x, y, w, h), action, '', False
    return None


def update_charge(dt):
    # 올라가 있는 동안 게이지가 차고(갉기는 CHEW_HOLD, 칸은 SLOT_HOLD초), 내려오면 HOLD_DRAIN배 빠르기로 빠진다.
    # 갉는 중에는 CHEW_TICK마다 부스러기·흔들림·0과 1 (예전 '한 번 디딜 때'의 연출)
    global next_doc, shake
    spot = standing_spot()
    if spot is not None and spot[0] == charge.get('done'):
        return                                        # 방금 고른 칸 위에 그대로 있음 → 내려왔다 다시 올라와야 또 셈
    charge['done'] = None
    if spot is None:
        charge['fill'] = max(0.0, charge['fill'] - dt * config.HOLD_DRAIN)
        if charge['fill'] == 0:
            charge['key'] = None
        return
    key, (x, y, w, h), action, text, chew = spot
    if charge['key'] != key:
        charge['key'], charge['fill'], charge['tick'] = key, 0.0, 0.0   # 다른 자리로 옮김 → 처음부터
    charge['fill'] += dt
    if chew:
        charge['tick'] -= dt
        if charge['tick'] <= 0:
            charge['tick'] = config.CHEW_TICK
            head = body.segs[0]
            ingest.crumbs(text, x + w / 2, y + h / 2, head.x, head.y, 3)   # 부스러기가 머리로
            chew_jolt[0] = config.CHEW_JOLT               # 뜯길 때마다 구멍이 흔들리고
            shake = max(shake, config.CHEW_JOLT)          # 화면도 살짝 (흔들림 폭은 남은 시간에 비례 → 피격보다 약함)
            leak.emit(x + w / 2, y + h / 2, config.CHEW_BURST)   # 0·1이 확 튀어 나옴
            sound.play('chew')                        # 와작
    if charge['fill'] >= (config.CHEW_HOLD if chew else config.SLOT_HOLD):
        next_doc = (action, (x, y, w, h))             # 다 찼음 → 프레임 끝에 창 열기 시작
        sound.play('fall' if chew else 'click')       # 구멍으로 떨어짐 / 칸 고름
        charge['key'], charge['fill'], charge['done'] = None, 0.0, key


def exit_fill():
    # 서 있는 칸이 얼마나 찼는지: (구분 이름, 0~1)
    return charge['key'], min(1.0, charge['fill'] / config.SLOT_HOLD)


def chew_fill():
    # 갉고 있는 껍데기와 구멍 크기 0~1
    return charge['key'], min(1.0, charge['fill'] / config.CHEW_HOLD)


def update_leak():
    # 갉는 중인 구멍·도착 구멍에서 0·1이 조금씩 새어 나온다
    leak.update(game_framework.frame_time)
    leak_timer[0] -= game_framework.frame_time
    if leak_timer[0] > 0:
        return
    leak_timer[0] = config.LEAK_RATE
    key, k = chew_fill()
    for skey, (x, y, w, h), action, text in chew_spots():
        if skey == key and k > 0:
            leak.emit(x + w / 2, y + h / 2, 1 + int(k * 2))
    if arrive_hole[0] > 0 and not isinstance(page, CrawlPage):
        sx, sy = page.spawn()
        leak.emit(sx, sy, 2)


def draw_chew_spots():
    # 갉을 수 있는 껍데기: 주황 점선 테두리가 숨쉬듯 / 갉는 중이면 껍데기 가운데 검은 구멍이 커짐 (가장자리는 들쭉날쭉)
    spots = chew_spots()
    key, k = chew_fill()
    pulse = 0.5 + 0.5 * math.sin(play_time * 5)
    for n, (skey, (x, y, w, h), action, text) in enumerate(spots):
        sy = y - camera.y
        reveal = (play_time - chew_ready[0]) / config.CHEW_REVEAL - n * 0.25   # 열릴 때 껍데기마다 차례로 나타남
        if reveal <= 0:
            continue
        if skey == 'back':                          # '← 뒤로' 껍데기 글
            draw_static_text(x + 4, sy + 2, fit_text(text, 13, w - 8), 13, config.WIKI_SUBTLE)
        for i in range(0, int(w) + 8, 8):           # 점선 테두리 (위·아래)
            a = (0.4 + 0.5 * pulse) * min(1.0, reveal)
            fill_rect(x - 4 + i, sy - 4, 4, 1.5, config.COLOR_ORANGE, a)
            fill_rect(x - 4 + i, sy + h + 3, 4, 1.5, config.COLOR_ORANGE, a)
        if skey == key and k > 0:                   # 갉는 중: 찢긴 구멍 (0·1이 보이고 불씨가 깜빡임)
            j = config.CHEW_JOLT_AMP * chew_jolt[0] / config.CHEW_JOLT     # 막 뜯겼으면 덜덜
            jx, jy = random.uniform(-j, j), random.uniform(-j, j)
            draw_hole(x + w / 2 + jx, sy + h / 2 + jy, config.CHEW_HOLE_R * k, play_time, hash(str(skey)) % 1000)


def start_opening(action, rect, color):
    # 새 창 열기 시작: rect(월드)에서 창이 화면 가득 커진다. 다 열리면 action을 한다
    global opening
    if action[0] == 'doc':
        name, url = action[1], site['url'] + action[1]
    elif action[0] == 'complete':
        name, url = 'CRAWL COMPLETE', '/complete'
    elif action[0] == 'lost':
        name, url = 'CRAWL FAILED', '/lost'
    elif action[0] == 'quit':
        game_framework.quit()                         # 종료 칸: 창 없이 바로 끝
        return
    elif action[0] == 'mode':
        name, url = 'LIGHT' if not theme.light() else 'DARK', '/settings/theme'
    elif action[0] == 'home':
        name, url = 'HOME', '/home'
    elif action[0] == 'install':
        name, url = 'INSTALL', '/install'
    elif action[0] == 'tutorial':
        tut = load_site('tutorial')
        name, url = tut['start'], tut['url'] + tut['start']
    elif action[0] == 'codex':
        name, url = codex.INDEX, '/codex/' + codex.INDEX
    elif action[0] in ('next', 'start'):              # 다음 사이트 / 처음부터 (첫 사이트)
        order = stage_order
        sid = order[0] if action[0] == 'start' else order[order.index(site['id']) + 1]
        nxt = load_site(sid)
        name, url = nxt['start'], nxt['url'] + nxt['start']
    else:                                             # restart: 같은 사이트 처음 문서
        name, url = site['start'], site['url'] + site['start']
    duration = config.LOST_OPEN_TIME if action[0] == 'lost' else config.OPEN_TIME   # 죽음의 창은 천천히
    hole = action[0] == 'doc' and not isinstance(page, CrawlPage)           # 문서 사이는 갉은 구멍으로 빨려 들어감
    if hole:
        duration = config.HOLE_TIME
    opening = {'action': action, 'name': name, 'url': url, 'rect': rect, 'color': color, 't': 0.0, 'time': duration,
               'hole': hole}


def do_action(action):
    # 창이 다 열린 뒤 할 일
    global body
    if action[0] == 'doc':
        new = action[1] not in visited
        go_to(action[1], action[2])
        if len(action) > 3 and action[3] == 'auto' and new:
            visited.remove(action[1])                 # 자동재생으로 끌려온 영상은 방문 수에 안 셈
        body.drop()                                   # 구멍으로 떨어져 들어옴
        arrive_hole[0] = config.ARRIVE_HOLE_TIME
    elif action[0] == 'complete' and site['id'] == 'tutorial':
        open_home()                                   # 튜토리얼 끝: 기록·해금 없이 홈으로
    elif action[0] == 'complete':
        site_unlocks[:] = save.clear_site(site['id'])  # 쇼핑몰 → △, 메일 → ○ (판 중간에도 바로 해금)
        legs_now = len(body.all_legs())
        run_log.append({'name': site['name'], 'id': site['id'], 'time': site_time, 'par': site['par_time'],
                        'data': data_count - checkpoint['data'],
                        'legs': max(0, checkpoint['legs'] - legs_now) if checkpoint['legs'] is not None else 0})
        if is_last_site():
            open_final()                              # 마지막 사이트: 크롤러를 깔때기에 넣어 데이터를 짜내고 최종 점수
        else:
            open_transfer()                           # 중간 사이트: '다음 장소로 이동 중' 전송 창
    elif action[0] == 'lost':
        open_lost()
    elif action[0] == 'restart':
        restart_site()                                # 이 사이트에 들어올 때의 몸·데이터로 처음부터 (목표는 새로 뽑음)
    elif action[0] == 'next':
        next_site()                                   # 몸·데이터를 가지고 다음 사이트로
    elif action[0] == 'install':
        open_install()
    elif action[0] == 'home':
        if body is not None and body.in_funnel:
            body = None                               # 깔때기로 짜낸 몸 대신 새 몸으로 홈에 나타남
        open_home()
    elif action[0] == 'tutorial':
        init('tutorial')                              # 튜토리얼: 새 몸으로 (지금 크롤러 종류)
    elif action[0] == 'codex':
        open_codex()
    elif action[0] == 'mode':
        set_mode('dark' if theme.light() else 'light')
    elif action[0] == 'start':
        init(stage_order[0])                          # 새 판: 새 몸으로 첫 사이트부터 (데모 판이면 데모 첫 사이트)


def set_mode(m):
    # 화면 모드 바꾸기 (S20): 색 이름을 바꿔 끼우고 저장한 뒤, 홈을 새 색으로 다시 만든다 (페이지는 만들 때 색이 정해지므로)
    theme.apply(m)
    save.set_mode(m)
    open_home()


def go_to(title, back):
    # 다음 문서로: 앞으로 가면 지금 문서를 기록에 쌓고, 뒤로 가면 기록에서 꺼낸다
    if back:
        history.pop()
    else:
        history.append(page.title)
    open_doc(title)


def update():
    global target_x, target_y, next_doc, play_time, fade, opening, messages, clear_timer, hit_stop, shake, data_flash
    update_music()                                    # 장소·보스 상태에 맞는 배경음 층
    touch.update(game_framework.frame_time)           # 터치한 자리 고리 · CRAWL.EXE 길게 누르기
    if touch.dev_toggle[0]:
        touch.dev_toggle[0] = False
        dev_menu.toggle()
    if dev_menu.is_open():
        return                                        # 디버그 메뉴: 게임은 멈춤
    sound.update(game_framework.frame_time)          # 배경음 층 크기를 천천히 옮김 (멈칫·창 열림 중에도)
    shake = max(0.0, shake - game_framework.frame_time)
    fade = max(0.0, fade - game_framework.frame_time)   # 새 페이지 밝아짐 (설치 마법사처럼 일찍 끝나는 경우에도)
    data_flash = max(0.0, data_flash - game_framework.frame_time)
    arrive_hole[0] = max(0.0, arrive_hole[0] - game_framework.frame_time)
    chew_jolt[0] = max(0.0, chew_jolt[0] - game_framework.frame_time)
    if goal_reveal[0] is not None and opening is None:
        goal_reveal[0] += game_framework.frame_time    # 목표 등장 연출 (창이 다 열린 뒤부터)
        if goal_reveal[0] >= config.GOAL_IN + config.GOAL_HOLD + config.GOAL_FLY + config.GOAL_FLASH:
            goal_reveal[0] = None
    if not isinstance(page, CrawlPage):
        if exit_need() > 0:
            chew_ready[0] = None                      # 모자람 (처음이거나 봇이 되돌림)
        elif chew_ready[0] is None:
            chew_ready[0] = play_time + config.CHEW_UNLOCK   # 다 먹은 순간부터 텀
    update_leak()
    if hit_stop > 0:
        hit_stop -= game_framework.frame_time           # 피격 멈칫: 이 동안 아무것도 움직이지 않음
        return
    if opening is not None:
        # 새 창이 열리는 동안은 게임이 멈춘다. 다 열리면 할 일(문서 옮기기 등)을 한다
        opening['t'] += game_framework.frame_time
        if opening['t'] >= opening['time']:
            action = opening['action']
            opening = None
            do_action(action)
        return
    if frozen[0]:
        check_lost()                                  # 응답 없음: 아무것도 움직이지 않고 창이 열릴 때만 기다림
        return
    if paused[0]:
        # 일시정지: 세상·몸은 멈추고, 빠져나온 네모 눈만 커서를 따라 뛰어 칸 위에 서서 고른다
        target_x, target_y = aim(pause_eye.x, pause_eye.y, True)
        pause_eye.update(game_framework.frame_time, target_x, target_y)
        update_charge(game_framework.frame_time)
        if next_doc is not None:
            action, rect = next_doc
            next_doc = None
            resume_play()                             # 눈이 머리로 돌아감
            if action[0] != 'resume':
                start_opening(action, rect, config.COLOR_ORANGE)   # 다시 크롤링 · 홈
        return
    if wiz is not None and wiz['state'] != 'done':
        # 설치 마법사: 옛 몸은 흩어지고 눈만 남아 칸을 고른다. 미리보기 크롤러가 움직이고, 설치하면 몸이 차례로 만들어짐
        target_x, target_y = aim(wiz['eye'].x, wiz['eye'].y, True) if wiz.get('eye') is not None else mouse_world()
        update_wizard(game_framework.frame_time)
        update_charge(game_framework.frame_time)
        page.update(game_framework.frame_time)
        if next_doc is not None:
            action, rect = next_doc
            next_doc = None
            wizard_action(action, rect)
        return
    # 커서의 월드 좌표는 매 프레임 다시 계산한다 — 마우스를 가만히 둬도 카메라가 움직이면 가리키는 곳이 바뀐다
    anchor = grinder.eye if grinder is not None and getattr(grinder, 'eye', None) is not None else body.segs[0]
    target_x, target_y = aim(anchor.x, anchor.y, anchor is not body.segs[0])
    body.update(target_x, target_y, game_framework.frame_time, left_down)
    if not update_feed(game_framework.frame_time):   # 쇼츠 화면은 카메라가 카드 단위로 넘어감
        camera.update(body.segs[0].y, game_framework.frame_time)
    page.hover_point = (body.segs[0].x, body.segs[0].y)   # 크롤러 머리가 올라간 곳이 반응 (S20 호버)
    page.update(game_framework.frame_time)
    if home_deco[0] is not None:
        for deco in home_deco[0]:
            deco.update(game_framework.frame_time)    # 홈: 로고 블록이 다시 자람 · 사이트 창이 바뀜
    if not isinstance(page, CrawlPage) and site['id'] not in ('home', 'codex', 'tutorial'):
        note_seen()                                   # 처음 마주친 적 → 도감
    for enemy in page.enemies:
        if enemy.active(camera):                      # 화면 ± ENEMY_ACTIVE_PAD 안의 적만 움직임
            enemy.update(game_framework.frame_time, footprints)
            if isinstance(enemy, CommentNest):
                enemy.swarm(game_framework.frame_time, body)   # 댓글 벌레: 쫓아가 달라붙기·떨쳐지기
            if isinstance(enemy, AdSpawner) and not cleared:
                enemy.drop(game_framework.frame_time, body, page)   # 광고: 가는 길 앞에 떨어뜨림
            if hasattr(enemy, 'watch'):
                enemy.watch(game_framework.frame_time, body)   # 쇼핑몰·동영상 적: 크롤러를 보고 움직임
            if hasattr(enemy, 'view'):
                enemy.view(camera)                    # 화면 좌표로 움직이는 적 (미니 플레이어)
    body.burden = sum(e.stuck_count() for e in page.enemies if isinstance(e, CommentNest))
    if any(isinstance(e, Buffering) and e.inside(body.segs[0].x, body.segs[0].y) for e in page.enemies):
        body.burden += config.BUF_SLOW / config.COMMENT_SLOW   # 버퍼링 원 안: 끈적하게 느려짐 (댓글 벌레와 같은 느려짐 식)
    update_autoplay()
    update_boss_flow()                                # 보스: 도망 → 추격 / 격파 → 탈출
    boss = boss_here()
    if boss is not None and boss.intro is not None:
        body.stun = max(body.stun, 0.1)               # 등장 연출 동안 크롤러는 멈춰 지켜봄
    update_hook(game_framework.frame_time)            # 피싱 낚싯줄 (메일)
    darkness.update(game_framework.frame_time)        # 착지 섬광이 줄어듦
    ingest.update(game_framework.frame_time, body)    # 날아가는 글자, 도착하면 꿀꺽·저장
    body.stored = len(ingest.stored)
    check_reverts()
    push_out_walls()
    check_hits()
    for part in page.parts:
        part.locked = not body.can_grow()             # 최대면 파츠를 흐리게 (주울 수 없음)
    debug_view.update(game_framework.frame_time)
    if wiz is not None and wiz['state'] == 'done':
        update_wizard_done(game_framework.frame_time)  # 설치 완료: '마침'이 저절로
    else:
        update_charge(game_framework.frame_time)      # 껍데기·칸 위에 서 있는 시간 → 갉기·이동
    update_purge(game_framework.frame_time)           # 너무 오래 머물면 완전 백신
    update_final()
    if final_time is None:
        play_time += game_framework.frame_time          # 시간은 판 전체로 흐름 (크롤러가 다 갈리면 멈춤)
    for f in ability_fx:
        f[2] += game_framework.frame_time
    ability_fx[:] = [f for f in ability_fx if f[2] < config.ABILITY_FX]
    for m in messages:
        m[3] += game_framework.frame_time
    messages = [m for m in messages if m[3] < config.SHORT_MSG_TIME]
    if next_doc is not None:                          # 이번 프레임에 칸을 다 채웠으면 새 창 열기 시작
        action, rect = next_doc
        next_doc = None
        if action[0] == 'wiz':
            wizard_action(action, rect)               # 설치 완료 뒤 '마침'
        else:
            start_opening(action, rect, config.COLOR_ORANGE)
    if isinstance(page, CrawlPage) and page.transfer_done() and opening is None:
        # 전송 끝: 전송 창 가운데에서 다음 사이트 창이 열린다
        rect = (config.SCREEN_W / 2 - 40, page.height / 2 - 40, 80, 40)
        start_opening(('next',), rect, config.COLOR_RED if page.info.get('hijack') else config.COLOR_GREEN)
    if cleared and clear_spot is not None and not isinstance(page, CrawlPage):
        clear_timer -= game_framework.frame_time      # 키워드를 먹고 잠시 뒤 그 자리에서 탈출 창
        if clear_timer <= 0:
            start_opening(('complete',), clear_spot, config.COLOR_GOLD)
            clear_timer = 0.0
    check_lost()


def feed_cam(k):
    # 쇼츠 카드 k가 보이는 창 가운데에 오는 카메라 위치
    x, y, w, h = page.short_cards[k]
    view_h = config.SCREEN_H - config.HUD_BAR_H
    return max(0, min(camera.max_y, y + h / 2 - view_h / 2))


def update_feed(dt):
    # 쇼츠 화면 (S15-2): 카드마다 SHORT_PLAY초 재생 → SHORT_SWIPE초 동안 다음 카드로 넘어감.
    # 크롤러는 페이지 위에 서 있으므로 같이 올라가고, 내려오는 화면 위쪽 가장자리가 몸을 밀어내며 그 위로 나간 다리는 잘린다.
    # 쇼츠 화면이 아니면 False (보통 카메라)
    if isinstance(page, CrawlPage) or not page.short_cards:
        return False
    last = len(page.short_cards) - 1
    if feed['move'] is None:
        if feed['k'] < last and not cleared and not lost:
            feed['t'] += dt
            if feed['t'] >= config.SHORT_PLAY:
                feed['move'], feed['from'] = 0.0, camera.y
        camera.y = feed_cam(feed['k'])
        return True
    feed['move'] += dt
    u = min(1.0, feed['move'] / config.SHORT_SWIPE)
    e = u * u * (3 - 2 * u)                             # 천천히 시작 → 빠르게 → 천천히 멈춤 (smoothstep)
    camera.y = feed['from'] + (feed_cam(feed['k'] + 1) - feed['from']) * e
    squeeze_top(dt)
    if u >= 1:
        feed.update({'k': feed['k'] + 1, 't': 0.0, 'move': None})
    return True


def squeeze_top(dt):
    # 넘어가는 동안: 화면 위쪽 가장자리(월드 y)보다 위의 마디는 가장자리 아래로 밀고, 가장자리 위로 나간 발은 그 다리째 잘림
    global shake
    top = camera.y + config.SCREEN_H - config.HUD_BAR_H
    feed['cut'] = max(0.0, feed['cut'] - dt)
    for i, seg in enumerate(body.segs):
        r = body.seg_size(i) / 2
        if seg.y + r > top:
            seg.y = top - r
        if body.invincible(i) or feed['cut'] > 0 or body.safe:
            continue                                  # WAVE·FOLD·BALL 무적이면 안 잘림
        for leg in seg.legs:
            if leg.foot_y > top:
                body.cut_leg(leg, leg.foot_x, top + 40)   # 위쪽에서 눌려 아래로 튕겨 나감
                sound.play('hit')
                feed['cut'] = config.SHORT_CUT_GAP
                shake = config.SHAKE_TIME * 0.5
                break


def draw_feed():
    # 쇼츠 화면: 지금 카드 아래쪽 재생 막대 (넘어가기 SHORT_WARN초 전부터 빨갛게 깜빡이고 화면 위쪽 가장자리에 경고 띠)
    if isinstance(page, CrawlPage) or not page.short_cards:
        return
    x, y, w, h = page.short_cards[feed['k']]
    last = feed['k'] >= len(page.short_cards) - 1
    k = 1.0 if feed['move'] is not None else min(1.0, feed['t'] / config.SHORT_PLAY)
    by = y - camera.y
    fill_rect(x, by, w, 4, (90, 90, 90))
    fill_rect(x, by, w * (0.0 if last else k), 4, config.SHORT_BAR_COLOR)
    left = config.SHORT_PLAY - feed['t']
    if feed['move'] is not None or (not last and left < config.SHORT_WARN and not cleared):
        blink = 0.5 + 0.5 * math.sin(play_time * 18)
        top = config.SCREEN_H - config.HUD_BAR_H
        a = 0.55 if feed['move'] is not None else 0.25 + 0.3 * blink
        fill_rect(0, top - 10, config.SCREEN_W, 10, config.COLOR_RED, a)   # 내려올 가장자리
        for i in range(0, config.SCREEN_W, 40):        # 톱니 (밀어내는 칼날 느낌)
            draw_line(i, top - 10, i + 20, top - 22, 2, config.COLOR_RED, a)
            draw_line(i + 20, top - 22, i + 40, top - 10, 2, config.COLOR_RED, a)


def check_lost():
    # 다리 0개 → GAME OVER (PRD 5.4): 데이터 유출 → 글리치 → 응답 없음(화면이 굳음) → 머리 자리에서 빨간 창 → crawl://lost
    global lost, lost_timer, lost_doc
    if isinstance(page, CrawlPage) or cleared or opening is not None:
        return
    global hit_stop, shake
    if not lost and not body.all_legs():
        lost, lost_timer, lost_doc = True, config.LOST_DELAY, page.title
        body.stun = config.LOST_DELAY + config.LOST_OPEN_TIME   # 움직이지 못하고 눈을 감음
        body.start_dying(data_count)                        # 데이터 유출 → 글리치 → 응답 없음
        sound.play('die')
        hit_stop, shake = config.DEATH_STOP, config.SHAKE_TIME   # 쿵: 길게 멈칫 + 크게 흔들림
        return
    if lost:
        lost_timer -= game_framework.frame_time
        if dead_time() >= config.DIE_FREEZE:
            frozen[0] = True                                # 응답 없음: 이제부터 화면이 멈춤
        if lost_timer <= 0:
            # 확대된 화면 속 머리 자리에서 빨간 창 (창은 확대하지 않고 화면 위에 그린다)
            s = config.BOX_HEAD_SIZE * config.DEATH_ZOOM
            x, y = death_spot
            start_opening(('lost',), (x - s / 2, y - s / 2 + camera.y, s, s), config.COLOR_RED)


def dead_time():
    # 다리를 모두 잃은 뒤 지난 시간 (살아 있으면 −1)
    if not lost or isinstance(page, CrawlPage):
        return -1.0
    return config.LOST_DELAY - lost_timer


def shown_data():
    # 띠에 보이는 DATA: 죽는 중엔 쏟아지는 만큼 0으로 줄어듦 (결과 페이지엔 원래 수)
    t = dead_time()
    if t < 0:
        return data_count
    return round(data_count * max(0.0, 1 - t / config.DIE_SPILL_TIME))


def death_zoom():
    # 죽는 중 확대 배율 1 → DEATH_ZOOM (처음 빠르고 끝에 느리게), 붉어지는 정도 0 → 1
    if not lost or isinstance(page, CrawlPage):
        return 1.0, 0.0
    u = 1.0 if opening is not None else min(1.0, dead_time() / config.DIE_SPILL_TIME)   # 데이터 유출 동안 다가감
    k = 1 - (1 - u) ** 3
    return 1 + (config.DEATH_ZOOM - 1) * k, k


def tear_amount():
    # 죽음 창의 티어링 정도 0 → 1 (대화상자 뒤 LOST_OPEN_TIME까지, 갈수록 세게)
    if opening is None or opening['action'][0] != 'lost' or opening['t'] < config.LOST_DIALOG_TIME:
        return 0.0
    u = (opening['t'] - config.LOST_DIALOG_TIME) / (opening['time'] - config.LOST_DIALOG_TIME)
    return min(1.0, u) ** 2


def open_progress():
    # 창 열기 진행 0~1, 끝으로 갈수록 느려지게 (ease-out: 1 - (1-u)³)
    u = min(1.0, opening['t'] / opening['time'])
    return 1 - (1 - u) ** 3


def draw_error_dialog(x, y, k):
    # 오류 대화상자 (왼쪽 아래 (x, y)): 제목 줄 + 빨간 ✕ 아이콘 + 문구 + 보고서 작성 막대(k = 0~1)
    w, h, t = config.ERR_W, config.ERR_H, config.ERR_TITLE_H
    fill_rect(x + 6, y - 6, w, h, (0, 0, 0), 0.5)                         # 그림자
    fill_rect(x, y, w, h, config.HUD_BAR_BG)
    fill_rect(x, y + h - t, w, t, config.HUD_FIELD_BG)
    draw_rect(x, y, w, h, 1, config.WIKI_BORDER_STRONG)
    draw_static_text(x + 10, y + h - t + 5, 'CRAWL.EXE', 13, config.WIKI_TEXT, 1.0, 'bold')
    qx, qy = x + w - 16, y + h - t / 2                                   # 닫기 단추 ✕ (선 두 개)
    draw_line(qx - 4, qy - 4, qx + 4, qy + 4, 1.5, config.HUD_LABEL)
    draw_line(qx - 4, qy + 4, qx + 4, qy - 4, 1.5, config.HUD_LABEL)
    cx, cy = x + 34, y + h - t - 34                                       # ✕ 아이콘
    draw_circle(cx, cy, 13, 3, config.COLOR_RED)
    draw_line(cx - 6, cy - 6, cx + 6, cy + 6, 3, config.COLOR_RED)
    draw_line(cx - 6, cy + 6, cx + 6, cy - 6, 3, config.COLOR_RED)
    draw_static_text(x + 60, cy + 2, 'CRAWL.EXE에 문제가 있어', 14, config.WIKI_TEXT)
    draw_static_text(x + 60, cy - 18, '종료해야 합니다.', 14, config.WIKI_TEXT)
    draw_static_text(x + 18, y + 38, '오류 보고서를 작성하는 중...', 12, config.HUD_LABEL)
    fill_rect(x + 18, y + 16, w - 36, 12, config.HUD_FIELD_BG)
    fill_rect(x + 18, y + 16, (w - 36) * k, 12, config.COLOR_RED)
    draw_rect(x + 18, y + 16, w - 36, 12, 1, config.WIKI_BORDER)


def draw_opening():
    # 구멍(문서 사이): 갉은 구멍이 검게 화면 전체로 번지며 빨려 들어간다
    if opening.get('hole'):
        x, y, w, h = opening['rect']
        cx, cy = x + w / 2, y + h / 2 - camera.y
        k = open_progress()
        r = config.CHEW_HOLE_R + (config.SCREEN_W * 1.2) * k * k
        draw_hole(cx, cy, r, play_time + opening['t'], 3)
        return
    # 밟은 칸 자리에서 새 창 테두리가 페이지 창 전체로 커지며 이전 문서를 덮는다
    # 죽음(lost)은 먼저 오류 대화상자가 떠서 보고서 막대가 찬 뒤, 그 대화상자가 화면 가득 커진다
    if opening['action'][0] == 'lost':
        dw, dh = config.ERR_W, config.ERR_H
        bx = max(10, min(config.SCREEN_W - dw - 20, death_spot[0] - dw / 2))     # 머리 자리, 화면 안으로
        by = max(10, min(config.SCREEN_H - config.HUD_BAR_H - dh - 10, death_spot[1] - dh / 2))
        t = opening['t']
        if t < config.LOST_DIALOG_TIME:
            pop = min(1.0, t / 0.08)                                       # 툭 튀어나옴: 0.08초에 커짐
            if pop < 1:
                s = 0.6 + 0.4 * pop
                fill_rect(bx + dw * (1 - s) / 2, by + dh * (1 - s) / 2, dw * s, dh * s, config.HUD_BAR_BG)
                return
            draw_error_dialog(bx, by, min(1.0, t / (config.LOST_DIALOG_TIME * 0.85)))
            return
        # 티어링: 대화상자도 좌우로 찢겨 흔들리고, 가로로 잘린 틈이 생긴다 (화면 띠는 end_zoom이 찢음)
        k = tear_amount()
        jx = random.uniform(-1, 1) * k * config.TEAR_PX * 0.6
        draw_error_dialog(bx + jx, by, 1.0)
        for _ in range(int(3 + 6 * k)):
            cy = random.uniform(by, by + dh)
            fill_rect(bx + jx - 20, cy, dw + 40, random.uniform(2, 8), config.COLOR_BG)
        return
    k = open_progress()
    sx, sy, sw, sh = opening['rect']
    sy -= camera.y                                    # 칸의 화면 위치에서 시작
    view_w, view_h = config.SCREEN_W - config.SCROLL_W, config.SCREEN_H - config.HUD_BAR_H
    x, y = sx + (0 - sx) * k, sy + (0 - sy) * k       # 칸 → 창 전체로 보간
    w, h = sw + (view_w - sw) * k, sh + (view_h - sh) * k
    fill_rect(x, y, w, h, config.COLOR_BG)
    draw_rect(x, y, w, h, 2, opening['color'], 1 - k * 0.6)
    if h > config.OPEN_TITLE_H * 2:                   # 충분히 커지면 창 위쪽에 제목 줄
        fill_rect(x, y + h - config.OPEN_TITLE_H, w, config.OPEN_TITLE_H, config.HUD_BAR_BG)
        draw_static_text(x + 12, y + h - config.OPEN_TITLE_H + 7, opening['name'], config.HUD_FONT, config.WIKI_TEXT)
        # 로딩 중인 페이지처럼 회색 글줄 자리 (창 안에 들어가는 줄만)
        top = y + h - config.OPEN_TITLE_H - 40
        for i, frac in enumerate(config.OPEN_SKELETON):
            ly = top - i * 34
            if ly < y + 10:
                break
            fill_rect(x + 24, ly, (w - 48) * frac, 12 if i else 20, config.WIKI_BOX_BG)


def draw_cursor():
    s = config.CURSOR_SIZE
    draw_line(mouse_x - s, mouse_y, mouse_x + s, mouse_y, 1, config.COLOR_YELLOW)
    draw_line(mouse_x, mouse_y - s, mouse_x, mouse_y + s, 1, config.COLOR_YELLOW)


def draw():
    # 화면 지우기·표시는 game_framework가 한다. 여기서는 그리기만.
    global death_spot
    zoom, tint = death_zoom()
    boss = boss_here() if zoom <= 1 else None
    if zoom > 1 or boss is not None:
        begin_zoom()                                  # 죽는 중·보스 아레나: 페이지·크롤러를 텍스처에 그렸다가 확대해서 보여 줌
    camera_y = camera.y
    # 웹: 죽어서 '응답 없음'으로 멈춘 동안은 세상이 그대로라 확대한 화면을 한 번만 그려 두고 다시 씀 (폰에서 무거움)
    still = getattr(config, 'WEB', False) and zoom > 1 and frozen[0] and still_ready[0]
    if not still:
        fill_rect(0, 0, config.SCREEN_W, config.SCREEN_H, config.COLOR_BG)   # 남색 배경
        # 화면 흔들림: 그리는 동안만 카메라를 위아래로 흔들고 HUD 전에 되돌린다 (갈수록 잦아듦)
        if shake > 0:
            camera.y += math.sin(shake * config.SHAKE_FREQ) * config.SHAKE_AMP * shake / config.SHAKE_TIME
        final_page = grinder is not None and isinstance(page, CrawlPage) and page.title == 'final'
        if isinstance(page, CrawlPage):
            page.draw(camera, wizard_fill())              # crawl:// 페이지: 글줄 + 메뉴 칸 (마법사 '마침'은 저절로 차오름)
            if wiz is not None:
                draw_wizard()                             # 설치 마법사: 미리보기·만들어지는 몸·눈
            if final_page:
                grinder.draw_under(camera)                # 깔때기 안쪽·통 (크롤러 아래)
        else:
            page.draw(camera)
            if home_deco[0] is not None:
                for deco in home_deco[0]:
                    deco.draw(camera)                     # 홈: 블록 글자 로고 · 사이트 창 더미
            draw_chew_spots()                             # 먹은 링크 껍데기 = 다음 문서로 가는 구멍 자리
            draw_feed()                                   # 쇼츠: 재생 막대 · 넘어가기 경고
            if arrive_hole[0] > 0:                        # 새 문서 맨 위의 도착 구멍이 메워지는 중
                sx, sy = camera.to_screen(*page.spawn())
                draw_hole(sx, sy, config.CHEW_HOLE_R * 1.6 * arrive_hole[0] / config.ARRIVE_HOLE_TIME, play_time, 7)
        leak.draw(camera)                                 # 구멍에서 새어 나오는 0·1
        draw_hazards()
        for enemy in page.enemies:
            enemy.draw(camera)
        if cleared and clear_spot is not None and clear_timer > 0:
            # 키워드를 먹은 순간: 키워드 자리에서 금색 원 두 겹이 퍼진다
            x, y, w, h = clear_spot
            k = 1 - clear_timer / config.CLEAR_DELAY
            for r in (k, k * 0.6):
                draw_circle(x + w / 2, y + h / 2 - camera.y, 6 + config.CLEAR_FX_R * r, 3, config.COLOR_GOLD, 1 - k)
        if is_dark():
            darkness.draw(camera, body, page)             # 암흑 모드: 발 주변만 보이고 나머지는 까맘 — 크롤러·일시정지 화면·HUD는 그 위 (가려지지 않게)
            draw_trail()                                  # 보스 추격: 빨간 '격리 경로' 링크 (어둠 속에서도 깜빡임)
            for enemy in page.enemies:
                if hasattr(enemy, 'draw_warn'):
                    enemy.draw_warn(camera)               # 적의 경고(점선·화살표·떨어질 자리·빨간 눈)는 어둠 속에서도 보임
        if paused[0]:
            draw_pause()                                  # 멈춘 세상 위 어두운 막 + 칸 (크롤러는 그 위에)
        body.draw(camera)                                 # (깔때기 주둥이 속으로 들어간 마디는 그리지 않음)
        draw_hook()                                       # 피싱 낚싯줄 (메일)
        if isinstance(body, TriBody) and not paused[0] and wiz is None and opening is None and body.dying is None:
            draw_tri_aim()                                # △ 목적지 표시 (설치 마법사 중엔 몸이 분해되고 눈만 다니므로 없음)
        if paused[0]:
            pause_eye.draw(camera)                        # 머리에서 빠져나온 네모 눈
        for x, y, age, kind, hit in ability_fx:          # 능력: SPIKE는 빨간 고리가 바깥으로, MAG는 보라 고리가 안으로
            k = age / config.ABILITY_FX
            color = config.ABILITY[kind][0]
            r = config.SPIKE_R * k if kind == 'spike' else config.MAG_R * (1 - k)
            draw_circle(x, y - camera.y, max(2, r), 2, color, (1 - k) * (1.0 if hit else 0.4))
        if final_page:
            grinder.draw_over(camera)                     # 깔때기 벽·주둥이가 크롤러 위 + 흘러내리는 데이터 + 눈알
            grinder.draw_panel(play_time, final_time)
        if installer is not None and not isinstance(page, CrawlPage):
            installer.draw(camera)                        # NULL.EXE 설치 창 (게이지)
        if purge is not None and not isinstance(page, CrawlPage) and purge.present():
            purge.draw(camera)                            # 완전 백신 NULL.EXE (블랙홀)
            head = body.segs[0]
            near = math.hypot(purge.x - head.x, purge.y - head.y)
            draw_noise(max(0.25, min(1.0, 1 - near / config.PURGE_NOISE_DIST)))   # 가까울수록 화면이 심하게 지글거림
        for enemy in page.enemies:
            if isinstance(enemy, CommentNest):
                enemy.draw_stuck(camera)                  # 몸에 붙은 댓글 벌레는 크롤러 위에
        ingest.draw(camera)                               # 날아가는 링크 글자 (몸 위에)
        for x, y, text, age in messages:                  # 떠오르며 흐려지는 알림
            k = age / config.SHORT_MSG_TIME
            w = text_width(text, config.HUD_FONT, 'bold')
            mx, my = x - w / 2, y + config.SHORT_MSG_RISE * k - camera.y
            color = config.COLOR_ORANGE if text.startswith('먹은 링크') else config.COLOR_RED   # 안내는 주황, 경고는 빨강
            draw_static_text(mx, my, text, config.HUD_FONT, color, 1 - k * k, 'bold')
            if text.startswith('되돌림'):                  # 되돌림 알림 앞에 ↺ 아이콘
                draw_revert_arrow(mx - 12, my + 9, 6, -age * 8, config.COLOR_RED)
    if zoom > 1:
        if not still:
            fill_rect(0, 0, config.SCREEN_W, config.SCREEN_H, (60, 0, 0), config.DEATH_TINT * tint)   # 붉게 어두워짐
            if frozen[0]:
                fill_rect(0, 0, config.SCREEN_W, config.SCREEN_H, config.COLOR_WHITE, config.DIE_FREEZE_WHITE)   # 응답 없음: 하얗게 굳음
        head = body.segs[0]
        hx, hy = camera.to_screen(head.x, head.y)
        death_spot = end_zoom(hx, hy + body.seg_h(0) * config.VIEW_TILT, zoom, tear_amount(), frozen[0])   # 머리 중심 확대 (+티어링)
        still_ready[0] = frozen[0]                    # 멈춘 화면을 한 번 그렸으면 다음부터 다시 씀
    elif boss is not None:
        fx, fy, scale, ox, oy = boss.cam_view()            # 보스 카메라: 코어와 크롤러 사이를 따라가며 살짝 확대 + 흔들림
        end_view(fx, fy - camera.y, scale, ox, oy, boss.draw_backdrop)
        boss.draw_glare()                             # 빔 순간 번쩍임
        if boss.intro is not None:
            boss.draw_intro_text()                    # 등장: 어둠 · 오류 느낌의 보스 이름
        else:
            boss.draw_panel()                         # 보스 이름 + 보호 단계 (화면 아래에 고정, 흔들리지 않음)
    if opening is not None:
        draw_opening()
    if fade > 0:                          # 문서를 막 옮겼으면 배경색에서 밝아진다
        fill_rect(0, 0, config.SCREEN_W, config.SCREEN_H, config.COLOR_BG, fade / config.PAGE_FADE_TIME)
    camera.y = camera_y                               # 흔들림 되돌림 (HUD·스크롤바는 흔들지 않음)
    for enemy in page.enemies:
        if isinstance(enemy, RefreshBand):
            enemy.draw_warning()                      # 새로 고침 띠 경고는 덮개 위에 (놓치지 않게)
    markers = [(y + h / 2, config.COLOR_ORANGE) for key, (x, y, w, h), a, t in chew_spots()]   # 갉을 수 있는 곳 (주황 점)
    draw_scrollbar(camera, page.height, markers)    # HUD — 화면 좌표
    goal_text = goal['keyword'] + ('  (찾음)' if cleared else '')
    if site.get('boss_goal'):
        goal_text = site['boss_goal']                 # 보스 사이트: 키워드 대신 목표 문구 (예: 거대 백신 격파)
    if goal_reveal[0] is not None and goal_reveal[0] < config.GOAL_IN + config.GOAL_HOLD + config.GOAL_FLY:
        goal_text = ''                                # 목표가 아직 날아오는 중: 목표칸은 비워 둠
    url = page.url if isinstance(page, CrawlPage) else site['url'] + page.title
    loading, loading_color = None, config.COLOR_ORANGE
    lost_dialog = opening is not None and opening['action'][0] == 'lost' and opening['t'] < config.LOST_DIALOG_TIME
    if opening is not None and not lost_dialog:
        # 여는 중: 주소칸에 새 주소가 한 글자씩 입력되고, 띠 아래 로딩 막대가 찬다
        t, total = opening['t'], opening['time']
        if opening['action'][0] == 'lost':          # 죽음 창은 대화상자가 커지기 시작할 때부터 입력
            t, total = t - config.LOST_DIALOG_TIME, total - config.LOST_DIALOG_TIME
        url = opening['url'][:int(len(opening['url']) * min(1.0, t / (total * config.OPEN_TYPE_PART)))]
        loading, loading_color = min(1.0, t / total), opening['color']
    eaten = None if isinstance(page, CrawlPage) else page.eaten_count()   # crawl:// 페이지에는 '이 문서' 수가 없음
    if frozen[0] and (opening is None or lost_dialog):
        url += '   (응답 없음)'                         # 윈도우가 멈췄을 때처럼 (오류 대화상자가 떠 있는 동안에도)
    flash = data_flash > 0 and int(data_flash / 0.1) % 2 == 0      # 데이터를 잃으면 DATA가 빨갛게 깜빡
    draw_bar(url, goal_text, len(visited), site['min_pages'], eaten, site['page_quota'], shown_data(), loading, loading_color,
             config.COLOR_RED if flash else config.COLOR_SKY)
    draw_goal_reveal()
    draw_abilities()
    draw_status_url()                                 # 메일: 왼쪽 아래 링크 주소 (피싱 알아보기)
    if save.dev_used[0] and not save.dev_unlock[0]:
        draw_static_text(config.SCREEN_W - 380, config.SCREEN_H - config.HUD_BAR_H + 10, '[DEV] 기록 안 함', 12, config.COLOR_RED, 1.0, 'bold')
    if save.dev_unlock[0]:
        draw_static_text(config.SCREEN_W - 380, config.SCREEN_H - config.HUD_BAR_H + 10, '[DEV] ALL UNLOCKED', 12, config.COLOR_RED, 1.0, 'bold')

    debug_view.draw(camera, body, (mouse_x, mouse_y), (target_x, target_y), page,
                    'goal %s/%s (%d hops)  data %d  queue %s  back %s' % (goal['page'], goal['keyword'], goal['hops'], data_count,
                                                                           ', '.join(frontier) or '-', ', '.join(history) or '-'))   # F1
    if dev_menu.is_open():
        dev_menu.draw(dev_ctx())                      # 디버그 메뉴 (F3 · CRAWL.EXE 길게 누르기)
    if touch.on[0]:
        touch.draw(crawler_kind, not eye_picking(), eye_picking(), can_pause())   # 웹 터치: 조이스틱·버튼·[II]
        if crawler_kind == 'tri':
            draw_cursor()                             # △는 조준점이 곧 커서
    else:
        draw_cursor()


def draw_tri_aim():
    # △ 목적지: 돌진 중이면 목적지에 주황 마름모, 아니면 머리 → 커서 점선 + 흐린 마름모 (클릭하면 여기로)
    head = body.segs[0]
    if body.dashing:
        tx, ty = body.dest
        a = 1.0
    else:
        tx, ty = mouse_world()
        a = 0.45 if body.stun <= 0 and body.fold_t is None else 0.15     # 경직·접힘 중엔 흐리게 (지금은 못 감)
        d = math.hypot(tx - head.x, ty - head.y)
        for k in range(1, int(d / 14)):                                  # 점선
            px, py = head.x + (tx - head.x) * k * 14 / d, head.y + (ty - head.y) * k * 14 / d
            fill_rect(px - 1, py - camera.y - 1, 3, 3, config.COLOR_ORANGE, a * 0.6)
    sx, sy = tx, ty - camera.y
    r = config.TRI_AIM_R
    for (x1, y1), (x2, y2) in (((0, r), (r, 0)), ((r, 0), (0, -r)), ((0, -r), (-r, 0)), ((-r, 0), (0, r))):
        draw_line(sx + x1, sy + y1, sx + x2, sy + y2, 2, config.COLOR_ORANGE, a)


def draw_pause():
    # 일시정지 화면: 어두운 막 + '일시정지' + 칸 세 개 (서 있는 칸은 주황으로 차오름)
    view_h = config.SCREEN_H - config.HUD_BAR_H
    fill_rect(0, 0, config.SCREEN_W, view_h, (0, 0, 0), 0.6)
    title = '일시정지'
    draw_static_text((config.SCREEN_W - text_width(title, 34, 'bold')) / 2, view_h / 2 + 40, title, 34, config.WIKI_TEXT, 1.0, 'bold')
    key, k = exit_fill()
    size = config.WIKI_FONT_H3
    for (skey, label), (x, y, w, h) in zip(PAUSE_SLOTS, pause_rects()):
        sy = y - camera.y
        fill_rect(x, sy, w, h, config.HUD_BAR_BG)
        if skey == key:
            fill_rect(x, sy, w * k, h, config.COLOR_ORANGE, 0.35)
        draw_rect(x, sy, w, h, 2, config.COLOR_GOLD)
        draw_static_text(x + (w - text_width(label, size, 'bold')) / 2, sy + h / 2 - 11, label, size, config.COLOR_GOLD, 1.0, 'bold')
    hint = '칸 위에 잠시 서 있으면 선택 · ESC로 계속'
    draw_static_text((config.SCREEN_W - text_width(hint, 13)) / 2, pause_rects()[0][1] - camera.y - 30, hint, 13, config.HUD_LABEL)


def draw_abilities():
    # HUD 오른쪽 아래: 지금 붙어 있는 능력 [LONG] [MAG] (그 다리를 잃으면 사라짐, PRD 12)
    have = []
    for leg in body.all_legs():
        if leg.ability and leg.ability not in have:
            have.append(leg.ability)
    x = config.SCREEN_W - config.SCROLL_W - 14
    for kind in reversed(have):
        color, label = config.ABILITY[kind]
        n = sum(1 for leg in body.all_legs() if leg.ability == kind)
        text = '[%s%s]' % (label, ' ×%d' % n if n > 1 else '')
        w = text_width(text, 13, 'bold')
        x -= w + 10
        fill_rect(x - 4, 10, w + 8, 22, config.HUD_BAR_BG, 0.85)
        draw_static_text(x, 13, text, 13, color, 1.0, 'bold')


def draw_goal_reveal():
    # 목표 키워드 등장 (S10-7c): 화면 가운데 크게 톡 → 잠깐 보여 줌 → 작아지며 띠의 목표칸으로 날아감 → 목표칸 반짝
    t = goal_reveal[0]
    if t is None or opening is not None:
        return
    word = goal['keyword']
    big = config.GOAL_BIG
    cx, cy = config.SCREEN_W / 2, (config.SCREEN_H - config.HUD_BAR_H) * config.GOAL_Y   # 화면 위쪽 2/3 높이
    tx, ty = goal_spot()                                                       # 목표칸 키워드 자리
    t_fly = config.GOAL_IN + config.GOAL_HOLD
    if t < t_fly:
        k = min(1.0, t / config.GOAL_IN)
        size = int(big * (0.6 + 0.4 * k) * (1 + 0.12 * math.sin(math.pi * k)))   # 커지며 살짝 넘쳤다가 제자리
        fill_rect(0, 0, config.SCREEN_W, config.SCREEN_H - config.HUD_BAR_H, (0, 0, 0), 0.4 * k)
        label = '목표'
        lw = text_width(label, 18, 'bold')
        draw_circle(cx - lw / 2 - 16, cy + size * 0.75 + 12, 7, 2, config.HUD_LABEL, k)           # 돋보기
        draw_line(cx - lw / 2 - 11, cy + size * 0.75 + 7, cx - lw / 2 - 5, cy + size * 0.75 + 1, 2, config.HUD_LABEL, k)
        draw_static_text(cx - lw / 2, cy + size * 0.75, label, 18, config.HUD_LABEL, k, 'bold')
        w = text_width(word, size, 'bold')
        draw_static_text(cx - w / 2, cy - text_height(size, 'bold') / 2, word, size, config.COLOR_GOLD, k, 'bold')
        hint = '%s 어딘가에 있는 이 단어를 찾아 밟으세요' % site['name']
        draw_static_text(cx - text_width(hint, 15) / 2, cy - size * 0.75 - 26, hint, 15, config.WIKI_TEXT, k)
    elif t < t_fly + config.GOAL_FLY:
        u = (t - t_fly) / config.GOAL_FLY
        e = u * u * (3 - 2 * u)                                                # 천천히 출발해 빨라졌다 도착
        fill_rect(0, 0, config.SCREEN_W, config.SCREEN_H - config.HUD_BAR_H, (0, 0, 0), 0.4 * (1 - e))
        size = max(config.HUD_FONT, int(big + (config.HUD_FONT - big) * e))   # 크게 → 띠 글자 크기
        x0 = cx - text_width(word, big, 'bold') / 2                           # 출발: 가운데 정렬된 글 왼쪽
        x = x0 + (tx - x0) * e
        y = cy + (ty - cy) * e
        draw_static_text(x, y - text_height(size, 'bold') / 2, word, size, config.COLOR_GOLD, 1.0, 'bold')
    else:
        v = 1 - (t - t_fly - config.GOAL_FLY) / config.GOAL_FLASH             # 도착: 목표칸 금색 테두리가 사라짐
        h = config.HUD_FIELD_H
        draw_rect(config.HUD_GOAL_X - 2, ty - h / 2 - 2, config.HUD_GOAL_W + 4, h + 4, 2, config.COLOR_GOLD, v)


def pause():
    pass


def resume():
    pass
