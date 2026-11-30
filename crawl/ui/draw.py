# 그리기 — 데스크톱(pico2d)과 웹(pygbag, 브라우저) 중 지금 환경의 것을 고른다. 함수 이름·좌표 규칙은 둘이 같다:
#   화면 좌표(원점 왼쪽 아래, y 위로), 1280×720 기준. 웹은 안에서 해상도에 맞춰 줄여 그린다.
#   ui/draw_pico.py  pico2d + SDL 렌더러 (과제 본편)
#   ui/draw_web.py   pygame-ce (웹 이식, web 브랜치)
import os
import sys

if sys.platform == 'emscripten' or os.environ.get('CRAWL_WEB'):   # CRAWL_WEB=1: 데스크톱에서 웹 버전 시험
    from ui.draw_web import *      # noqa: F401,F403
else:
    from ui.draw_pico import *     # noqa: F401,F403
