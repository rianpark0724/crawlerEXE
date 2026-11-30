# 모든 수치 상수 — PRD의 '초기값'은 전부 여기에 둔다.
# 길이 px · 시간 초 · 각도 라디안 · 색 (R, G, B) 0–255
import os
import sys

# ── 화면 ──────────────────────────────
SCREEN_W = 1280
SCREEN_H = 720
VSYNC = True              # 모니터 주사율에 맞춤

# ── 프레임 ────────────────────────────
MAX_FRAME_TIME = 0.05     # frame_time 상한. 20fps 이하로 떨어지면 게임이 느려지는 쪽을 택함
DEBUG_START = False       # 시작할 때 F1 디버그 뷰를 켤지
HIT_TEST_R = 16           # F1: 커서 위치 시험 판정 원 반지름 (닿은 다리 선분이 빨갛게) / F2 위험 지점 반지름
DEBUG_LAND_TIME = 0.3     # 디버그: 착지 원이 퍼지는 시간
DEBUG_LAND_R = 15         # 디버그: 착지 원이 퍼지는 크기 (px)
FPS_INTERVAL = 0.5        # FPS 숫자를 몇 초마다 갱신할지

# ── 색상 ──────────────────────────────
COLOR_BG     = (16, 20, 24)      # 배경 (위키백과 어두운 테마 #101418)
COLOR_WHITE  = (235, 238, 245)   # 크롤러 몸·다리 기본 선
COLOR_GRAY   = (110, 116, 135)   # 비활성(잠긴 출구, 흐린 글줄)
COLOR_ORANGE = (255, 150, 40)    # 머리 표식, 출구 링크
COLOR_SKY    = (90, 200, 255)    # 데이터 조각
COLOR_RED    = (240, 70, 70)     # 피격, 잃은 다리
COLOR_GREEN  = (90, 220, 120)    # 디버그: 무적, 착지
COLOR_YELLOW = (250, 220, 80)    # 디버그: 목표 지점
COLOR_GOLD   = (255, 196, 60)    # 목표 키워드 (먹으면 탈출)
COLOR_BODY   = (34, 42, 70)      # 크롤러 마디 안쪽 채움
COLOR_BODY_LIGHT = (90, 108, 160)  # 마디 윗면 하이라이트

# ── 위키 페이지 (위키백과 Vector 2022 어두운 테마를 레퍼런스로) ──
WIKI_TEXT    = (234, 236, 240)   # #eaecf0 본문
WIKI_SUBTLE  = (162, 169, 177)   # #a2a9b1 보조 글 (안내문·캡션)
WIKI_LINK    = (136, 163, 232)   # #88a3e8 링크
WIKI_VISITED = (167, 153, 205)   # #a799cd 방문한 링크 — 수집한 데이터 조각 (S05)
WIKI_REDLINK = (253, 120, 101)   # #fd7865 아직 없는 문서 링크
WIKI_BORDER  = (84, 89, 93)      # #54595d 구분선
WIKI_BORDER_STRONG = (114, 119, 125)  # #72777d 상자·검색창 테두리
WIKI_BOX_BG  = (32, 33, 34)      # 그림 틀·분류 상자 안쪽
WIKI_ALPHA   = 0.55              # 페이지 전체 밝기 (1.0 = 위키백과 그대로, 낮을수록 크롤러가 잘 보임)
LINK_ALPHA   = 1.0               # 아직 안 먹은 파란 링크 밝기 — 페이지 글보다 밝게 해서 먹을 수 있음을 표시

# ── 수집 (PRD 5.3, 11.3) ──────────────
COLLECT_MARGIN = 8        # 링크 단어 상자 바깥으로 이만큼까지 착지하면 먹음 (px). 4는 자꾸 빗나가고 12는 너무 넉넉해서 8
COLLECT_FX_TIME = 0.4     # 먹은 링크가 번쩍였다 보라로 가라앉는 시간, 수집 원이 퍼지는 시간
COLLECT_FX_R = 22         # 수집 원이 퍼지는 크기 (px)
EATEN_SHELL = 0.55        # 먹은 링크(글자가 빠져나간 껍데기)의 밝기 = 페이지 밝기 × 이 값
INGEST_TIME = 0.4         # 링크 글자 하나가 머리로 빨려 들어가는 시간 (초)
INGEST_STAGGER = 0.03     # 글자마다 출발이 늦어지는 간격 (초) — 줄지어 빨려 들어감
INGEST_ARC = 26           # 글자가 밟은 발 위로 휘어 오르는 높이 (px)
GULP_TIME = 0.08          # 글자가 닿을 때 머리가 꿀꺽 납작해지는 시간 (초)
DIGEST_TIME = 0.45        # 단어를 다 삼키면 빛이 머리에서 꼬리까지 흘러가는 시간 (초)
STORE_PER_SEG = 9         # 마디 하나에 보이는 저장 조각 최대 수 (3 × 3)
STORE_DOT = 3.5           # 저장 조각 한 변 (px)

# ── 다리 파츠 (PRD 7, 8) ──
PART_REACH = 22           # 파츠 다리: 마디 중심에서 발까지 (바닥)
PART_KNEE_Z = 12          # 파츠 다리: 무릎 높이 (크롤러 다리처럼 위로 솟음)
PART_WIGGLE = 6           # 다리 꼼지락 빠르기
PART_WIGGLE_ANGLE = 0.35  # 꼼지락 폭 (rad)
PART_PICK_R = 14          # 발이 상자 중심에서 이 거리 안에 착지하면 주움
# ── 적 (PRD 9) ──
ENEMY_ACTIVE_PAD = 200    # 화면 위아래로 이만큼 안에 있는 적만 움직인다 (활성 범위)
ENEMY_SPAWN_GAP = 260     # 적은 시작 위치에서 이만큼 아래부터 놓는다 (시작하자마자 만나지 않게)
ENEMY_APART = 160         # 적끼리 떨어질 거리
REVERT_R = 12             # 되돌리기 봇 판정 반지름
REVERT_SPEED = 70         # 깨어났을 때 처음 속도 (px/s)
REVERT_GAIN = 4           # 발자국 하나를 읽을 때마다 빨라지는 양 (px/s)
REVERT_MAX = 180          # 최대 속도 (px/s)
REVERT_READ = 4           # 발자국에 이만큼 가까워지면 '읽음' → 다음 발자국으로 (px)
REVERT_LOST_TIME = 1.5    # 발자국이 끊기면(WAVE) 이 시간 동안 두리번거림 (초)
REVERT_HOME_SPEED = 60    # 제자리로 돌아가는 속도 (px/s)
REVERT_TRAIL_LIFE = 0.7   # 읽은 발자국에 남는 diff 줄(빨강·초록)이 사라지는 시간 (초)
FOOTPRINT_GAP = 20        # 발자국 = 착지할 때 머리 자리, 마지막 발자국에서 이만큼 움직였을 때만 기록 (지나간 길)
FOOTPRINT_MAX = 600       # 문서마다 기억하는 발자국 수 (오래된 것부터 버림)
REVERT_LINK_R = 16        # 추적 중인 봇이 먹힌 링크 상자에서 이만큼 안을 지나면 그 링크를 되돌림 (px)
BAIT_REARM = 3.0          # 낚시 링크가 한 번 문 뒤 다시 힘이 차기까지 (초) — 연달아 물리지 않게
BAIT_FLICKER = 2.2        # 낚시 링크가 빨갛게 지직거리는 주기 (초)
BAIT_GLITCH = 0.12        # 그 지직거림이 보이는 시간 (초) — 짧아서 잘 봐야 보임
BAIT_SNAP_TIME = 0.5      # 턱이 다물리는 연출 시간 (초)
BAIT_JAW_W = 36           # 턱 너비 (px)
BAIT_JAW_GAP = 16         # 턱이 처음 벌어진 폭 (px)
CAPTCHA_EATS = 3          # 캡차: CAPTCHA_WINDOW초 안에 링크를 이만큼 먹으면 '로봇이 아닙니다' 판이 뜸
CAPTCHA_WINDOW = 5.0
CAPTCHA_COOLDOWN = 12.0   # 풀고 나서 다시 뜰 수 있기까지 (초)
CAPTCHA_AHEAD = 200       # 판이 뜨는 자리: 머리 앞 이만큼 (px)
CAPTCHA_TILE = 92         # 칸 크기 (px) — 머리를 넣기 쉽게 크게
CAPTCHA_GAP = 6
CAPTCHA_HEAD_H = 70       # 판 위 파란 띠 높이
CAPTCHA_HOLD = 0.6        # 머리가 한 칸에 이만큼 머물러야 그 칸을 고름 (초) — 지나가기만 하면 안 셈
CAPTCHA_STILL = 45        # 머리 속도가 이보다 느려야(거의 멈춤) 머문 시간을 셈 (px/s)
CAPTCHA_TIME = 10.0       # 캡차를 풀어야 하는 시간 (초) — 넘기면 판에서 백신 프로그램이 나옴, 시간은 다시
CAPTCHA_WRONG_COST = 2.0  # 틀린 칸을 고르면 깎이는 시간 (초)
CAPTCHA_VACCINES = 2      # 시간 초과 때마다 나오는 백신 수
VAC_MAX = 4               # 한 판에서 나와 있을 수 있는 백신 수
VAC_LEN = 46              # 주사기 길이 (px)
VAC_TIP_R = 7             # 바늘 끝 판정 반지름 (px)
VAC_ORBIT = 180           # 떠다닐 때 크롤러에서 떨어진 거리 (px)
VAC_HOVER = 1.6           # 떠다니며 겨누는 시간 (초)
VAC_AIM = 0.55            # 멈춰서 부들부들 떨며 찌를 길을 보여 주는 시간 (초) — 이 안에 비켜야 함
VAC_DASH_SPEED = 720      # 찌르러 날아오는 속도 (px/s)
VAC_DASH_DIST = 330       # 한 번에 날아오는 거리 (px)
VAC_REST = 0.7            # 찌른 뒤 멈칫 (초)
CAPTCHA_ALARM = 1.2       # '봇으로 판정되었습니다' 빨간 띠 시간 (초)
CAPTCHA_WRONG_TIME = 0.4  # 틀린 칸: 빨간 번쩍임 시간 (초)
CAPTCHA_SOLVED_TIME = 0.8 # '확인되었습니다' 뒤 판이 사라지는 시간 (초)
STAR_RANGE = 460          # 별점 투척: 머리가 이만큼 안에 오면 던지기 시작 (px)
STAR_PERIOD = 1.8         # 던지는 간격 (초)
STAR_WARN = 0.45          # 던지기 전 리뷰 별이 부들부들 떠는 시간 (초)
STAR_SPEED = 230          # 날아가는 속도 (px/s)
STAR_R = 8                # 별 판정 반지름 (px)
STAR_FAN = 3              # 한 번에 던지는 별 수 (부채꼴)
STAR_SPREAD = 0.28        # 별 사이 각도 (라디안)
STAR_LIFE = 3.0           # 별이 날아가는 시간 (초)
DEAL_TIME = 15.0          # 타임딜 시간 (초) — 지나도 링크는 그대로
DEAL_BONUS = 1            # 시간 안에 먹으면 더 주는 데이터 (보통 +1에 더해)
CART_W, CART_H = 74, 50   # 장바구니 카트 크기 (px)
CART_FIRST = 5.0          # 문서에 들어와서 첫 카트까지 (초)
CART_PERIOD = 7.0         # 카트 간격 (초, ±20%)
CART_WARN = 0.9           # 화살표·점선 경고 시간 (초) — 이 안에 위아래로 비키거나 WAVE
CART_SPEED = 620          # 굴러가는 속도 (px/s)
CART_DROP_EDGE = 40       # 실려 가다 화면 끝에서 이만큼 안쪽에 내려놓음 (px)
RECO_IDLE = 2.0           # 추천 상품: 머리가 RECO_RADIUS 안에서 이만큼 머뭇거리면 카드가 뜸 (초)
RECO_RADIUS = 60
RECO_AHEAD = 130          # 카드가 뜨는 자리: 머리 앞 이만큼 (px)
RECO_W, RECO_H = 230, 120 # 카드 크기 (px)
RECO_STAY = 5.0           # 카드가 길을 막는 시간 (초)
RECO_POP = 0.25           # 나타나고 사라지는 연출 시간 (초)
RECO_MAX = 2              # 한 문서에 동시에 뜨는 카드 수
AD_W, AD_H = 240, 150     # 광고 팝업 크기 (px)
AD_FIRST = 4.0            # 문서에 들어와서 첫 광고까지 (초)
AD_PERIOD = 7.0           # 광고가 떨어지는 간격 (초, ±20%)
AD_MAX = 2                # 한 문서에 동시에 떠 있는 광고 수
AD_LEAD = 0.9             # 머리가 이만큼 뒤에 있을 자리에 떨어뜨림 (초) — 가던 길 앞을 막음
AD_WARN = 0.9             # 그림자 경고 시간 (초) — 이 안에 피하거나 WAVE
AD_SLAM = 0.12            # 떨어지는 순간 (맞는 시간, 초)
AD_STAY = 6.0             # 벽으로 남아 있는 시간 (초) — 지나면 저절로 닫힘
AD_CLOSE_SIZE = 26        # 닫기 칸 크기 (px)
AD_CLOSE_MARGIN = 8       # 닫기 칸 바깥으로 이만큼까지 디뎌도 셈 (px)
AD_CLOSE_STEPS = 2        # 닫기 칸을 이만큼 디디면 닫힘
AD_CLOSE_FORGET = 1.2     # 이 시간 안에 이어서 디뎌야 함 (초)
AD_CLOSE_TIME = 0.25      # 닫히는 연출 시간 (초)
COMMENT_TOTAL = 12         # 댓글 둥지 하나에서 나오는 말풍선 벌레 수
COMMENT_ALIVE = 8         # 한 둥지에서 동시에 나와 있을 수 있는 벌레 수
COMMENT_SPAWN = 0.8       # 벌레가 하나씩 나오는 간격 (초)
COMMENT_WAKE = 450        # 머리가 둥지에서 이만큼 안에 오면 벌레가 나오기 시작 (px)
COMMENT_SPEED = 95        # 벌레가 기어 오는 속도 (px/s) — 걷기보다 조금 느리고 질주면 따돌림
COMMENT_R = 6             # 마디에 이만큼 가까이 오면 달라붙음 (px, 마디 반지름에 더함)
COMMENT_SLOW = 0.16       # 붙은 벌레 하나당 느려지는 비율 (6마리면 거의 못 움직임 — 돌아서 떨쳐야 함)
COMMENT_SLOW_MAX = 0.95   # 아무리 많이 붙어도 이만큼까지만 느려짐
COMMENT_GRIP = 1.2        # 버티는 힘 — 몸을 빠르게 돌린 양(rad/s를 넘긴 만큼 × 초)이 이만큼 쌓이면 떨어짐
COMMENT_SPIN = 2.5        # 붙은 마디가 이보다 빠르게 돌아야 (rad/s) 버티는 힘이 줄어듦
COMMENT_REGRIP = 0.6      # 천천히 돌 때 버티는 힘이 다시 차는 속도 (/s)
COMMENT_FLING = 320       # 떨쳐질 때 날아가는 속도 (px/s)
COMMENT_FRICTION = 4.0    # 날아가다 느려지는 정도
COMMENT_DAZE = 1.4        # 떨어진 뒤 어리둥절한 시간 (초) — 이때 밟으면 터짐
COMMENT_STOMP = 6         # 발이 말풍선 바깥으로 이만큼까지 디뎌도 밟힘 (px)
COMMENT_POP_TIME = 0.3    # 터지는 연출 시간 (초)
REVERT_HIT_PAUSE = 1.2    # 다리를 자른 뒤 봇이 멈추는 시간 (초) — 가만히 있어도 바로 또 잘리지 않게
REVERT_PAUSE = 0.5        # 다리를 자르거나 링크를 되돌린 뒤 봇이 멈칫하는 시간 (초)
REVERT_DEL_TIME = 0.35    # 되돌린 링크: 빨간 배경 + 취소선(지워짐) 시간
REVERT_ADD_TIME = 0.8     # 그다음 초록 배경(복구됨)이 사라지는 시간
REVERT_FX_R = 40          # 되돌릴 때 봇에서 퍼지는 원 크기
DATA_FLASH = 0.6          # 데이터를 잃으면 띠의 DATA가 빨갛게 깜빡이는 시간 (초)
BAND_H = 24               # 새로 고침 띠 두께 (px)
BAND_PASS = 1.2           # 화면 위 → 아래를 훑는 시간 (초)
BAND_WARN = 0.5           # 훑기 전 경고 시간 (초) — 화면 맨 위 빨간 점선·↻ 깜빡임
BAND_MIN_GAP = 3.0        # 한 문서에서 띠와 띠 사이 최소 간격 (초) — WAVE 한 주기(파동 + 대기 ≈ 2.15초)보다 길게 (검사기가 확인)
BAND_PERIOD = 4.0         # 기본 주기 (초) — 문서 설정 beams의 period로 바꿀 수 있음
WALL_PAD = 6              # 보호된 문단: 문단 글 바깥으로 판정·테두리를 넓히는 여백 (px)
WALL_KNOCK = 40           # 닿으면 문단 바깥쪽으로 튕겨 나가는 거리 (px)
KNOCK_DECAY = 10          # 튕겨 나가는 속도가 줄어드는 빠르기 (이동 거리 = 처음 속도 / 이 값)
WALL_EXIT_GAP = 120       # 출구 상자 위 이만큼 안의 문단도 보호하지 않음 (출구 가는 길을 막지 않게)
WALL_SPAWN_GAP = 220      # 시작 위치에서 이만큼 안의 문단은 보호하지 않음 (들어오자마자 막히지 않게)
REVERT_IDLE_SPIN = 1.5    # 대기 중 ↺ 화살표가 도는 빠르기 (rad/s)
REVERT_AWAKE_SPIN = 9     # 깨어난 뒤 도는 빠르기
GROW_POP = 0.15           # 새 마디가 붙을 때 납작했다 펴지는 시간 (초) — 붙는 순간이 보이게
PART_AVOID = 40           # 무작위 배치 때 링크·키워드·출구에서 떨어질 거리
PART_SPAWN_GAP = 160      # 시작 위치에서 이만큼 아래부터 배치
GOAL_PULSE = 4.0          # 목표 키워드가 반짝이는 빠르기
SHORT_MSG_TIME = 1.5      # '크롤링이 부족합니다' 글이 떠 있는 시간 (초)
SHORT_MSG_RISE = 30       # 그동안 위로 떠오르는 거리 (px)
CLEAR_DELAY = 0.6         # 키워드를 먹고 탈출 창이 열리기까지 (그동안 금색 원이 퍼지고 크롤러는 계속 걸음)
DEATH_ZOOM = 2.4          # 다리를 모두 잃으면 머리를 중심으로 이만큼까지 확대 (LOST_DELAY 동안)
DEATH_TINT = 0.35         # 확대되는 동안 화면이 붉게 어두워지는 정도 (최대)
DEATH_STOP = 0.2          # 마지막 다리가 잘리는 순간 멈칫 (보통 피격보다 김)
# 죽음 = 데이터 유출 → 프로그램이 뻗음 (머리 하나로도 성립하는 연출)
DIE_SPILL_TIME = 1.6      # 데스 1: 머리에서 데이터 조각이 쏟아지는 시간 (초) — 띠의 DATA가 0으로 줄어듦
DIE_SPILL_MIN, DIE_SPILL_MAX = 14, 60     # 쏟아지는 조각 수 = DATA × 3 (이 범위로)
DIE_GLITCH = 1.4          # 데스 2: 머리 글리치(색 어긋남·끊김) 시작 (초), 눈이 ×
DIE_GLITCH_SHIFT = 4      # 글리치 잔상이 어긋나는 거리 (px)
DIE_FREEZE = 2.2          # 데스 3: '응답 없음' — 화면이 하얗게 굳고 모든 움직임이 멈춤 (초)
DIE_FREEZE_WHITE = 0.35   # 굳은 화면의 하얀 덮개 진하기
BIT_SPEED = 150           # 데이터 조각이 튀는 속도 (px/s)
BIT_LIFE = 1.1            # 조각 수명 (초)
LOST_DIALOG_TIME = 1.0    # 죽음: 오류 대화상자가 떠서 '보고서 작성' 막대가 차는 시간 (초)
LOST_OPEN_TIME = 1.35     # 대화상자 + 티어링까지 합친 시간 — 끝나면 곧바로 crawl://lost (커지는 창 없음)
TEAR_STRIPS = 22          # 티어링: 화면을 가로 띠 몇 개로 가를지
TEAR_PX = 140             # 티어링 최대 어긋남 (px) — 갈수록 커짐
ERR_W, ERR_H = 380, 150   # 오류 대화상자 크기
ERR_TITLE_H = 26          # 대화상자 제목 줄 높이
REPORT_X = 150            # 오류 보고서 페이지: 글 왼쪽 x
REPORT_TOP = 110          # 첫 줄 위치: 맨 위에서 이만큼 아래
REPORT_LINE = 34          # 줄 간격
REPORT_LABEL_W = 90       # 항목 이름 칸 폭
REPORT_TYPE = 0.18        # 줄이 하나씩 나타나는 간격 (초)
LOST_DELAY = 3.0          # 다리를 모두 잃고 crawl://lost 창이 열리기까지 (초) — 그동안 버둥거림
CLEAR_FX_R = 70           # 키워드 자리에서 퍼지는 금색 원 크기

# ── 크롤러 브라우저 자체 페이지 crawl://… (PRD 12) ──
CRAWL_SPAWN_FROM_TOP = 70 # 크롤러가 나타나는 곳: 페이지 맨 위에서 이만큼 아래
CRAWL_TEXT_TOP = 170      # 첫 글줄 위치: 맨 위에서 이만큼 아래
CRAWL_LINE_GAP = 22       # 글줄 사이 간격
CRAWL_GRID = 32           # 바탕 점 격자 간격
CRAWL_SLOT_W, CRAWL_SLOT_H = 260, 64   # 칸 크기
CRAWL_SLOT_GAP = 40       # 칸 사이 간격
CRAWL_SLOT_Y = 150        # 칸 아래 y (페이지 아래쪽)
GOAL_BIG = 64             # 목표 등장: 가운데 키워드 글자 크기
GOAL_Y = 0.67             # 목표 등장 높이 (띠 아래 창 높이의 비율, 아래에서부터 — 위쪽 2/3)
GOAL_IN = 0.3             # 톡 튀어나오는 시간 (초)
GOAL_HOLD = 1.5           # 가운데에 보여 주는 시간 (초)
GOAL_FLY = 0.6            # 작아지며 띠의 목표칸으로 날아가는 시간 (초)
GOAL_FLASH = 0.5          # 도착한 목표칸이 금색으로 반짝이는 시간 (초)
FUNNEL_MOUTH_Y = 400      # 완전 클리어 깔때기 (crawl://final, 화면 = 월드): 입구 높이 (위가 넓은 쪽)
FUNNEL_MOUTH_W = 240      # 입구 폭 (px) — 크롤러 몸이 벽에 꽉 끼어 보이도록 너무 넓지 않게
FUNNEL_NECK_Y = 250       # 목 높이 — 여기까지 좁아짐. 목을 지난 마디의 데이터가 흘러나옴
FUNNEL_NECK_W = 14        # 목·주둥이 폭 (px) — 마디(약 16px)보다 좁아서 짓눌림
FUNNEL_SPOUT_Y = 190      # 주둥이 끝 — 여기보다 아래로 들어간 마디는 안 보임
FUNNEL_PULL = 70          # 크롤러가 빨려 내려가는 속도 (px/s)
FUNNEL_DRIP = 0.07        # 주둥이에서 데이터가 하나씩 흘러나오는 간격 (초)
FUNNEL_GRAVITY = 700      # 흘러나온 데이터가 떨어지는 가속 (px/s²)
FUNNEL_BIN_Y, FUNNEL_BIN_H, FUNNEL_BIN_W = 30, 100, 240   # 주둥이 아래 통 (아래 y, 높이, 폭)
CRUSH_MAX = 0.5           # 깔때기 목에서 마디가 옆으로 짓눌리는 최대 비율 (폭이 50%까지)
CRUSH_STRETCH = 0.4       # 그때 앞뒤로 늘어나는 비율 (길이가 140%까지)
FINAL_SLOT_Y = 440        # crawl://final의 칸 높이 (깔때기 위)
GRIND_PANEL_X = 820       # 점수판 왼쪽 x
GRIND_HINT_X = 60         # 안내 글 왼쪽 x
PURGE_NAME = 'NULL.EXE'   # 완전 백신 이름 (설치 창·라벨에 보임)
PURGE_INSTALL = 8.0       # par_time 이만큼 전에 화면 구석에 설치 창이 떠서 게이지가 참 (초) — 다 차면 나옴
INSTALL_W, INSTALL_H = 300, 130   # 설치 창 크기 (px) — 실제 벽
PURGE_GROW = 0.6          # 설치 창에서 나와 다 커지기까지 (초)
PURGE_SPIN = 2.2          # 빨려 드는 실 가닥이 도는 빠르기 (rad/s)
PURGE_STRANDS = 7         # 실 가닥 수
PURGE_SPEED = 70          # 완전 백신 처음 속도 (px/s) — 걷기보다 느림. 벽 무시
PURGE_ACCEL = 3           # 점점 빨라지는 정도 (px/s²)
PURGE_MAX = 150           # 최대 속도 (px/s)
PURGE_R = 26              # 판정 반지름 (px) — 닿으면 한 방에 끝
PURGE_REENTER = 3.0       # 문서를 옮기면 이만큼 뒤 같은 도착 지점으로 따라 들어옴 (초)
PURGE_NOISE_DIST = 600    # 이 거리 안으로 오면 화면 지글거림이 세짐 (px)
EYE_POP_DELAY = 0.8      # 다 짜낸 뒤 주스에서 눈알이 튀어나오기까지 (초)
EYE_SIZE = 12             # 짜낸 뒤 남은 네모 눈 한 변 (px) — 크롤러 머리의 눈(BOX_EYE_SIZE)을 키운 것
EYE_COLOR = COLOR_ORANGE  # 크롤러 머리의 눈과 같은 색
EYE_POP_VZ, EYE_POP_VY = 420, 160   # 튀어나올 때 솟는 속도 · 통 위쪽으로 날아가는 속도 (px/s)
EYE_GRAVITY = 1400        # 눈알·주스 방울 중력 (px/s²)
EYE_HOP_DIST = 70         # 한 번 뛸 때 최대 거리 (px)
EYE_HOP_TIME = 0.28       # 한 번 뛰는 시간 (초)
EYE_HOP_GAP = 0.1         # 착지 후 다음 뜀까지 (초)
EYE_SQUASH = 0.15         # 착지해서 납작한 시간 (초)
JUICE_PER_DATA = 1.4      # 통에 쌓이는 데이터 주스: 데이터 하나에 이만큼 높이 (px) — 통 높이까지
SCORE_DATA = 10           # 점수: 데이터 하나 (PRD 13)
SCORE_LEG = 50            # 점수: 남은 다리 하나
BOSS_BONUS = 1000         # 점수: 보스(거대 백신) 격파 보너스
DARK_BONUS = 0.2          # 점수: 다크 모드(S20) 보너스 — 데이터·다리·보스·시간 점수 합의 20%를 더 (화이트 = 쉬움: 밝은 바탕에서 크롤러·적이 잘 보임)
REF_DATA_PER_SITE = 6     # 등급 기준 점수: 사이트마다 데이터 이만큼 …
REF_LEGS = 6              # … 다리 이만큼 남기고 …
REF_TIME_SHARE = 0.3      # … 기준 시간의 이 비율만큼 빨리 끝내면 = 기준 점수 (A). 플레이해 보고 조정
GRADES = (('S', 1.2, (255, 210, 60)), ('A', 1.0, (120, 220, 140)), ('B', 0.8, (120, 190, 255)), ('C', 0.0, (200, 200, 200)))   # 등급 (PRD 13)
GRADE_STAMP = 0.5         # 등급 도장이 쾅 찍히는 시간 (초)
SCORE_TIME = 5            # 점수: 기준 시간보다 1초 빠를 때마다
TRANSFER_TIME = 3.5     # 탈출 전송 창: 막대가 다 차는 시간 (초) — 끝나면 다음 사이트
TRANSFER_HOLD = 0.5       # 100%가 된 뒤 창이 열리기 전 잠깐 (초)
TRANSFER_W, TRANSFER_H = 620, 330   # 전송 창 크기 (px)

# ── 페이지 출구 = 다음 문서 상자 (PRD 11.3-3) ──
EXIT_ROWS, EXIT_COLS = 1, 5   # 칸 배치: 한 줄 5칸 (방문 대기열 4 + 뒤로). 두 줄이면 아래 칸에 가다 위 칸을 밟게 됨
EXIT_SLOT_H = 48          # 칸 높이 — 링크 단어보다 커서 판정 여유 없이 칸 안에 착지해야 이동
EXIT_GAP = 12             # 칸 사이 간격
EXIT_PAD = 14             # 상자 안쪽 여백
EXIT_TITLE_H = 30         # 상자 제목('다음 문서') 줄 높이
EXIT_DASH = 8             # 잠긴 상자 점선 한 토막 길이
EXIT_PULSE = 3.0          # 열린 상자 테두리가 깜빡이는 빠르기 (초당 라디안 배수)
CHEW_HOLD = 1.2           # 먹은 링크 껍데기 위에 몸이 이만큼 있으면 구멍이 뚫려 그 문서로 떨어진다 (초) — 다리 수와 무관
CHEW_TICK = 0.3           # 갉는 동안 부스러기·흔들림·0과 1이 튀는 간격 (초)
SLOT_HOLD = 0.8           # crawl:// 페이지의 칸 위에 몸이 이만큼 있으면 이동 (초)
HOLD_DRAIN = 1.5          # 내려오면 채운 게이지가 차는 빠르기의 이만큼 배로 빠짐
CHEW_MARGIN = 8           # 껍데기 상자 바깥으로 이만큼까지 디뎌도 갉음 (px)
CHEW_UNLOCK = 1.2         # 링크를 필요한 만큼 먹고 나서 껍데기를 갉을 수 있게 되기까지 (초) — 먹자마자 떠나지 않게
CHEW_FRESH = 1.2          # 막 먹은 링크는 이 시간이 지나야 갉을 수 있음 (초)
CHEW_REVEAL = 0.5         # 갉을 수 있게 될 때 껍데기 점선이 차례로 나타나는 시간 (초)
HOLE_BIG = 150            # 이보다 큰 구멍(화면으로 번질 때)은 단순하게 그림 (느려지지 않게)
HOLE_BIG_BITS = 120       # 큰 구멍 속 0·1 개수
LEAK_LIFE = 0.9           # 구멍에서 새어 나오는 0·1 조각 수명 (초)
LEAK_RATE = 0.05          # 구멍이 있는 동안 0·1이 새어 나오는 간격 (초)
PLANK_STRETCH = 1.5       # 구멍을 가로로 이만큼 길게 (판자는 가로로 부러지니까)
PLANK_H = 8               # 구멍을 부러진 판자 줄로 그릴 때 한 줄 높이 (px)
CHEW_JOLT = 0.18          # 한 번 갉을 때마다 구멍·화면이 흔들리는 시간 (초)
CHEW_JOLT_AMP = 3         # 그때 구멍이 흔들리는 폭 (px)
CHEW_BURST = 6            # 한 번 갉을 때 확 튀어 나오는 0·1 개수
CHEW_HOLE_R = 26          # 다 갉았을 때 구멍 반지름 (px)
HOLE_TIME = 0.55          # 구멍이 화면 전체로 번지며 빨려 들어가는 시간 (초)
DROP_HEIGHT = 150         # 새 문서에 위에서 떨어져 들어오는 높이 (px)
DROP_GRAVITY = 1400       # 떨어지는 가속도 (px/s²)
ARRIVE_HOLE_TIME = 0.8    # 새 문서에 뚫린 도착 구멍이 메워지는 시간 (초)
BACK_SPOT = (24, 150, 190, 22)   # '← 뒤로' 껍데기 자리: 왼쪽 x, 페이지 맨 위에서 아래로, 폭, 높이
OPEN_TIME = 0.45          # 새 창이 열리는 시간 (밟은 칸 → 화면 가득, 이 동안 게임 멈춤)
OPEN_TYPE_PART = 0.7      # 그중 주소칸에 새 주소가 다 입력되기까지의 비율
OPEN_TITLE_H = 28         # 열리는 창 위쪽 제목 줄 높이
OPEN_SKELETON = (0.35, 0.9, 0.82, 0.88, 0.6, 0.0, 0.9, 0.75, 0.85, 0.5, 0.0, 0.88, 0.8, 0.9, 0.7, 0.86, 0.4, 0.0, 0.9, 0.8)   # 열리는 창 안 회색 글줄 길이 비율 (0 = 빈 줄)
PAGE_FADE_TIME = 0.3      # 문서를 옮긴 뒤 화면이 밝아지는 시간 (초)

# ── 커서 ──────────────────────────────
CURSOR_SIZE = 8           # 커서 십자 팔 길이

# ── □ 사각형 BOX (PRD 6.1) ────────────
BOX_TURN_SPEED = 3.5      # 머리 최대 회전 속도 (rad/s)
BOX_BASE_SPEED = 120      # 기본 이동 속도 (px/s)
BOX_SPEED_PER_PAIR = 8    # 다리 한 쌍당 추가 속도 (px/s)
BOX_SLOW_FACTOR = 2.2     # 커서 근처 감속: 속도 상한 = 커서까지 거리 × 이 값
BOX_STOP_DIST = 3         # 커서와 이 거리 안이면 멈춤 (떨림 방지)
BOX_MIN_FACING = 0.2      # 커서와 다른 방향을 볼 때 속도 배율 하한 (속도 × max(이 값, cos(각도 차)))
BOX_START_SEGS = 3        # 시작 마디 수 (머리 포함)
BOX_MAX_SEGS = 6          # 최대 마디 수 (다리 12) — 여기서 더 자라지 않음
PART_LOCKED_ALPHA = 0.3   # 최대일 때 다리 파츠 진하기 (주울 수 없다는 표시)
BOX_SEG_SIZE = 14         # 몸통 마디 한 변
BOX_HEAD_SIZE = 16        # 머리 한 변
BOX_EYE_SIZE = 4          # 머리 앞쪽 주황 점 한 변
EYE_CLOSED_THICK = 1.5    # 감은 눈(WAVE 착지 경직) 선 두께
BOX_BODY_ALPHA = 0.55     # 마디 채움 투명도 (1 = 불투명) — 아래 페이지 글이 비침
BOX_HIGHLIGHT_ALPHA = 0.18  # 윗면 하이라이트 투명도 (은은하게)
BOX_HIGHLIGHT_SIZE = 0.7  # 하이라이트 크기 (마디 한 변 대비) — 크게 해서 몸 색과 섞이게
BOX_HIGHLIGHT_SHIFT = 0.1 # 하이라이트를 빛 쪽으로 옮기는 정도 (마디 한 변 대비)

# ── 좌클릭 질주 (PRD 4장) ─────────────
SPRINT_SPEED = 1.6        # 질주 중 속도 배율
SPRINT_STRIDE = 1.4       # 질주 중 임계 거리 배율 → 보폭이 커지고 발 위치가 덜 정확해짐
SPRINT_ACCEL = 8          # 관성: 누르면 배율이 매 초 남은 차이의 이 배수만큼 올라감 (약 0.12초)
SPRINT_DECEL = 3          # 관성: 떼면 이 배수로 천천히 내려감 (약 0.33초) → 떼도 한동안 밀려감
SPRINT_TURN_LOSS = 0.6    # 대가: 최고 속도 질주 중 회전 속도 ×(1 − 이 값) = ×0.4
BRAKE_WALK = 3000         # 걸을 때 제동력 (px/s²) — 거의 바로 섬
BRAKE_SPRINT = 250        # 질주 중 제동력 (px/s²) — 약해서 커서를 지나쳐 미끄러짐 (대가)
SPRINT_LAND_KICK = 2.5    # 질주 중 착지 반동 배율
# 질주가 눈에 보이게 (모두 질주 정도에 비례)
SPRINT_CROUCH = 2.5       # 몸을 이만큼 낮춤 (px)
SPRINT_SWEEP = 0.35       # 다리를 뒤로 젖힘 (rad, 약 20°)
SPRINT_LIFT = 0.8         # 발을 ×(1 + 이 값) 높이 차올림
# ── □ WAVE 점프 돌진 파동 (PRD 6.1.3) ──
WAVE_STEP = 0.05          # 다음 마디가 뛰기까지 간격 (초) — 마디 i는 i × 0.05초에 뜀
WAVE_HOLD = 0.55          # 마디 하나가 공중에 있는 시간 = 무적 시간 (초) — 지름 32px 위험 지점을 뛰어넘을 수 있게
WAVE_DASH = 160           # 머리가 점프로 날아가는 거리 (px) — 공중 시간(WAVE_HOLD) 동안
WAVE_JUMP_H = 18          # 점프 최고 높이 (px) — 공중 시간 동안 포물선(sin)으로 올라갔다 내려옴
WAVE_LEG_TUCK = 0.45      # 공중 다리: 어깨~발 거리를 이 비율로 접어 올림
WAVE_FOOT_LIFT = 0.6      # 공중 다리: 발 높이 = 마디가 뜬 높이 × 이 값 (발이 몸보다 조금 아래에 매달림)
WAVE_STRETCH = 1.6        # 파동 중 마디 간격이 늘어날 수 있는 최대 배율 (19 × 1.6 ≈ 30px)
WAVE_RESTORE = 600        # 늘어난 간격이 줄어드는 속도 (px/s) — 공중 마디가 따라붙을 때, 파동이 끝난 뒤
WAVE_LINK_ALPHA = 0.35    # 늘어난 마디 사이 연결선 진하기 (가늘고 흐리게)
WAVE_STUN_BASE = 0.1      # 머리 착지 뒤 경직 (초) — 바라보던 방향 그대로 뛰었을 때
WAVE_STUN_TURN = 0.7      # 꺾은 각도에 비례해 더하는 경직: 180°로 뒤돌아 뛰면 +0.7초 (방향 바꾸기용으로 쓰는 대가)
WAVE_STRETCH_AIR = 0.35   # 공중 마디가 나는 방향으로 길쭉해지는 정도: 길이 × (1 + 이 값), 폭은 그만큼 줄어 넓이 유지
WAVE_SQUASH = 0.2         # 착지 순간 납작해지는 정도: 길이 × (1 − 이 값), 폭 × 1/(1 − 이 값)
WAVE_SQUASH_TIME = 0.12   # 납작해졌다 정사각형으로 돌아오는 시간 (초)
WAVE_LAND_KICK = 40       # WAVE 착지 반동 (발 하나당, 걷기 착지 LAND_KICK보다 세게)
WAVE_GHOST = 0.3          # 공중(무적) 마디의 진하기 배율 — 반투명해져 아래가 비침
WAVE_COOLDOWN = 1.5       # 파동이 꼬리까지 끝난 뒤 다시 쓸 수 있을 때까지 (초)
GHOST_INTERVAL = 0.05     # 잔상 남기는 간격 (초)
GHOST_LIFE = 0.2          # 잔상이 사라지는 시간
GHOST_ALPHA = 0.3         # 잔상 진하기
GHOST_MIN_SPRINT = 0.5    # 질주 정도가 이 이상일 때만 잔상
PUFF_LIFE = 0.35          # 흙먼지가 사라지는 시간
PUFF_SPREAD = 9           # 흙먼지가 퍼지는 거리 (px)
PUFF_ALPHA = 0.6          # 흙먼지 진하기
CUT_LIFE = 1.3            # 잘린 다리가 날아가 바닥에서 꼼지락거리다 사라지는 시간 (초)
CUT_FLY_SPEED = 170       # 잘린 다리가 위험 지점 반대쪽으로 튕겨 나가는 속도 (px/s)
CUT_FLY_UP = 150          # 위로 튀어 오르는 속도 (px/s, 높이 방향)
CUT_GRAVITY = 900         # 잘린 다리를 끌어내리는 중력 (px/s²)
CUT_SPIN = 14             # 날아가는 동안 도는 빠르기 (rad/s, 방향은 무작위)
CUT_GROUND_FRICTION = 6   # 바닥에 떨어진 뒤 미끄러짐이 멈추는 빠르기
SPARK_COUNT = 7           # 잘린 자리에서 튀는 불꽃 수
SPARK_SPEED = 260         # 불꽃 속도 (px/s)
SPARK_LIFE = 0.22         # 불꽃 수명 (초)
SPARK_LEN = 0.035         # 불꽃 선 길이 = 속도 × 이 값 (빠를수록 긴 꼬리)
HIT_STOP = 0.07           # 잘리는 순간 게임이 멈칫하는 시간 (초) — 타격감
SHAKE_TIME = 0.25         # 화면 흔들림 시간 (초)
SHAKE_AMP = 6             # 화면 흔들림 폭 (px, 갈수록 잦아듦)
SHAKE_FREQ = 55           # 화면 흔들림 빠르기
HIT_FLASH = 0.15          # 맞은 마디가 빨갛게 번쩍이는 시간 (초)
# ── 다리 불균형 (한쪽 다리를 잃었을 때의 불편함) ──
LIMB_DRIFT = 0.4          # A 끌려감: 좌우 다리 수가 완전히 한쪽뿐이면 머리가 초당 이만큼(rad) 없는 쪽으로 돈다 (움직일 때)
LIMB_TURN_BIAS = 0.5      # A: 없는 쪽으로 도는 건 ×(1 + 이 값×불균형), 반대쪽은 ×(1 − 이 값×불균형)
STAGGER_KICK = 8          # 비틀거림: 짝 없는 다리가 디딜 때 머리가 없는 쪽으로 휘청 꺾이는 회전 속도 (rad/s × 불균형)
STAGGER_DECAY = 13        # 휘청 회전이 사라지는 빠르기 (클수록 짧게) → 꺾이는 각 ≈ KICK / DECAY ≈ 0.6rad(35°)
STAGGER_MIN = 0.4         # 비틀거림 세기 = STAGGER_MIN + (1 − STAGGER_MIN) × 불균형 (다리 하나만 잃어도 휘청)
STAGGER_GAP = 0.5         # 휘청임 사이 최소 간격 (초) — 너무 잦으면 떨림처럼 보임
STAGGER_SLOW = 0.4        # 휘청이는 동안 속도 ×(1 − 이 값 × 휘청 정도)
LEAN_PX = 3               # B 기울어짐: 한쪽 다리만 남은 마디가 없는 쪽으로 쏠리는 거리 (px)
LEAN_DROP = 3             # B: 그 마디가 낮게 처지는 높이 (px)
LIMP_STEP = 1.3           # C 절뚝임: 짝이 없는 다리의 걸음 시간 배율
LIMP_DIP = 4              # C: 짝 없는 다리를 뗄 때 마디가 푹 꺼지는 깊이 (px)
LIMP_SLOW = 0.25          # C: 그 동안 속도 ×(1 − 이 값)
DRAG_H = 1.5              # D 끌림: 다리가 하나도 없는 마디의 높이 (거의 바닥)
DRAG_SLOW = 0.15          # D: 끌리는 마디 하나당 속도 ×(1 − 이 값)
DROP_DELAY = 0.8          # 다리를 모두 잃은 마디가 끌리다 떨어져 나가기까지 (초) — 머리는 탈락 안 함 (PRD 5.4)
DROP_LIFE = 1.0           # 떨어진 마디가 바닥에서 흐려지며 사라지는 시간 (초)
DROP_SPIN = 2.5           # 떨어진 마디가 도는 빠르기 (rad/s, 점점 멈춤)
DRAG_DUST = 0.09          # D: 끌리는 마디가 움직일 때 먼지 간격 (초)
BODY_HIT_LEGS = 2         # 몸통(마디)에 맞으면 잃는 다리 수 — 꼬리 쪽 마디부터
LEG_SPEED_TABLE = ((2, 0.6), (5, 0.85), (8, 1.0), (12, 1.1))   # 다리 수 ≤ 앞 값이면 속도 × 뒤 값 (PRD 5.4)
HIT_IFRAME = 1.0          # 피격 후 무적 시간 (초) — 이 동안 다시 안 맞음 (PRD 5.4)
HIT_BLINK = 0.08          # 무적 중 깜빡임 간격 (초) — 흐려졌다 돌아옴 (사라지지는 않음)
HIT_BLINK_ALPHA = 0.3     # 깜빡일 때 진하기
HIT_POP = 90              # 맞으면 몸이 순간 들썩이는 세기 (몸 높이 속도에 더함)
CUT_FADE = 0.3            # 그중 마지막 이만큼 흐려짐
CUT_WIGGLE = 18           # 잘린 다리 꼼지락 빠르기
CUT_WIGGLE_AMP = 4        # 꼼지락 폭 (px) — 시간이 갈수록 잦아듦
PUFF_MIN_SPRINT = 0.3     # 질주 정도가 이 이상일 때만 흙먼지

# ── 걸음에 맞춘 몸 움직임 ─────────────
BODY_SURGE = 0.5          # 밀려가기: 속도가 ×(1 ± 이 값/2) 사이에서 출렁 (디딘 발 많으면 빠르게, 들린 발 많으면 느리게)
BODY_SWAY = 2.5           # 좌우 쏠림: 한쪽 다리가 들리면 몸이 디딘 쪽으로 최대 이만큼 (px)

LAND_KICK = 18            # 착지 반동: 발 하나가 착지할 때 몸을 아래로 치는 속도 (px/s)
BODY_SPRING = 900         # 몸 높이 용수철 세기 (클수록 빨리 돌아옴, 약 4.8번/초 흔들림)
BODY_DAMP = 20            # 몸 높이 흔들림 감쇠 (작을수록 오래 통통 튐)
BODY_BOUNCE_MAX = 4       # 몸 높이가 원래에서 벗어날 수 있는 최대 (px)

# ── 입체감 (빛·그림자) ────────────────
BODY_HEIGHT = 8           # 몸(어깨)이 바닥에서 떠 있는 높이 (px). 그림자 (SHADOW_DX, SHADOW_DY)는 이 높이 기준
VIEW_TILT = 0.5           # 비스듬한 시점: 높이 z인 점을 화면 위로 z × 이 값만큼 올려 그림
LIGHT_DIR = (-0.7071, 0.7071)   # 빛이 오는 방향 (왼쪽 위, 단위 벡터)
EDGE_DARK = 0.35          # 빛을 등진 테두리 밝기 배율 (빛 정면 = 1.0)
SHADOW_DX = 3             # 그림자 어긋남 (오른쪽 아래)
SHADOW_DY = -4
SHADOW_ALPHA = 0.45       # 그림자 진하기

# ── 페이지 (PRD 10.1) ─────────────────
RANDOM_SEED = None        # 숫자를 넣으면 매번 같은 판(목표·키워드 자리), None이면 매번 다르게 (PRD 11.3-7)
TRI_DASH_SPEED = 330      # △ 삼각형: 클릭 지점까지 직진 돌진 속도 (px/s) — PRD 6.2
TRI_MIN_DASH = 12         # 이보다 가까운 클릭은 무시 (px)
TRI_ARRIVE_STUN = 0.2     # 도착 후 경직 (초)
TRI_STEP = 0.55           # 다리 걸음 시간 배율 (종종걸음)
TRI_PATH_STEP = 2         # 머리가 이만큼 움직일 때마다 경로에 점 하나 (px)
TRI_PATH_SPARE = 60       # 경로를 몸 길이보다 이만큼 더 기억 (px)
FOLD_DASH_T = 0.14        # FOLD: 우클릭하는 순간 튀어 나가는 시간 (초) — 이 동안 FOLD_DASH만큼
FOLD_DASH = 140           # 튀어 나가는 거리 (px), 방향은 우클릭 순간의 커서 쪽
FOLD_IN = 0.1             # 반동: 몸통이 머리 쪽으로 밀려 들어와 겹치는 시간 (초)
FOLD_HOLD = 0.26          # 겹친 채 있는 시간 (초) — 대쉬부터 여기까지 무적 (합 0.5초)
FOLD_RECOIL = 0.15        # 다시 펴지는 시간 (초)
FOLD_STUN = 0.3           # 반동 뒤 경직 (초)
FOLD_COOL = 2.5           # FOLD 재사용 대기 (초)
FOLD_MIN = 0.22           # 겹쳤을 때 마디 간격 배율 (아코디언처럼)
FOLD_STRETCH = 1.6        # 대쉬 동안 몸통이 뒤에 처져 늘어나는 간격 배율
TRI_AIM_R = 9             # 목적지 마름모 크기 (px)
ORB_R = 18                # ○ 원형: 몸 반지름 (px) — PRD 6.3
ORB_START_LEGS = 4        # 시작 다리 수
ORB_MAX_LEGS = 12         # 최대 다리 수 (다리 파츠 하나 = 다리 +1)
ORB_MU_BASE, ORB_MU_PER_LEG = 0.10, 0.07   # 마찰 μ = 0.10 + 0.07 × 다리 수 (/s) — PRD 0.15 + 0.10보다 조금 미끄럽게 (S12-5 조정)
ORB_STORE_MAX = 24        # 원형 몸 안에 보이는 저장 조각 최대 수 (사각형은 마디당 9)
ORB_SLOSH = 0.9           # 몸이 가속할 때 조각이 반대로 쏠리는 정도
ORB_JIGGLE = 140          # 조각이 제멋대로 꼼지락거리는 정도 (px/s²)
ORB_ROLL_DRAG = 6.0       # 구를 때 벽 쪽 조각이 몸과 같이 도는 정도 (/s)
ORB_BIT_DAMP = 2.5        # 조각 움직임이 잦아드는 정도 (/s)
ORB_BIT_BOUNCE = 0.5      # 벽에 부딪힐 때 튕기는 정도 (0~1)
ORB_NEAR = 90             # 커서가 이 안이면 가까울수록 브레이크 (px) — 멈춰 설 수 있게
ORB_NEAR_BRAKE = 1.6      # 커서 바로 위일 때 더해지는 마찰 (/s)
ORB_ACC, ORB_ACC_LEG = 520, 0.08           # 가속 = 520 / (1 + 0.08 × 다리 수) (px/s²)
ORB_VMAX, ORB_VMAX_LEG = 380, 0.10         # 최고 속도 = 380 / (1 + 0.10 × 다리 수) (px/s)
ORB_DEADZONE = 8          # 커서가 이보다 가까우면 가속 안 함 (px)
ORB_SPRINT = 1.5          # 좌클릭을 누르는 동안 가속 배율
ORB_FACE_SPEED = 20       # 이보다 빠를 때만 눈이 움직이는 방향으로 (px/s)
BALL_TIME = 0.5           # 우클릭 BALL: 공 모양 무적 시간 (초)
BALL_FRICTION = 0.05      # BALL 동안 마찰 배율 (거의 0 → 그대로 미끄러짐)
BALL_COOL = 2.0           # BALL 재사용 대기 (초)
BALL_EYE_SPIN = 22        # BALL 동안 눈이 몸 둘레를 도는 빠르기 (rad/s)
BALL_TRAIL_GAP = 0.035    # BALL 잔상 간격 (초)
BALL_TRAIL_LIFE = 0.3     # 잔상이 사라지는 시간 (초)
BALL_TUCK = 8             # BALL 동안 다리를 몸에 붙이는 정도 (다리의 '공중 높이'로 접음)
ABILITY = {    # 능력 파츠 (PRD 7, S14): 그 파츠로 생긴 다리에 붙는다 — 색 · HUD 글
    'long': ((90, 200, 255), 'LONG'), 'spike': ((240, 70, 70), 'SPIKE'), 'mag': ((190, 120, 255), 'MAG'),
}
LONG_SCALE = 1.5          # LONG: 허벅지·종아리 길이 배율 (더 멀리 디딤)
LONG_STEP = 1.4           # LONG: 걸음 시간 배율 (대가)
SPIKE_R = 40              # SPIKE: 그 다리가 디딜 때 이 반경 안의 적을 멈춤 (px)
SPIKE_STOP = 1.5          # 멈추는 시간 (초)
MAG_R = 60                # MAG: 그 다리가 디딜 때 이 반경 안의 안 먹은 링크 하나를 끌어와 먹음 (px)
ABILITY_FX = 0.35         # 능력이 쓰일 때 퍼지는 고리 시간 (초)
CRAWLER_KINDS = ['box', 'tri', 'orb']   # 크롤러 종류 (python main.py tri / orb 로 시험)
# 해금: ('site', 사이트 id, 이름) = 그 사이트를 넘기면 (판 중간에도 바로) — PRD 원안 '스테이지 3 → △, 스테이지 5 → ○' (S15-6)
# ('any',) = 아무 크롤러로 한 판을 끝내면 / ('with', 종류) = 그 크롤러로 한 판을 끝내면 (S13 임시 규칙, 이제 안 씀)
UNLOCK = {'tri': ('site', 'shop', '쇼핑몰(스테이지 3)'), 'orb': ('site', 'mail', '메일(스테이지 5)')}
KIND_INFO = {    # 설치 마법사에 보이는 설명
    'box': {'name': '□ 사각형', 'tag': '기본형 — 걷고 달리는 크롤러',
            'lines': ['마우스 쪽으로 기어감, 좌클릭을 누르면 질주', '우클릭 WAVE: 앞으로 뛰어 돌진하는 동안 무적',
                      '다리 파츠 하나 = 마디 +1 · 다리 +2']},
    'tri': {'name': '△ 삼각형', 'tag': '돌진형 — 클릭한 곳까지 곧장',
            'lines': ['마우스는 목적지 고르기, 좌클릭하면 그 지점까지 직진', '우클릭 FOLD: 튀어 나가며 몸이 아코디언처럼 겹침 (무적)',
                      '몸은 머리가 지나간 길을 그대로 밟음']},
    'orb': {'name': '○ 원형', 'tag': '구르기형 — 관성으로 미끄러짐',
            'lines': ['커서 쪽으로 가속, 다리가 적을수록 미끄럽고 빠름', '우클릭 BALL: 다리를 붙여 공이 되어 미끄러짐 (무적)',
                      '다리 파츠 하나 = 다리 +1, 데이터가 몸 안에서 출렁']},
}
WIZ_W, WIZ_H = 860, 470   # 크롤러 설치 마법사 창 (px) — 배치·그리기는 world/wizard.py
WIZ_PREVIEW = 240         # 미리보기 칸 한 변 (px) — 설치하면 여기서 몸이 만들어짐
WIZ_BTN_W, WIZ_BTN_H = 130, 40   # 마법사 버튼 (눈이 위에 서 있으면 눌림)
WIZ_ROW_H = 38            # 구성 요소 목록 한 줄 높이 (px)
WIZ_LOAD = 1.2            # 입장: 준비 창 막대가 차는 시간 (초)
WIZ_AUTO_FINISH = 1.6      # 설치 완료 뒤 이만큼 지나면 '마침'이 저절로 차오름 (초) — 그동안 새 크롤러를 움직여 봄
WIZ_OPEN = 0.3            # 입장: 마법사 창이 커지며 열리는 시간 (초)
WIZ_STEP = 0.35           # 설치: 몸 조각(마디·다리)이 하나씩 생기는 간격 (초)
WIZ_EYE_FLY = 0.45    # 마지막에 눈이 머리로 뛰어오르는 시간 (초)
WIZ_SCATTER = 0.7     # 설치 화면에 들어올 때 옛 몸이 흩어져 사라지는 시간 (초)
STAGE_ORDER = ['wiki', 'news', 'shop', 'video', 'mail', '404', 'core']   # 한 판의 사이트 순서 (404 → 보스 코어) (data/stages/<id>.json) — 홈에서 시작해 차례로
BOSS_DEMO_ORDER = ['demo_404', 'core']   # 보스 데모 (python main.py bossdemo · 데모 exe): 짧은 404(어둠) → 가로채기 → 보스
BOSS_DEMO_PHASE = 3       # 보스 데모: 보스가 이 페이즈부터 (과부하 한 번이면 격파)
DEMO_ORDER = ['demo_wiki', 'demo_news', 'demo_shop']   # 데모 판 (python main.py demo): 사이트마다 링크 하나 → 적이 다 모인 목표 문서로 바로
ADBAR_H = 34              # 광고 바 높이 (px) — 화면 폭 전체를 가로로 막는 벽 (동영상 적, S15-3)
ADBAR_FIRST = 6.0         # 문서에 들어와서 첫 광고까지 (초)
ADBAR_PERIOD = 13.0       # 광고 간격 (초, ±20%)
ADBAR_WARN = 1.0          # 노란 점선 경고 (초) — 이 안에 줄에서 비키거나 WAVE
ADBAR_SLAM = 0.15         # 생기는 순간 (이때 겹친 마디·다리는 맞음)
ADBAR_TIME = 5.0          # 건너뛸 수 없음: 벽으로 남는 시간 (초)
ADBAR_BELOW = (60, 130)   # 크롤러 머리에서 이만큼 아래 줄을 막음 (px, 무작위) — 페이지는 아래로 내려가니 가는 길 앞
MINI_W, MINI_H = 220, 148  # 미니 플레이어 창 크기 (px) — 화면 안을 떠다니며 가장자리에 튕김
MINI_SPEED = 150          # 떠다니는 속도 (px/s)
MINI_FIRST = 3.0          # 문서에 들어와서 첫 창까지 (초)
MINI_SECOND = 25.0        # 오래 머물면 하나 더 (초)
MINI_APPEAR = 0.8         # 나타나며 깜빡이는 시간 (초) — 이 동안은 안 맞음
AUTO_CHANCE = 0.4         # 링크를 먹을 때 자동재생 카드가 뜰 확률
AUTO_TIME = 8.0           # '다음 동영상' 카운트다운 (초) — 0이 되면 엉뚱한 영상으로 끌려감
AUTO_CANCEL = 0.6         # 머리를 '취소' 칸에 이만큼 올려 두면 취소 (초)
AUTO_COOL = 8.0           # 취소·끌려간 뒤 다음 카드까지 최소 (초)
AUTO_W, AUTO_H = 300, 110 # 카드 크기 (px)
BUF_R = 100               # 버퍼링 원 반지름 (px)
BUF_FIRST = 5.0           # 첫 버퍼링까지 (초)
BUF_GROW, BUF_HOLD, BUF_SHRINK = 1.2, 4.0, 0.5   # 커짐 · 머묾 · 줄어듦 (초)
BUF_REST = 6.0            # 사라진 뒤 다음까지 (초, ±30%)
BUF_NEAR = 320            # 크롤러에서 이만큼 안의 그림 위에 생김 (px)
BUF_SLOW = 0.7            # 원 안에서 느려지는 비율 (0.7 = 30% 속도) — 링크도 안 먹힘
LIKE_FIRST = 2.5          # 쇼츠 더블탭 하트: 첫 하트까지 (초)
LIKE_PERIOD = 3.0         # 하트 간격 (초, ±20%) — 크롤러가 지금 있는 자리에
LIKE_WARN = 0.9           # 줄어드는 고리 경고 (초) — 이 안에 자리를 뜸
LIKE_POP = 0.15           # 펑 하는 순간 (이때 원 안이면 맞음)
LIKE_FADE = 0.5           # 하트가 떠오르며 사라지는 시간 (초)
LIKE_R = 48               # 하트가 맞히는 반지름 (px)
SUB_FIRST = 2.0           # 구독 단추: 처음 쉬는 시간 (초)
SUB_AIM = 0.5             # 떨어질 자리(빨간 원)를 보여 주고 뛰기까지 (초)
SUB_HOP = 0.55            # 뛰어 날아가는 시간 (초)
SUB_HOP_H = 60            # 뛰는 높이 (그리기, px)
SUB_SLAM = 0.15           # 내려찍는 순간 (이때 원 안이면 맞음)
SUB_REST = 0.6            # 내려앉은 뒤 쉬는 시간 (초)
SUB_REACH = 190           # 한 번에 뛰는 최대 거리 (px)
SUB_R = 46                # 내려찍는 원 반지름 (px)
ARRIVE_IFRAME = 1.5       # 새 문서에 들어오면 이만큼 무적 (깜빡임) — 들어오자마자 맞지 않게 (초)
SPAM_FIRST = 3.0          # 스팸 봇 무리: 첫 행렬까지 (초)
SPAM_PERIOD = 9.0         # 행렬 간격 (초, ±20%) — 동시에 오는 행렬 수는 문서 설정(spam 개수)까지
SPAM_WARN = 0.9           # 들어올 가장자리 경고 (초)
SPAM_SPEED = 165          # 봉투 속도 (px/s) — 걷기보다 조금 빠름, 질주로 따돌림
SPAM_TURN = 1.3           # 맨 앞 봉투가 도는 최대 빠르기 (rad/s) — 작을수록 크게 돌아 따돌리기 쉬움
SPAM_CHASE = 6.0          # 쫓는 시간 (초) — 그 뒤엔 곧장 나감
SPAM_GAP = 30             # 봉투 사이 간격 (px)
SPAM_MIN, SPAM_MAX = 5, 8 # 한 행렬의 봉투 수
SPAM_R = 13               # 봉투 하나가 맞히는 반지름 (px)
HOOK_PULL = 260           # 피싱 낚싯줄이 머리를 화면 밖 줄 끝 쪽으로 끄는 속도 (px/s) — 걷기보다 셈, 버티면 ×0.5
HOOK_TIME = 3.0           # 낚싯줄 게이지 (초 분량): 버티는 동안만 줄고, 안 버티면 다시 참. 0이 되면 끊김 — 시간이 지나도 안 풀림
HOOK_REFILL = 1.0         # 안 버티면 게이지가 다시 차는 빠르기 (초당, 게이지 초 단위)
HOOK_DRAIN = 1.2          # 끌려다니는 동안 먹은 링크가 하나씩 빠져나가는 간격 (초) — 7초면 5–6개
HOOK_GLIDE = 1.2          # 줄 끝이 새 목적지를 고르는 간격 (초) — 화면 밖 둘레를 따라 미끄러지듯 이동
HOOK_SWING = 900          # 한 번에 고르는 목적지 범위: 지금 자리에서 둘레를 따라 ± 이만큼 (px)
HOOK_OUT = 90             # 줄 끝이 다니는 곳: 화면 가장자리에서 이만큼 바깥 (px)
HOOK_KEEP = 30            # 끌려도 머리는 화면 가장자리에서 이만큼 안쪽까지만 (px) — 크롤러는 화면을 떠나지 않음
HOOK_RESIST_COS = 0.3     # 커서가 당기는 반대쪽(각도 차 cos가 이보다 큼)에 있으면 버팀
HOOK_RESIST_RATE = 1.0    # 반대로 걸으면 게이지가 초당 이만큼 줄어듦 (3초)
HOOK_DASH_RATE = 2.5      # 반대로 질주(좌클릭)·돌진·BALL이면 초당 이만큼 (1.2초)
HOOK_GLIDE_SPEED = 420    # 줄 끝이 둘레를 따라 움직이는 최대 속도 (px/s)
HOVER_R = 90              # 머리가 링크에서 이만큼 안이면 링크 위에 주소 말풍선 (px) — 피싱 알아보기
STATUS_H = 24             # 왼쪽 아래 링크 주소 표시줄 높이 (px) — 다리·머리 아래 링크의 주소 (메일 사이트)
BOMB_FIRST = 3.0          # 첨부파일 폭탄: 첫 실행까지 (초)
BOMB_REST = 6.0           # 터진 뒤 다음 실행까지 (초, ±20%)
BOMB_ARM = 1.4            # 실행 게이지가 차는 경고 (초) — 범위 원이 깜빡임
BOMB_SPEED = 260          # 충격파 고리가 퍼지는 속도 (px/s)
BOMB_MAX = 460            # 고리가 퍼지는 최대 반지름 (px)
BOMB_BAND = 18            # 고리 두께 (px) — 이 띠에 닿으면 맞음, WAVE로 뛰어넘음
DARK_CELL = 8             # 암흑 모드: 어둡기를 정하는 칸 크기 (px) — 작을수록 부드럽고 무거움 (8px에서 프레임 약 8ms)
DARK_FOOT_R = 60          # 발마다 보이는 반지름 (px) — PRD 10.1 스테이지 6
DARK_HEAD_R = 42          # 머리 둘레 보이는 반지름 (px)
DARK_SOFT = 0.45          # 반지름의 이 비율 안은 완전히 밝고, 바깥으로 서서히 어두워짐
DARK_FLASH_R = 130        # 착지 섬광 반지름 (px)
DARK_FLASH_T = 0.35       # 착지 섬광이 줄어드는 시간 (초)
DARK_ALPHA = 0.97         # 가장 어두운 곳의 어둡기 (1 = 완전히 까맘)
DARK_STEPS = 8            # 어둡기 단계 수 (같은 단계끼리 이어 그림)
DARK_LINK_GLOW = 0.22     # 어둠 속 파란 링크가 비치는 밝기
DARK_FADE_TIME = 9.0      # 꺼져 가는 빛(S20): 빛이 처음 크기에서 가장 작게 줄어드는 시간 (초)
DARK_FADE_MIN = 0.3       # 가장 작을 때 빛 반지름 배율
DARK_FADE_FEED = 0.45     # 링크 하나를 먹을 때 되찾는 빛 (배율)
DELETED_BAR_TOP = 96      # 삭제된 문서 띠: 페이지 맨 위에서 이만큼 아래 (머리글 바로 밑, px)
DELETED_BAR_H = 34        # 띠 높이 (px)
DELETED_GLITCH = 0.18     # 지직 줄 모양이 바뀌는 간격 (초)
BOSS_Y = 350              # 보스 코어 가운데 y (아레나 페이지 월드 좌표)
BOSS_R = 70               # 코어 몸통 반지름 (px) — 벽
BOSS_FIRST = 2.5          # 아레나에 들어와서 첫 발사까지 (초)
BOSS_FIRE = 3.0           # 퍼뜨리기 간격 (초, PRD 15) — 페이즈마다 25%씩 짧아짐
BOSS_WARN = 0.6           # 쏘기 전 방향 경고 (초)
BOSS_SPREAD = 16          # 퍼뜨리기(자물쇠 고리) 탄 수 — 페이즈마다 +2. 열린 노드 쪽만 틈
SPREAD_GAP = (1.0, 0.8, 0.62)   # 노드 쪽 틈 너비 (라디안, 페이즈 1·2·3) — 좁아질수록 정확히 길을 타야 함
BOSS_BURST = 3            # 페이즈 2+: 크롤러를 노린 연사 수
BOSS_BURST_GAP = 0.3      # 연사 간격 (초)
BOSS_HOVER = 9            # 보스가 떠서 위아래로 출렁이는 폭 (px) — 가만히 있어도 둥실 (입체감)
BOSS_SWAY = 5             # 둥실 떠 있을 때 좌우로 흔들리는 폭 (px)
BOSS_SLAB = 14            # 마름모 방패의 두께 (아래로 보이는 옆면, px)
BOSS_RING_TILT = 1.15     # 둘레 고리가 기운 각도 (rad) — 대각으로 도는 원 두 개
BOSS_TRAIL_LIFE = 0.5     # 움직일 때 잔상이 남는 시간 (초)
BOSS_TRAIL_SPEED = 20     # 이보다 빨리 움직이면 잔상을 남김 (px/s)
BOSS_TRAIL_GAP = 0.045    # 잔상 간격 (초)
BOSS_JELLY = (260, 9)     # 몸 출렁임 용수철 (단단함, 감쇠) — 맞거나 쏠 때 탱글
EYE_SPRING = (210, 11)    # 눈동자 용수철 (단단함, 감쇠) — 크롤러를 쫓다 지나쳐 되돌아오는 쫀득함
EYE_LOOK = 0.26           # 눈의 흰 갈림선이 움직이는 최대 거리 (몸 반지름 배수)
ORB_SPRING = (55, 8)      # 공전체 하나하나가 제 궤도 자리를 따라가는 용수철 (단단함, 감쇠) — 보스가 움직이면 뒤처져 따라옴
ORB_FOLLOW = 2.2          # 궤도면이 바라보는(움직이는) 방향으로 돌아가는 빠르기 (매 초 남은 각의 배수)
ORB_SCATTER = (150, 320)  # 대열이 흩어질 때 공전체가 튀어 나가는 속도 (px/s)
ORB_TILT = (0.7, 1.35)    # 새 궤도를 만들 때 고리가 기우는 각 (rad, 무작위)
ORB_REFORM_TURN = 1.2     # 바라보는 방향이 이만큼(rad) 바뀌면 대열을 흩고 새 궤도
ORB_REFORM_GAP = 1.5      # 새 궤도를 만든 뒤 다시 만들 수 있기까지 (초)
BARREL_GAP = (26, 70)     # 빔을 모을 때(S20) 두 고리가 코어 가장자리에서 발사 방향으로 나가는 거리 (px) — 포신처럼
BARREL_R = (0.55, 0.38)   # 그때 고리 반지름 (BOSS_R의 배수) — 좁게 모임
BARREL_TILT = 1.2         # 그때 고리가 눕는 각 (rad) — 빔과 직각인 원을 비스듬히 봄
BARREL_STIFF = 6.0        # 그때 공전체가 자리를 따라가는 용수철을 이만큼 단단히
BARREL_SPIN = 9.0         # 다 모았을 때 회전이 이만큼 더 빨라짐 (배수, 모은 정도의 제곱만큼)
SHELL_OPEN = 20           # 외피가 활짝 열릴 때 바깥으로 밀려나는 거리 (px)
SHELL_SPRING = (90, 11)   # 외피 열고 닫힘 용수철 (단단함, 감쇠) — 닫힐 때 살짝 튕김
SHELL_BREATHE = 0.9       # 평소 숨 쉬듯 살짝 열리는 빠르기 (rad/s)
EYE_BLINK = 0.16          # 깜빡임 시간 (초)
EYE_BLINK_GAP = (2.0, 4.5)   # 깜빡임 간격 (초, 무작위)
INTRO_RETRY_SPEED = 2.5   # 다시 크롤링으로 보스를 다시 할 때 등장 연출 빠르기 (배)
BOSS_SPEEDUP = 0.25       # 페이즈마다 탄 속도 +25%
BOSSCAM_ZOOM = 1.08       # 보스 카메라 기본 배율 — 살짝 당겨 두어 초점 이동·흔들림 여백
BOSSCAM_CHARGE_ZOOM = 1.17   # 레이저 기를 모으는 동안 점점 이 배율까지 다가감
BOSSCAM_LOCK_ZOOM = 1.22  # 쏘기 직전 (가장 가까이)
BOSSCAM_FIRE_ZOOM = 0.84  # 빔을 쏘는 순간 원래 화면보다 확 뒤로 빠짐 (바깥은 아레나 바닥이 이어짐)
BOSSCAM_FIRE_HOLD = 0.88  # 쏘는 동안 머무는 배율 — 꺼지면 다시 부드럽게 돌아옴
BOSSCAM_LEAN = 0.3        # 초점: 코어에서 크롤러 쪽으로 이 비율만큼 (0 = 코어, 1 = 크롤러)
BOSSCAM_SMOOTH = 3.0      # 카메라가 따라가는 부드러움 (매 초 남은 거리의 이 배수)
BOSSCAM_QUAKE_DECAY = 5.0 # 흔들림이 줄어드는 빠르기 (매 초 이 배수만큼)
QUAKE_SPREAD = 4          # 퍼뜨리기 발사 흔들림 (px)
QUAKE_ZONE = 7            # 격리 구역 펑 흔들림 (px)
QUAKE_BEAM = 30           # 빔 발사 순간 흔들림 (px)
QUAKE_BEAM_HOLD = 9       # 빔을 쏘는 동안 계속되는 떨림 (px)
BEAM_GLARE = 0.35         # 빔 순간 화면 번쩍임이 사라지는 시간 (초)
BEAM_GLARE_ALPHA = 0.12   # 그 번쩍임 세기 (높으면 화면이 뿌옇게 바램)
GLOW_LINE_LAYERS = ((7.0, 0.035), (4.5, 0.06), (3.0, 0.1), (2.0, 0.16), (1.3, 0.25))   # 빛줄기 번짐 겹 (굵기 배수, 밝기 배수)
GLOW_DOT_GAIN = 1.1       # 빛덩이 밝기 배율 (빛 텍스처 한 장)
GLOW_DOT_LAYERS = ((1.0, 0.04), (0.7, 0.07), (0.45, 0.13), (0.25, 0.3), (0.12, 0.6))     # 빛덩이 겹 (반지름 배수, 밝기 배수)
CHARGE_RATE = 45           # 기 모으기 빛 입자가 생기는 수 (초당, 쏘기 직전엔 두 배)
CHARGE_FROM = (60, 170)    # 입자가 생기는 거리 (총구에서, px)
CHARGE_ACCEL = 900         # 입자가 빨려 들어가는 가속 (px/s²)
BOSS_PANEL_Y = 12         # 보스 패널(이름·보호 단계) 화면 y — 아래 가운데에 고정
BOSS_FLASH = 0.3          # 코어가 하얗게 번쩍이는 시간 (초)
BOSS_ATTACKS = [['spread', 'beam'],                               # 페이즈 1 — 차례로 하나씩
                ['spread', 'beam', 'burst', 'zone'],              # 페이즈 2
                ['spread', 'vaccine', 'beam', 'zone', 'burst']]   # 페이즈 3
BEAM_AIM = 1.3            # 조준 레이저: 조준점이 크롤러를 따라오는 시간 (초)
BEAM_FOLLOW = 3.0         # 조준점이 따라오는 빠르기 (매 초 남은 거리의 이 배수)
BEAM_LOCK = 0.45          # 잠김 — 조준점 멈춤, 가는 선 깜빡임 (초): 이때 비키면 피함
BEAM_FIRE = 0.9           # 빔이 나가 있는 시간 (초) — 이 동안 닿으면 맞음
BEAM_FADE = 0.55          # 깜빡이며 꺼지는 시간 (초) — 이때는 안 맞음
BEAM_W = 40               # 빔 굵기 (px)
ZONE_WARN = 0.9           # 격리 구역: 크롤러 자리에 고리가 줄어드는 경고 (초)
ZONE_POP = 0.15           # 펑 (이때 원 안이면 맞음)
ZONE_R = 64               # 격리 구역 반지름 (px)
BOSS_VACCINES = 2         # 백신 프로그램 소환 수 (쇼핑몰 캡차의 백신 재사용 — 흔들리다 멈춰 떨고 찌름)
BOSS_VAC_LIFE = 9.0       # 소환된 백신이 머무는 시간 (초)
SHOT_SPEED = 160          # 격리 탄 속도 (px/s, PRD 15)
SHOT_TURN_R = 330         # 자물쇠 탄이 코어에서 나갔다가 멈추는 거리 (px) — 노드는 이보다 멀리 있어 노드 위는 안전
SHOT_HOLD = 0.35          # 멈칫하는 시간 (초) — 빨갛게 깜빡인 뒤 코어로 돌아옴
BOSS_MOVE_FIRST = 2.0     # 보스 움직임: 처음 움직이기까지 (초)
BOSS_MOVE_GAP = 3.5       # 새 목적지를 고르는 간격 (초, ±20%)
BOSS_ROAM = (230, 110)    # 집(가운데) 둘레 타원 반지름 (가로, 세로 px) — 이 안에서만 움직임
BOSS_GLIDE = 1.2          # 목적지로 미끄러지는 빠르기 (매 초 남은 거리의 이 배수)
PORTAL_SITES = ['wiki', 'news', 'shop', 'video', 'mail']   # 보스 아레나 구멍 속에 보일 문서를 가져올 사이트
PORTAL_FIRST = 1.0        # 아레나에 들어와서 첫 구멍까지 (초)
PORTAL_GAP = 2.4          # 구멍이 새로 열리는 간격 (초, ±20%)
PORTAL_MAX = 4            # 동시에 열려 있는 구멍 수
PORTAL_R = (120, 220)     # 구멍이 벌어지는 반지름 범위 (px, 구멍마다 무작위)
PORTAL_GROW = 1.6         # 그만큼 벌어지는 시간 (초)
PORTAL_CREEP = 6          # 그 뒤에도 계속 커지는 빠르기 (px/s)
PORTAL_LIFE = (4.0, 13.0) # 구멍이 머무는 시간 범위 (초, 무작위) — 반짝 열렸다 닫히는 것부터 오래 머무는 것까지
PORTAL_EMPTY_CLOSE = 1.5  # 안에 보이는 링크를 다 먹고 이만큼 지나면 일찍 닫힘 (초)
PORTAL_CLOSE = 0.7        # 닫히는 시간 (초)
PORTAL_AREA = ((180, 1100), (120, 600))   # 구멍 가운데가 생길 수 있는 범위 (아레나 월드 x, y)
OVERLOAD_BITS = (5, 6, 7) # 페이즈마다 구멍 속 링크를 이만큼 먹으면 노란 과부하 링크가 생김
OVERLOAD_TEXT = 'overload.exe'   # 노란 과부하 링크 글
OVERLOAD_RUN = 2.6        # overload.exe 실행 시간 (초) — 그동안 코어가 공격을 멈추고 떨며 피격이 점점 잦아짐
OVERLOAD_TIME = 1.0       # 실행이 끝난 큰 한 방 뒤 여운 (초) — 그다음 도망·격파
OVERLOAD_HIT_GAP = 0.45   # 실행 중 피격 간격 (초) — 끝으로 갈수록 짧아짐
OVERLOAD_JITTER = 7       # 실행 중 코어 떨림 폭 (px, 점점 커짐)
QUAKE_HIT = 9             # 코어 피격 흔들림 (px)
HIT_SPARK_LIFE = 0.4      # 피격 불꽃 수명 (초)
QUAKE_OVERLOAD = 34       # 과부하 흔들림 (px)
INTRO_DARK = 2.6       # 보스 등장: 완전히 어두운 시간 (초) — 코어 자리에 빨간 스캔 선만
INTRO_LIGHT = 5.4      # 이때까지 불이 서서히 들어옴 (초)
INTRO_NAME = 6.2       # 이때 보스 이름이 오류 글씨로 쾅 (초)
INTRO_TIME = 10.0      # 등장 연출 끝 (초) — 그다음 공격 시작
INTRO_ZOOM = 1.75         # 등장 처음 카메라 배율 (코어에 바짝) → 끝에 BOSSCAM_ZOOM으로 천천히 빠짐
INTRO_DRIFT = 60          # 등장 처음 카메라가 코어보다 이만큼 위에서 내려다봄 (px)
QUAKE_INTRO = 26          # 이름이 찍힐 때 흔들림 (px)
HIJACK_AT = 0.63          # 보스 직전 전송: 막대가 이 비율에서 멈춤
HIJACK_STALL = 2.0     # 멈춘 채 '응답 없음'으로 버티는 시간 (초)
HIJACK_BEEP = 0.5         # 오류 창이 떠 있는 동안 삑삑 간격 (초)
HIJACK_ERROR = 3.2     # 오류 창이 뜨고 지직거리다 화면이 넘어가기까지 (초)
FLOOR_TILE = 80           # 아레나 바닥 체크무늬 타일 (px)
FLOOR_PLATE = 240         # 금속 바닥판 크기 (px)
FLOOR_TRACE_END = 150     # 회로 선이 코어에서 이만큼 앞에서 멈춤 (px)
FLOOR_HAZARD_R = 118      # 코어 둘레 경고 띠 반지름 (px)
FLOOR_PULSE_SPEED = 170   # 회로 선을 따라 흐르는 빛 펄스 속도 (px/s)
ESCAPE_TIME = 1.3         # 과부하 뒤 코어가 빨간 패킷으로 쪼그라들어 숨는 연출 (초) — 끝나면 추격 페이지로
REBUILD_TIME = 1.4        # 추격 뒤 아레나로 돌아오면 조각이 모여 다시 조립되는 연출 (초) — 그동안 공격 없음
DEFEAT_TIME = 2.6         # 격파 연출 (초) — 끝나면 탈출 창 (마지막 사이트 → 깔때기)
# 페이즈 1·2 뒤 추격 경로 (S20: 페이즈마다 여러 갈래 중 하나를 무작위로) — 경로 = 지나갈 문서들, 문서의 trail(빨간 링크)이 다음 문서를
# 가리키고 마지막 문서의 trail은 아레나(antivirus.core). 문서는 data/pages/core/, 적 배치는 data/stages/core.json
CHASE_ROUTES = (
    (('삭제된 백업 · 격리 로그', '삭제된 백업 · 임시 파일'),
     ('삭제된 백업 · 지운 영상', '삭제된 백업 · 반품 창고'),
     ('삭제된 백업 · 보낸 편지', '삭제된 백업 · 지난 호외')),
    (('삭제된 백업 · 캐시 조각', '삭제된 백업 · 검역소', '삭제된 백업 · 복구 지점'),
     ('삭제된 백업 · 빈 장바구니', '삭제된 백업 · 끊긴 생방송', '삭제된 백업 · 옛 판본'),
     ('삭제된 백업 · 수신 거부', '삭제된 백업 · 깨진 위키', '삭제된 백업 · 마지막 속보')),
)
EYE_FIRST = 2.5           # 추격 페이지의 보스 눈: 첫 등장까지 (초)
EYE_GAP = 4.5             # 다음 눈까지 (초, ±20%)
EYE_DIST = 260            # 크롤러에게서 이만큼 떨어진 곳에 뜸 (px)
EYE_OPEN = 0.9            # 눈이 떠지는 경고 (초) — 다 뜨면 쏨
EYE_STAY = 0.8            # 쏜 뒤 감기까지 (초)
EYE_SHOTS = 5             # 부채꼴 탄 수
EYE_FAN = 0.22            # 탄 사이 각도 (라디안)
BOSS_PHASES = 3           # 과부하 3번 = 격파
SHOT_R = 8                # 격리 탄 반지름 (px)
SOUND_CHANNELS = 32       # 소리 채널 수 (배경음 층 + 동시에 나는 효과음)
BGM_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'sounds', 'bgm')   # 배경음 층 .wav (tools/make_music.py가 만듦)
SFX_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'sounds', 'sfx')   # 효과음 .wav (tools/make_sfx.py가 만듦)
BGM_LAYERS = ['pad', 'bass', 'arp', 'drums', 'lead', 'counter', 'glitch', 'dark', 'boss', 'boss_lead', 'boss_drive']   # 배경음 층 (같은 키·템포·길이 — 한꺼번에 재생)
BGM_LEVEL = {'pad': 0.55, 'bass': 0.6, 'arp': 0.35, 'drums': 0.55, 'lead': 0.45, 'counter': 0.35, 'glitch': 0.3,
             'dark': 0.7, 'boss': 0.6, 'boss_lead': 0.5, 'boss_drive': 0.45}            # 층마다 소리 크기 (0~1) — 섞였을 때 어울리게
BGM_VOLUME = 0.8          # 배경음 전체 크기
BGM_START = ['pad']       # 게임을 켰을 때 층
BGM_SITES = {             # 장소마다 켤 층 — 사이트 순서대로 하나씩 쌓임 (같은 키·템포라 자연스럽게 이어짐)
    'home': ['pad'],
    'wiki': ['pad', 'bass', 'arp'],
    'news': ['pad', 'bass', 'arp', 'drums'],
    'shop': ['pad', 'bass', 'arp', 'drums', 'lead'],
    'video': ['pad', 'bass', 'arp', 'drums', 'lead', 'counter'],
    'mail': ['pad', 'bass', 'arp', 'drums', 'lead', 'counter', 'glitch'],
    '404': ['dark'],
    'final': ['pad'],
}
BGM_BOSS = [['pad', 'bass', 'drums', 'counter', 'boss'],                              # 보스 파트 1
            ['pad', 'bass', 'drums', 'counter', 'boss', 'boss_lead'],                 # 파트 2 (첫 추격에서 돌아오면)
            ['pad', 'bass', 'arp', 'drums', 'counter', 'boss', 'boss_lead', 'boss_drive']]   # 파트 3
BGM_DARK = ['dark']       # 보스 등장 어둠 · 도망 · 추격 페이지
BGM_BURST = 0.08          # 어둠에서 돌아오는 순간·이름이 찍히는 순간 층이 들어오는 시간 (초) — '확'
BGM_DROP = 0.7            # 도망칠 때 어둠으로 가라앉는 시간 (초)
BGM_REST = ['pad']        # 스테이지를 넘어가는 전송 창·ESC 일시정지: 첫 층만 남김
BGM_PAUSE_FADE = 0.5      # 일시정지할 때 층이 빠지는 시간 (초)
BGM_FADE = 2.0            # 층이 켜지고 꺼지는 시간 (초)
STEP_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'sounds', 'step')   # 착지음 .wav (make_sfx.py)
STEP_VOLUME = 0.15        # 착지음 크기 (효과음 크기에 곱함) — 배경음 밑에 은은하게
STEP_GAP = 0.1            # 착지음 사이 최소 간격 (초) — 다리가 많아도 귀가 아프지 않게
SFX_GAP = 0.05            # 같은 효과음 사이 최소 간격 (초)
SFX_VOLUME = 0.8          # 효과음 전체 크기
HOME_LEFT = 72            # 홈: 왼쪽 칸 x (로고·본문)
HOME_LEFT_W = 560         # 홈: 왼쪽 칸 폭
HOME_TITLE_TOP = 40       # 홈: 로고 위쪽 여백 (px)
HOME_PLAIN_SIZE = 18      # 홈 메뉴 문장에서 링크가 아닌 하얀 글 크기 (링크는 23)
HOME_MENU_GAP = 20        # 홈 메뉴 문장 사이 간격 (px)
HOME_BLOCK = 16           # 홈 로고 'CRAWL' 블록 크기 (px)
HOME_EXE_BLOCK = 8        # 홈 로고 '.EXE' 블록 크기 (px)
HOME_BLOCK_GAP = 2        # 로고 블록 사이 (px)
HOME_BITTEN = 0.06        # 처음부터 먹힌 채인 로고 블록 비율
HOME_REGROW = (4.0, 7.0)  # 먹힌 로고 블록이 다시 자라기까지 (초, 무작위)
HOME_GROW_TIME = 0.35     # 다시 자라며 튀어나오는 시간 (초)
HOME_CRUMBS = 7           # 블록 하나 먹을 때 튀는 부스러기 수
HOME_KICK_R = 60          # 블록을 먹을 때 둘레 블록이 움찔하는 거리 (px)
HOME_SWEEP = 3.5          # 로고 위를 빛줄기가 한 번 지나가는 주기 (초)
HOME_STACK_X = 676        # 홈 오른쪽 사이트 창 더미: 맨 앞 창 x
HOME_STACK_W = 544        # 창 폭 (창 속 페이지는 이 폭에 맞춰 줄임)
HOME_STACK_TOP = 66       # 맨 뒤 창 위쪽 여백 (px)
HOME_STACK_STEP = 42      # 창 사이 세로 간격 = 뒤 창 제목줄이 보이는 높이 (px)
HOME_STACK_SLOTS = 6      # 한 번에 보이는 창 수
HOME_BAR_H = 26           # 창 제목줄 높이
HOME_CYCLE = 4.5          # 맨 앞 창이 바뀌는 주기 (초)
HOME_SWAP = 0.7           # 창이 바뀌는 움직임 시간 (초)
HOME_SCROLL = 60          # 맨 앞 창 속 페이지가 내려가는 속도 (px/초, 원래 크기 기준)
SHORT_H = 450             # 쇼츠 카드 높이 (px, 9:16) — 화면에 카드 하나가 가운데
SHORT_W = SHORT_H * 9 // 16
SHORT_GAP = 24            # 카드 사이 틈 (px). 한 번 넘길 때 SHORT_H + SHORT_GAP만큼 → 화면 아래쪽 (보이는 창 − 넘김) px만 안전
SHORT_PLAY = 6.0          # 카드 하나가 재생되는 시간 (초) — 재생 막대가 다 차면 다음 카드로 넘어감
SHORT_SWIPE = 0.6         # 넘어가는 시간 (초). 그동안 화면 위쪽 가장자리가 내려오며 몸을 밀어냄
SHORT_CUT_GAP = 0.25      # 위쪽 가장자리에 눌린 다리가 잘리는 간격 (초) — 한 번 스치면 하나, 오래 눌리면 여럿
SHORT_WARN = 1.2          # 넘어가기 이만큼 전부터 재생 막대·화면 위쪽이 빨갛게 깜빡임 (초)
SHORT_BAR_COLOR = (255, 0, 51)   # 쇼츠 재생 막대 (빨강)

# 호버 (S20) — 크롤러 머리가 올라가면 실제 웹의 마우스 호버처럼 반응 (world/stage.py Page.draw_hovers)
HOVER_MARGIN = 6          # 머리가 이만큼 밖에 있어도 올라간 것으로 (px)
HOVER_FADE = 0.16         # 켜지고 꺼지는 시간 (초)
HOVER_PAD = 8             # 카드 강조 바탕이 카드보다 넓은 만큼 (px)
HOVER_R = 12              # 카드 강조 바탕 모서리 반지름 (px)
HOVER_RISE = 14           # 플레이어 조작 줄이 아래에서 올라오는 거리 (px)
HOVER_SHADE_H = 90        # 플레이어 아래쪽 그늘 높이 (px)
HOVER_SHADE_STEPS = 6     # 그늘을 몇 줄로 나눠 진하기를 바꿀지
HOVER_SHINE = 0.12        # 링크 카드 사진이 밝아지는 정도 (흰색을 이만큼 덮음)
ZOOM_LENS = 0.4           # 상품 사진 확대: 확대 상자가 사진의 이만큼 (옆 창에 1 / 0.4 = 2.5배로)

START_SAFE_KINDS = ['deal']   # 사이트 첫 문서에도 남기는 것 (적이 아닌 보너스: 타임딜)
PAGE_TRIAL_H = 100000     # 문서 높이를 재려고 한 번 배치해 보는 임시 높이
PAGE_BOTTOM_PAD = 60      # 문서 바닥글 아래 여백
SPAWN_FROM_TOP = 140      # 시작 위치: 문서 맨 위에서 이만큼 아래 (가운데)
WIKI_HEADER_H = 56        # 맨 위 머리글(로고·검색창) 높이
WIKI_TOC_X = 24           # 왼쪽 목차 x
WIKI_CONTENT_X = 240      # 본문 왼쪽 x
WIKI_CONTENT_W = 900      # 본문 폭
WIKI_LINE_H = 22          # 본문 줄 높이 (14px × 1.6)
WIKI_FONT_BODY = 14       # 본문 글자
WIKI_FONT_SMALL = 12      # 캡션·각주·바닥글
WIKI_FONT_REF = 10        # 각주 번호 [1]
WIKI_FONT_H2 = 22         # 큰 소제목
WIKI_FONT_H3 = 16         # 작은 소제목
WIKI_FONT_TITLE = 28      # 문서 제목

# ── 다리 (PRD 5.2) ────────────────────
# 다리마다 아래 범위에서 무작위로 정해지는 개성 (실행할 때마다 걸음새가 다름)
LEG_L1_RANGE = (15, 24)          # 허벅지 길이
LEG_L2_RANGE = (17, 30)          # 종아리 길이
LEG_REACH_RANGE = (0.62, 0.78)   # 이상적 발 거리 = (L1+L2) × 이 값
LEG_THRESHOLD_RANGE = (11, 20)   # 임계 거리: 발이 이상적 위치에서 이만큼 벗어나면 걸음
LEG_STEP_TIME_RANGE = (0.07, 0.13)  # 한 걸음 시간 (초)
LEG_TILT_RANDOM = 0.14           # 다리 기울기 무작위 ± (rad, 약 8°)
LEG_TILT = 0.35           # 다리 기울기 (rad, 약 20°): 머리 쪽 다리는 앞으로, 꼬리 쪽은 뒤로
LEG_LEAD = 0.08           # 이상적 위치를 이동 속도 × 이 시간만큼 앞에 (앞으로 미리 딛기)
LEG_TELEPORT = 5          # 임계 거리의 이 배수보다 멀어지면 걷지 않고 바로 옮김 (순간이동 등)
LEG_LIFT = 6              # 걸음 중 발을 들어 올리는 최대 높이 (px)
KNEE_SIDE = 0.6           # 무릎이 솟는 방향: 0 = 바로 위, 클수록 앞/뒤 꺾임 쪽으로 기울어짐 (rad, 약 35°)
KNEE_STYLE = 'centipede'  # 'centipede' 지네형: 모든 무릎이 뒤로 / 'spider' 거미형: 머리 쪽 다리만 무릎이 앞으로
LEG_MAX_STRETCH = 0.97    # 다리를 (L1+L2)의 이 비율까지만 편다 — 발이 더 멀어지면 바로 걸음, 못 걸으면 끌려옴
LEG_TUCK = 0.35           # 걸음 중 다리 오므리기: 걸음 한가운데서 어깨~발 거리를 이 비율만큼 줄임 (무릎이 접혔다 펴짐)
LEG_WIDTH = 2             # 허벅지 선 두께
LEG_WIDTH_SHIN = 1        # 종아리 선 두께
LEG_JOINT = 3             # 무릎 관절 점 크기
COLOR_LEG = (205, 210, 220)   # 다리 색

# ── 카메라 (PRD 10.2) ─────────────────
CAM_DEADZONE = 0.4        # 화면 가운데 이 비율 구간에서는 카메라가 움직이지 않음
CAM_SMOOTH = 6            # 따라가는 부드러움: 매 초 남은 거리의 이 배수만큼 (클수록 빨리 붙음)

# ── HUD 스크롤바 (PRD 10.4) ───────────
SCROLL_W = 12             # 스크롤바 폭 (화면 오른쪽 끝)
SCROLL_PAD = 2            # 막대와 트랙 사이 여백
SCROLL_MIN_THUMB = 24     # 막대 최소 길이 (아주 긴 페이지에서도 보이게)
SCROLL_TRACK = (28, 31, 36)    # 트랙 색
SCROLL_THUMB = (110, 116, 126) # 막대 색

# ── HUD 브라우저 띠 (PRD 12) ──────────
# 화면 맨 위 한 줄. 사이트가 바뀌어도 모양이 같은 '크롤러의 브라우저' — 페이지는 이 띠 아래로 보인다
HUD_BAR_H = 36            # 띠 높이 (이만큼 페이지가 보이는 창이 줄어듦)
HUD_BAR_BG = (24, 26, 30)       # 띠 바탕 (사이트 색과 상관없이 고정)
HUD_BAR_LINE = (58, 62, 70)     # 띠 아래 경계선, 입력칸 테두리
HUD_FIELD_BG = (12, 14, 17)     # 주소칸·목표칸 안쪽
HUD_FIELD_H = 24          # 입력칸 높이
HUD_FONT = 14             # 띠 글자
HUD_URL_X, HUD_URL_W = 118, 430       # 주소칸 위치·폭
HUD_GOAL_X, HUD_GOAL_W = 562, 210     # 목표칸 위치·폭
HUD_LABEL = (130, 136, 148)     # 이름표 글자 (crawl://, 방문 등)
HUD_DONE = COLOR_GREEN    # 채운 조건 (방문 수·이 문서 수집 수)
DEBUG_PANEL_TOP = HUD_BAR_H + 8   # F1 수치 판을 띠 아래부터 그림

# ── 몸통 공통 (PRD 5.1) ───────────────
SEG_SPACING = 19          # 마디 사이 거리

# ── 그리기 ────────────────────────────
CIRCLE_SIDES = 24         # 원 윤곽을 몇 개의 선으로 근사할지
FONT_SIZE = 14            # 디버그 글자 크기
FONT_UI_PATH = r'C:\Windows\Fonts\malgun.ttf'      # 맑은 고딕 — 없으면 pico2d 기본 글꼴로 대체
FONT_BOLD_PATH = r'C:\Windows\Fonts\malgunbd.ttf'  # 맑은 고딕 굵게

# ── 경로 ──────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))     # crawl/ 폴더 (어디서 실행해도 같은 경로)
IMAGE_DIR = os.path.join(BASE_DIR, 'assets', 'images')
PAGE_DIR = os.path.join(BASE_DIR, 'data', 'pages')       # 페이지 문서(글) JSON
STAGE_DIR = os.path.join(BASE_DIR, 'data', 'stages')     # 스테이지 배치 JSON (PRD 11.2)
FROZEN = getattr(sys, 'frozen', False)                    # exe로 빌드해 실행 중인지 (PyInstaller — tools/build_exe.py)
SAVE_PATH = os.path.join(BASE_DIR, 'data', 'save.json')  # 저장 (최고 점수·해금·마지막 크롤러) — git 제외
if FROZEN:
    SAVE_PATH = os.path.join(os.path.dirname(sys.executable), 'save.json')   # exe: 실행 파일 옆에 (그림·소리는 exe 안쪽 폴더에서 읽음)

# ── 웹(브라우저, web 브랜치) 버전에서만 바꾸는 값 — 폰에서도 돌게 가볍게 ──
WEB = sys.platform == 'emscripten' or bool(os.environ.get('CRAWL_WEB'))
if WEB:
    DARK_CELL = 16        # 암흑 모드 칸을 크게 (계산 4배 줄임)
    HOME_SCROLL = 0       # 홈 맨 앞 사이트 창 스크롤 끔 (매 프레임 페이지 전체를 다시 그려 폰에서 느림)
    PORTAL_POOL = 16      # 보스 구멍에 보여 줄 문서 수 (데스크톱은 전부 — 등장 동안 하나씩 준비하는 게 폰엔 무거움)
    PORTAL_PREP_EVERY = 4 # 등장 동안 이 프레임마다 한 문서씩 준비
    PORTAL_REDRAW_EVERY = 6   # 보스 구멍 속 페이지를 다시 그리는 간격 (프레임) — 링크를 먹은 뒤 색이 바래는 동안
    BOSSCAM_ZOOM = 1.0    # 보스 카메라 기본 배율 1 (화면 전체를 매 프레임 늘리지 않게 — 기 모으기·발사 때만 당기고 빠짐)

# 터치 조작 (ui/touch.py) — 화면 좌표 (1280×720, y 위로)
TOUCH_STICK_R = 95        # 조이스틱 반지름 (px)
TOUCH_STICK_HOME = (170, 150)   # 조이스틱을 잡지 않았을 때 보이는 자리
TOUCH_STICK_AREA = 0.5    # 화면 왼쪽 이 비율 안을 대면 조이스틱
TOUCH_DEAD = 0.15         # 가운데 이 비율 안은 안 민 것으로
TOUCH_REACH = 170         # 끝까지 밀었을 때 목표점이 크롤러 앞으로 떨어지는 거리 (px) — 덜 밀면 가까이 → 천천히
TOUCH_DASH = (1160, 310)  # [대쉬] 버튼 가운데 — [달리기] 바로 위
TOUCH_DASH_R = 72
TOUCH_RUN = (1160, 140)   # [달리기] 버튼 가운데 (오른쪽 아래, 엄지가 쉬는 자리)
TOUCH_RUN_R = 58
TOUCH_PAUSE = (1212, 640) # [II] 일시정지 버튼 (주소 띠를 톡 해도 됨)
TOUCH_PAUSE_R = 28
TOUCH_LOGO_W = 260         # 위쪽 띠 왼쪽 'CRAWL.EXE' 둘레 폭 — 길게 누르면 디버그 메뉴
TOUCH_LOGO_H = 80          # 그 높이 (위쪽 띠보다 조금 아래까지)
TOUCH_LOGO_HOLD = 0.8     # 디버그 메뉴를 여는 길게 누르기 (초)
TOUCH_EDGE = 24           # 조이스틱 조준점이 화면 가장자리에서 이만큼 안쪽까지만 (크롤러가 화면 밖으로 안 나감)
