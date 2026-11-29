# exe 빌드 (S19-4) — PyInstaller로 실행 파일 폴더를 만들고 zip으로 묶는다.
#   준비: pip install pyinstaller   (빌드할 때만 쓰는 도구 — 게임은 pico2d + 표준 라이브러리만)
#   실행: python tools/build_exe.py
#   결과: dist/CRAWL/CRAWL.exe (+ _internal 폴더: 그림·소리·문서·SDL), dist/CRAWL.zip
# 그림·소리가 84MB라 exe 한 파일(onefile)로 묶으면 켤 때마다 압축을 풀어 느리다 → 폴더형(onedir).
# 저장 파일은 exe 옆 save.json (config.FROZEN). 개발 중의 data/save.json은 넣지 않는다.
import os
import shutil
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
SEP = ';' if os.name == 'nt' else ':'          # --add-data '원본;들어갈 자리' (윈도우는 ;)


def data(src, dest):
    return ['--add-data', src + SEP + dest]


def main():
    os.chdir(ROOT)
    args = [sys.executable, '-m', 'PyInstaller', 'main.py',
            '--name', 'CRAWL', '--noconfirm', '--clean', '--windowed', '--onedir',
            '--distpath', 'dist', '--workpath', 'build', '--specpath', 'build',
            '--collect-all', 'sdl2dll',               # SDL2·이미지·글꼴·소리 DLL
            '--collect-data', 'pico2d']               # pico2d 기본 글꼴
    args += data(os.path.abspath('assets'), 'assets')
    args += data(os.path.abspath('data/pages'), 'data/pages')
    args += data(os.path.abspath('data/stages'), 'data/stages')
    args += data(os.path.abspath('data/codex.json'), 'data')
    subprocess.run(args, check=True)
    shutil.copy('README.md', 'dist/CRAWL/README.md')
    zip_path = shutil.make_archive('dist/CRAWL', 'zip', 'dist', 'CRAWL')
    print('done:', os.path.abspath('dist/CRAWL/CRAWL.exe'))
    print('zip :', os.path.abspath(zip_path))


if __name__ == '__main__':
    main()
