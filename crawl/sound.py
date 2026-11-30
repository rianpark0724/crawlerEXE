# 소리 — 데스크톱(pico2d, sound_pico.py)과 웹(pygame.mixer, sound_web.py) 중 지금 환경의 것을 고른다.
# 함수(load · set_layers · duck · update · play · step · toggle_mute)와 하는 일은 둘이 같다.
import os
import sys

if sys.platform == 'emscripten' or os.environ.get('CRAWL_WEB'):   # CRAWL_WEB=1: 데스크톱에서 웹 버전 시험
    from sound_web import *        # noqa: F401,F403
else:
    from sound_pico import *       # noqa: F401,F403
