# 저장 (PRD 13, S13) — data/save.json (git에서 빠짐). 최고 점수·해금된 크롤러·마지막으로 설치한 크롤러.
# 파일이 없거나 깨져 있으면 처음 상태로 (게임이 멈추지 않게). 개발자 임시 전체 해금(F12)은 저장하지 않는다.
import json
import os

import config

DEFAULT = {
    'best': None,                 # 최고 기록 {score, kind, time}
    'unlocked': ['box'],          # 해금된 크롤러
    'kind': 'box',                # 마지막으로 설치한 크롤러 (다음에 켜면 이걸로)
    'runs': {},                   # 크롤러별로 한 판을 끝낸 횟수 {kind: n}
    'kind_best': {},              # 크롤러별 최고 기록 {kind: {score, grade, time}} — 설치 마법사 목록에 보임
}
data = dict(DEFAULT)
dev_unlock = [False]              # F12 임시 전체 해금 (저장 안 함)


def load():
    global data
    try:
        with open(config.SAVE_PATH, encoding='utf-8') as f:
            loaded = json.load(f)
        data = {k: loaded.get(k, v) for k, v in DEFAULT.items()}
    except (OSError, ValueError):
        data = {k: (list(v) if isinstance(v, list) else dict(v) if isinstance(v, dict) else v) for k, v in DEFAULT.items()}
    return data


def write():
    try:
        os.makedirs(os.path.dirname(config.SAVE_PATH), exist_ok=True)
        with open(config.SAVE_PATH, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except OSError:
        pass                      # 저장 못 해도 게임은 계속


def unlocked(kind):
    return dev_unlock[0] or kind in data['unlocked']


def unlock_text(kind):
    # 잠긴 크롤러의 해금 조건 글 (config.UNLOCK)
    rule = config.UNLOCK.get(kind)
    if rule is None:
        return ''
    if rule[0] == 'site':
        return '%s을 넘기면 해금' % rule[2]
    if rule[0] == 'any':
        return '한 판을 끝내면 해금'
    return '%s로 한 판을 끝내면 해금' % config.KIND_INFO[rule[1]]['name']


def set_kind(kind):
    data['kind'] = kind
    write()


def clear_site(site_id):
    # 사이트 하나를 넘김 (탈출): 그 사이트가 조건인 크롤러를 해금 → 새로 해금된 크롤러들. F12 임시 해금 중엔 저장 안 함
    if dev_unlock[0]:
        return []
    new = [k for k, rule in config.UNLOCK.items() if rule[0] == 'site' and rule[1] == site_id and k not in data['unlocked']]
    if new:
        data['unlocked'] += new
        write()
    return new


def record_run(kind, score, time, grade='C'):
    # 한 판을 끝냄: 최고 기록·크롤러별 최고 갱신, 해금 조건 확인 → (최고 기록인지, 새로 해금된 크롤러들)
    data['runs'][kind] = data['runs'].get(kind, 0) + 1
    best = data['best'] is None or score > data['best']['score']
    if best:
        data['best'] = {'score': score, 'kind': kind, 'time': round(time, 1), 'grade': grade}
    mine = data['kind_best'].get(kind)
    if mine is None or score > mine['score']:
        data['kind_best'][kind] = {'score': score, 'grade': grade, 'time': round(time, 1)}
    new = []
    for k, rule in config.UNLOCK.items():
        if k in data['unlocked']:
            continue
        if rule[0] == 'site':
            continue                  # 사이트 조건은 그 사이트를 넘길 때 (clear_site)
        if rule[0] == 'any' or (rule[0] == 'with' and data['runs'].get(rule[1], 0) > 0):
            data['unlocked'].append(k)
            new.append(k)
    write()
    return best, new
