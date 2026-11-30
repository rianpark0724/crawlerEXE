# exe 빌드 (S19-4) — PyInstaller로 실행 파일 폴더를 만들고 zip으로 묶는다.
#   준비: pip install pyinstaller   (빌드할 때만 쓰는 도구 — 게임은 pico2d + 표준 라이브러리만)
#   실행: python tools/build_exe.py        → dist/CRAWL/CRAWL.exe, dist/CRAWL.zip (홈에서 시작)
#         python tools/build_exe.py demo   → dist/CRAWL_DEMO/CRAWL_DEMO.exe, dist/CRAWL_DEMO.zip
#                                            (보스 데모: 짧은 404 어둠 → 가로채기 → 3페이즈 보스, main.py bossdemo와 같음)
# 그림·소리가 84MB라 exe 한 파일(onefile)로 묶으면 켤 때마다 압축을 풀어 느리다 → 폴더형(onedir, 옆의 _internal 폴더).
# 중간 파일은 임시 폴더(crawl_build)에. 저장 파일은 exe 옆 save.json (config.FROZEN). 개발 중의 data/save.json은 넣지 않는다.
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
SEP = ';' if os.name == 'nt' else ':'          # --add-data '원본;들어갈 자리' (윈도우는 ;)
WORK = os.path.join(tempfile.gettempdir(), 'crawl_build')   # 빌드 중간 파일 — OneDrive 폴더 밖에 (동기화가 파일을 잡아 지우지 못하는 문제)


def data(src, dest):
    return ['--add-data', os.path.join(ROOT, src) + SEP + dest]


def main():
    demo = 'demo' in sys.argv[1:]
    name = 'CRAWL_DEMO' if demo else 'CRAWL'
    os.chdir(ROOT)
    entry = 'main.py'
    if demo:
        # 데모 exe의 시작점: 인자를 bossdemo로 정해 두고 main.py를 그대로 실행
        os.makedirs(WORK, exist_ok=True)
        entry = os.path.join(WORK, 'demo_main.py')
        with open(entry, 'w', encoding='utf-8') as f:
            f.write("import sys\nsys.argv[1:] = ['bossdemo']\nimport main\n")
    args = [sys.executable, '-m', 'PyInstaller', entry,
            '--name', name, '--noconfirm', '--clean', '--windowed', '--onedir',
            '--paths', ROOT,                          # 데모 시작점이 main.py를 찾도록
            '--hidden-import', 'main',
            '--distpath', os.path.join(WORK, 'dist'), '--workpath', os.path.join(WORK, name), '--specpath', WORK,
            '--collect-all', 'sdl2dll',               # SDL2·이미지·글꼴·소리 DLL
            '--collect-data', 'pico2d']               # pico2d 기본 글꼴
    args += data('assets', 'assets')
    args += data('data/pages', 'data/pages')
    args += data('data/stages', 'data/stages')
    args += data('data/texts', 'data/texts')                 # 게임 속 글 (S20, world/texts.py)
    args += data('data/codex.json', 'data')
    subprocess.run(args, check=True)
    # exe 폴더는 OneDrive 밖(WORK/dist)에 만들고 결과만 dist/로 — OneDrive가 예전 빌드 폴더를 클라우드 자리표시로 바꿔 두면
    # PyInstaller가 그 폴더를 지우지 못해 빌드가 실패함. 옮길 때는 덮어쓰기 (지우지 않음)
    built = os.path.join(WORK, 'dist', name)
    shutil.copy('README.md', os.path.join(built, 'README.md'))
    os.makedirs('dist', exist_ok=True)
    zip_path = shutil.make_archive(os.path.join('dist', name), 'zip', os.path.join(WORK, 'dist'), name)
    shutil.copytree(built, os.path.join('dist', name), dirs_exist_ok=True)
    print('done:', os.path.abspath(os.path.join('dist', name, name + '.exe')))
    print('zip :', os.path.abspath(zip_path))


if __name__ == '__main__':
    main()
