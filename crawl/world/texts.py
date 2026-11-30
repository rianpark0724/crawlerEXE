# 게임 속 글 (S20) — 적·광고·댓글 부대·보스 대사·홈 문장처럼 '내용'에 해당하는 글을 data/texts/<묶음>.json에서 읽는다.
# 글을 고치거나 늘릴 때는 코드 대신 그 JSON만 고치면 된다 (다른 AI·제미나이에게 맡기기 쉽게 — docs/CONTENT_GUIDE.md).
# 파일이 없거나, 칸이 없거나, 형식이 다르면(예: 목록 자리에 글 하나) 코드에 적힌 기본 글을 쓴다 → 글 파일이 깨져도 게임은 돈다.
#   texts.get('comments', 'bubbles', ['ㅋㅋㅋ', ...])   묶음 이름, 칸 이름, 기본값
import json
import os

import config

cache = {}       # 묶음 이름 → 읽은 사전 (처음 쓸 때 한 번만 읽음)


def group(name):
    if name not in cache:
        try:
            with open(os.path.join(config.BASE_DIR, 'data', 'texts', name + '.json'), encoding='utf-8') as f:
                cache[name] = json.load(f)
        except (OSError, ValueError):
            cache[name] = {}
    return cache[name]


def get(name, key, default):
    value = group(name).get(key)
    if value is None or type(value) is not type(default) or (isinstance(value, (list, dict, str)) and not value):
        return default                       # 없음 · 형식이 다름 · 비어 있음 → 기본 글
    if isinstance(default, str) and default.count('%') != value.count('%'):
        return default                       # '%d' 같은 자리 수가 다르면 글이 깨지므로 기본 글
    return value
