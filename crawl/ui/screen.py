# 창·입력 — 창 열기/지우기/표시와 입력 이벤트(get_events)·이벤트 상수를 지금 환경에 맞게 고른다.
#   데스크톱: pico2d + sdl2 그대로
#   웹: ui/draw_web.py가 같은 이름으로 만들어 둠 (pygame 이벤트를 pico2d 이벤트 모양으로 바꿔 줌 — x·y는 1280×720, 위가 0)
import os
import sys

if sys.platform == 'emscripten' or os.environ.get('CRAWL_WEB'):   # CRAWL_WEB=1: 데스크톱에서 웹 버전 시험
    from ui.draw_web import (open_canvas, close_canvas, clear_canvas, update_canvas, hide_lattice, get_events,   # noqa: F401
                             SDL_QUIT, SDL_KEYDOWN, SDLK_ESCAPE, SDLK_F1, SDLK_F2, SDLK_F12, SDLK_m, SDL_MOUSEMOTION,
                             SDL_MOUSEBUTTONDOWN, SDL_MOUSEBUTTONUP, SDL_BUTTON_LEFT, SDL_BUTTON_RIGHT,
                             SDL_FINGERDOWN, SDL_FINGERUP, SDL_FINGERMOTION, go_fullscreen, SDLK_F3)
else:
    from pico2d import open_canvas, close_canvas, clear_canvas, update_canvas, hide_lattice, get_events    # noqa: F401
    from sdl2 import (SDL_QUIT, SDL_KEYDOWN, SDLK_ESCAPE, SDLK_F1, SDLK_F2, SDLK_F12, SDLK_m, SDL_MOUSEMOTION,  # noqa: F401
                      SDL_MOUSEBUTTONDOWN, SDL_MOUSEBUTTONUP, SDL_BUTTON_LEFT, SDL_BUTTON_RIGHT,
                      SDL_FINGERDOWN, SDL_FINGERUP, SDL_FINGERMOTION, SDLK_F3)

    def go_fullscreen():
        pass                       # 데스크톱: 창 그대로
