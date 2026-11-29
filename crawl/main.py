# CRAWL.EXE 시작점 — 창을 열고 play_mode로 게임 루프 실행
# 보통은 crawl://home에서 시작. 개발용: python main.py news (사이트부터), python main.py tri / orb (△ 삼각형·○ 원형으로)
import sys

from pico2d import open_canvas, close_canvas, hide_lattice

import config
import game_framework
from modes import play_mode
from ui import draw
import sound

open_canvas(config.SCREEN_W, config.SCREEN_H, sync=config.VSYNC)
hide_lattice()   # pico2d 기본 격자 끄기
draw.load()   # 이미지는 창이 열린 뒤에만 읽을 수 있다
sound.load()  # 소리도 창(오디오)이 열린 뒤에 — 배경음 층을 소리 0으로 한꺼번에 틀어 둠
try:
    # 인자: 사이트 이름(또는 home·demo)과 크롤러 종류(box·tri)를 아무 순서로 — 예) python main.py news tri
    args = sys.argv[1:]
    kind = next((a for a in args if a in config.CRAWLER_KINDS), None)   # 안 주면 저장된 마지막 크롤러
    start = next((a for a in args if a not in config.CRAWLER_KINDS), 'home')
    game_framework.run(play_mode, start, kind)
finally:
    close_canvas()   # 에러가 나도 창·오디오 정리
