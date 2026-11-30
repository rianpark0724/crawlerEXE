# CRAWL.EXE 시작점 — 창을 열고 play_mode로 게임 루프 실행
# 보통은 crawl://home에서 시작. 개발용: python main.py news (사이트부터), python main.py tri / orb (△ 삼각형·○ 원형으로)
# 웹(pygbag): 같은 파일이 시작점 — 브라우저에 매 프레임 차례를 넘기는 비동기 루프로 돈다 (game_framework.run_async)
import asyncio
import os
import sys

from ui.screen import open_canvas, close_canvas, hide_lattice

import config
import game_framework
from modes import play_mode
from ui import draw
import sound


def setup():
    open_canvas(config.SCREEN_W, config.SCREEN_H, sync=config.VSYNC)
    hide_lattice()   # pico2d 기본 격자 끄기
    draw.load()   # 이미지는 창이 열린 뒤에만 읽을 수 있다
    sound.load()  # 소리도 창(오디오)이 열린 뒤에 — 배경음 층을 소리 0으로 한꺼번에 틀어 둠


def start_args():
    # 인자: 사이트 이름(또는 home·demo)과 크롤러 종류(box·tri)를 아무 순서로 — 예) python main.py news tri
    args = sys.argv[1:] if sys.platform != 'emscripten' else []   # 웹: 늘 홈에서
    kind = next((a for a in args if a in config.CRAWLER_KINDS), None)   # 안 주면 저장된 마지막 크롤러
    start = next((a for a in args if a not in config.CRAWLER_KINDS), 'home')
    return start, kind


async def web_main():
    # 웹: 창·글꼴·소리 준비도 비동기 루프 안에서 해야 브라우저에서 제대로 켜진다 (밖에서 하면 'font not initialized')
    setup()
    start, kind = start_args()
    await game_framework.run_async(play_mode, start, kind)


if sys.platform == 'emscripten' or os.environ.get('CRAWL_WEB'):
    asyncio.run(web_main())
else:
    setup()
    try:
        game_framework.run(play_mode, *start_args())
    finally:
        close_canvas()   # 에러가 나도 창·오디오 정리
