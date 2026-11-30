# 글 묶음 (S20) — 클라우드 AI(제미나이 웹 등)에게 글 고쳐 쓰기를 맡길 때, 작업마다 JSON 파일들을 텍스트 한 장으로 묶고
# AI가 같은 형식으로 돌려준 것을 다시 풀어 파일에 넣는다. 풀 때 '바뀌면 안 되는 것'이 그대로인지 검사한다.
#
# 실행 (crawl 폴더에서)
#   python tools/content_bundle.py pack              작업 1~6 묶음 → dist/gemini/task1_texts.txt …
#   python tools/content_bundle.py check 받은.txt     검사만 (파일은 안 바꿈)
#   python tools/content_bundle.py unpack 받은.txt    검사를 통과한 파일만 덮어씀 (통과 못 한 파일은 이유를 보여 주고 건너뜀)
#
# 묶음 형식 (AI도 똑같이 돌려줘야 함):
#   ===== FILE: data/pages/news/bakery.json =====
#   { ...JSON... }
#   ===== END =====
import glob
import json
import os
import re
import sys

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
OUT = os.path.join(BASE, 'dist', 'gemini')
TASKS = [('task1_texts', ['data/texts/*.json']),
         ('task2_news', ['data/pages/news/*.json']),
         ('task3_shop', ['data/pages/shop/*.json']),
         ('task4_video', ['data/pages/video/*.json']),
         ('task5_mail', ['data/pages/mail/*.json']),
         ('task6_wiki', ['data/pages/wiki/*.json'])]
FILE_RE = re.compile(r'=====\s*FILE:\s*(\S+)\s*=====\s*\n(.*?)\n\s*=====\s*END\s*=====', re.S)

# 글이 아니라 게임 구조인 칸 — 값이 하나라도 바뀌면 안 됨
FIXED_KEYS = {'title', 'kind', 'layout', 'template', 'image', 'images', 'price', 'list_price', 'rating', 'reviews', 'stars',
              'played', 'step', 'w', 'h', 'crop', 'brand_color', 'deleted', 'darkness', 'trail', 'video', 'live', 'unread',
              'star', 'soldout', 'sponsored', 'folder', 'tab', 'section'}
LINK = re.compile(r'\[\[([!~@]?[^\]|]+?)(?:\|[^\]]*)?\]\]')       # 링크 대상 (! ~ @ 표시 포함)
SLOT = re.compile(r'\{\{([^|}]+)\|')                               # 목표 키워드 자리의 키워드
PCT = re.compile(r'%[0-9]*[ds%]')


def rel(path):
    return os.path.relpath(path, BASE).replace('\\', '/')


def pack():
    os.makedirs(OUT, exist_ok=True)
    for name, patterns in TASKS:
        parts = []
        for pattern in patterns:
            for path in sorted(glob.glob(os.path.join(BASE, pattern))):
                with open(path, encoding='utf-8') as f:
                    parts.append('===== FILE: %s =====\n%s\n===== END =====\n' % (rel(path), f.read().strip()))
        dst = os.path.join(OUT, name + '.txt')
        with open(dst, 'w', encoding='utf-8', newline='\n') as f:
            f.write('\n'.join(parts))
        print('%-12s 파일 %2d개, %5.1f KB → %s' % (name, len(parts), os.path.getsize(dst) / 1024, rel(dst)))


def walk(a, b, path, problems):
    # 원본 a와 새 b를 같이 내려가며 구조·고정 칸·링크 대상·키워드·% 자리를 비교
    if type(a) is not type(b):
        problems.append('%s: 형식이 바뀜 (%s → %s)' % (path, type(a).__name__, type(b).__name__))
        return
    if isinstance(a, dict):
        if list(a) != list(b):
            problems.append('%s: 칸 이름·순서가 바뀜' % path)
            return
        for k in a:
            if k in FIXED_KEYS and a[k] != b[k]:
                problems.append('%s.%s: 바꾸면 안 되는 칸이 바뀜' % (path, k))
            elif k == 'captcha_items' and list(a[k]) != list(b[k]):
                problems.append('%s.%s: 키가 바뀜' % (path, k))
            else:
                walk(a[k], b[k], '%s.%s' % (path, k), problems)
    elif isinstance(a, list):
        if len(a) != len(b) and not (a and all(isinstance(v, (str, list)) for v in a) and path.endswith(('bubbles', 'lines'))):
            problems.append('%s: 목록 길이가 바뀜 (%d → %d)' % (path, len(a), len(b)))
            return
        for i, (x, y) in enumerate(zip(a, b)):
            walk(x, y, '%s[%d]' % (path, i), problems)
    elif isinstance(a, str):
        for name, rx in (('링크 대상', LINK), ('키워드 자리', SLOT), ('% 자리', PCT)):
            if sorted(rx.findall(a)) != sorted(rx.findall(b)):
                problems.append('%s: [%s] 바뀜  %s → %s' % (path, name, rx.findall(a), rx.findall(b)))
    elif a != b:
        problems.append('%s: 값이 바뀜 (%r → %r)' % (path, a, b))


def check(bundle, write):
    with open(bundle, encoding='utf-8') as f:
        text = f.read().replace('\r\n', '\n')
    found = FILE_RE.findall(text)
    if not found:
        print('묶음에서 파일을 찾지 못함 — "===== FILE: 경로 =====" … "===== END =====" 형식인지 확인')
        return 1
    bad = 0
    for path, body in found:
        full = os.path.join(BASE, path)
        problems = []
        if not os.path.exists(full) or not path.startswith(('data/texts/', 'data/pages/')):
            problems.append('없는 파일이거나 고치면 안 되는 위치')
        else:
            body = re.sub(r'^```(?:json)?\s*|\s*```$', '', body.strip())   # AI가 코드 칸(```)으로 감싸 보냈을 때
            try:
                new = json.loads(body)
            except ValueError as e:
                problems.append('JSON 문법 오류: %s' % e)
            else:
                with open(full, encoding='utf-8') as f:
                    walk(json.load(f), new, path, problems)
        if problems:
            bad += 1
            print('X', path)
            for p in problems[:8]:
                print('    ', p)
        else:
            print('O', path)
            if write:
                with open(full, 'w', encoding='utf-8', newline='\n') as f:
                    json.dump(new, f, ensure_ascii=False, indent=2)
                    f.write('\n')
    print('파일 %d개 중 통과 %d개%s' % (len(found), len(found) - bad, ' (통과한 것만 덮어씀)' if write else ''))
    return 1 if bad else 0


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'pack':
        pack()
    elif cmd in ('check', 'unpack') and len(sys.argv) > 2:
        sys.exit(check(sys.argv[2], cmd == 'unpack'))
    else:
        print('사용법: python tools/content_bundle.py pack | check 받은.txt | unpack 받은.txt')
