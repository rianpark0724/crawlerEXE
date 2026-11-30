# 웹 빌드 (web 브랜치) — pygbag으로 브라우저에서 도는 버전을 만든다.
#   준비 (한 번): python -m venv ~/.crawl_web_venv  →  그 안에서 pip install pygame-ce pygbag soundfile
#   실행: ~/.crawl_web_venv/Scripts/python tools/build_web.py         → dist/web/ (index.html + crawl.apk)
#         ... tools/build_web.py serve                                 → 빌드 후 http://<이 PC의 IP>:8000 으로 열기
# 하는 일:
#   1. 게임에 필요한 파일만 임시 폴더(OneDrive 밖)에 모음 — pico2d 쪽 파일(draw_pico·sound_pico)과 저장 파일은 뺌
#   2. 소리 .wav → .ogg (pygbag은 ogg만 받음, soundfile 사용)
#   3. 큰 사진은 가로·세로 960px 안으로 줄임 (다운로드·메모리 — 폰은 0.75배로 그리므로 충분)
#   4. pygbag --build → dist/web
import os
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')))
import config   # noqa: E402  (바탕색)

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
STAGE = os.path.join(tempfile.gettempdir(), 'crawl_web', 'crawl')      # pygbag 앱 폴더 이름 = 패키지 이름
OUT = os.path.join(ROOT, 'dist', 'web')
CODE = ['main.py', 'config.py', 'game_framework.py', 'save.py', 'sound.py', 'sound_web.py']
PACKAGES = ['modes', 'crawler', 'world', 'ui']
SKIP = {'draw_pico.py', 'sound_pico.py', '__pycache__'}
MAX_IMAGE = 960


def copy_code():
    for f in CODE:
        shutil.copy(os.path.join(ROOT, f), STAGE)
    for pkg in PACKAGES:
        shutil.copytree(os.path.join(ROOT, pkg), os.path.join(STAGE, pkg), ignore=shutil.ignore_patterns(*SKIP))
    shutil.copytree(os.path.join(ROOT, 'data'), os.path.join(STAGE, 'data'), ignore=shutil.ignore_patterns('save.json'))
    shutil.copytree(os.path.join(ROOT, 'assets', 'fonts'), os.path.join(STAGE, 'assets', 'fonts'))
    # 고르는 파일(데스크톱/웹)은 웹 것만 남김: pygbag은 시작할 때 소스의 import를 훑어 패키지를 받으려 해서,
    # 데스크톱 쪽 'from pico2d import …'가 남아 있으면 없는 패키지를 찾다 멈춘다 (회색 화면)
    web_only = {
        'ui/draw.py': 'from ui.draw_web import *   # noqa: F401,F403\n',
        'sound.py': 'from sound_web import *   # noqa: F401,F403\n',
        'ui/screen.py': ('from ui.draw_web import (open_canvas, close_canvas, clear_canvas, update_canvas, hide_lattice, '
                         'get_events, SDL_QUIT, SDL_KEYDOWN, SDLK_ESCAPE, SDLK_F1, SDLK_F2, SDLK_F12, SDLK_m, '
                         'SDL_MOUSEMOTION, SDL_MOUSEBUTTONDOWN, SDL_MOUSEBUTTONUP, SDL_BUTTON_LEFT, SDL_BUTTON_RIGHT, '
                         'SDL_FINGERDOWN, SDL_FINGERUP, SDL_FINGERMOTION, go_fullscreen, SDLK_F3)   # noqa: F401\n'),
    }
    for rel, code in web_only.items():
        with open(os.path.join(STAGE, rel), 'w', encoding='utf-8') as f:
            f.write('# 웹 빌드용 (tools/build_web.py가 만듦)\n' + code)
    # pygbag은 main.py의 import만 보고 시작 전에 받을 패키지를 정한다 → main.py 맨 앞에서 pygame을 직접 import
    # (안 그러면 ui/draw_web.py가 pygame을 쓸 때 아직 덜 읽혀 'pygame has no attribute QUIT')
    main_path = os.path.join(STAGE, 'main.py')
    with open(main_path, encoding='utf-8') as f:
        code = f.read()
    with open(main_path, 'w', encoding='utf-8') as f:
        f.write('import asyncio\nimport pygame   # 웹 빌드: pygbag이 시작 전에 pygame을 받아 두게 (build_web.py가 넣음)\n'
                'import pygame.mixer\nimport pygame.font\nimport pygame.image\nimport pygame.transform\nimport pygame.draw\n' + code)


def subset_fonts():
    # 글꼴(4.6MB)을 게임에 실제로 쓰이는 글자만 남게 줄임 — 크기마다 글꼴을 읽을 때 걸리는 시간이 크게 줄어듦.
    # 쓰이는 글자 = 문서·사이트 JSON과 파이썬 소스에 나오는 모든 글자 + 영문·숫자·기호
    from fontTools import subset
    chars = set(chr(c) for c in range(32, 127))
    for top in ('data', 'modes', 'world', 'ui', 'crawler'):
        for folder, _, files in os.walk(os.path.join(ROOT, top)):
            for f in files:
                if f.endswith(('.json', '.py')):
                    with open(os.path.join(folder, f), encoding='utf-8') as fp:
                        chars.update(fp.read())
    for f in ('config.py', 'main.py'):
        with open(os.path.join(ROOT, f), encoding='utf-8') as fp:
            chars.update(fp.read())
    chars = ''.join(sorted(c for c in chars if c.isprintable()))
    for name in os.listdir(os.path.join(ROOT, 'assets', 'fonts')):
        if not name.endswith('.otf'):
            continue
        src = os.path.join(ROOT, 'assets', 'fonts', name)
        dst = os.path.join(STAGE, 'assets', 'fonts', name)
        opts = subset.Options()
        opts.hinting = False
        opts.desubroutinize = True
        font = subset.load_font(src, opts)
        sub = subset.Subsetter(opts)
        sub.populate(text=chars)
        sub.subset(font)
        subset.save_font(font, dst, opts)
        print('font %s: %d chars, %.1f MB -> %.2f MB' % (name, len(chars), os.path.getsize(src) / 1e6, os.path.getsize(dst) / 1e6))


def convert_sounds():
    import soundfile
    src = os.path.join(ROOT, 'assets', 'sounds')
    n = 0
    for folder, _, files in os.walk(src):
        rel = os.path.relpath(folder, src)
        dst = os.path.join(STAGE, 'assets', 'sounds', rel)
        os.makedirs(dst, exist_ok=True)
        for f in files:
            if f.endswith('.wav'):
                data, rate = soundfile.read(os.path.join(folder, f))
                soundfile.write(os.path.join(dst, f[:-4] + '.ogg'), data, rate, format='OGG', subtype='VORBIS',
                                compression_level=0.0)       # 0 = 가장 좋은 음질 (기본값은 낮아 지직거림)
                n += 1
    print('sounds -> ogg:', n)


def shrink_images():
    os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
    import pygame
    pygame.init()
    pygame.display.set_mode((1, 1))
    src = os.path.join(ROOT, 'assets', 'images')
    n, jpg = 0, [0]
    for folder, _, files in os.walk(src):
        rel = os.path.relpath(folder, src)
        dst = os.path.join(STAGE, 'assets', 'images', rel)
        os.makedirs(dst, exist_ok=True)
        for f in files:
            path = os.path.join(folder, f)
            if not f.lower().endswith('.png'):
                shutil.copy(path, dst)
                continue
            img = pygame.image.load(path)
            # 사진인지: 98% 넘는 점이 거의 불투명하면 (그림 생성 AI가 남긴 가장자리 반투명은 무시)
            # → 페이지 바탕색 위에 눌러 붙여 JPEG로. 진짜 투명한 그림(로고·아이콘)은 PNG 그대로
            img = img.convert_alpha()
            opaque = pygame.mask.from_surface(img, 200).count() >= 0.98 * img.get_width() * img.get_height()
            if opaque:
                flat = pygame.Surface(img.get_size())
                flat.fill(config.COLOR_BG)
                flat.blit(img, (0, 0))
                img = flat
            w, h = img.get_size()
            k = MAX_IMAGE / max(w, h)
            if k < 1:
                img = pygame.transform.smoothscale(img, (int(w * k), int(h * k)))
                n += 1
            if opaque:                                                     # 사진은 JPEG로 (작고 브라우저에서 빨리 풀림)
                pygame.image.save(img, os.path.join(dst, f[:-4] + '.jpg'))
                jpg[0] += 1
            else:
                pygame.image.save(img, os.path.join(dst, f))
    print('images shrunk: %d, as jpeg: %d' % (n, jpg[0]))


def remove(path):
    # 지우기 (읽기 전용 파일도 풀어서)
    def unlock(fn, p, exc):
        os.chmod(p, 0o666)
        fn(p)
    if os.path.exists(path):
        shutil.rmtree(path, onerror=unlock)


def main():
    remove(STAGE)
    os.makedirs(STAGE)
    copy_code()
    subset_fonts()
    convert_sounds()
    shrink_images()
    env = dict(os.environ, PYTHONUTF8='1')                  # 한글 소스 읽기 (Windows 기본 인코딩 cp949 대신)
    subprocess.run([sys.executable, '-m', 'pygbag', '--build', '--title', 'CRAWL.EXE', STAGE], check=True, env=env)
    remove(OUT)
    shutil.copytree(os.path.join(STAGE, 'build', 'web'), OUT)
    size = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(OUT) for f in fs)
    print('done: %s (%.1f MB)' % (OUT, size / 1e6))
    if 'serve' in sys.argv[1:]:
        print('serve: http://<this PC IP>:8000  (localhost는 개발 CDN 모드라 안 됨)')
        subprocess.run([sys.executable, '-m', 'http.server', '8000', '--bind', '0.0.0.0'], cwd=OUT)


if __name__ == '__main__':
    main()
