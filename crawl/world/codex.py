# 도감 (S19) — crawl://codex. 지금까지 마주친 적의 행동 방식과 파훼법 (data/codex.json).
# 적이 처음 화면에 나타나면 저장 파일 seen에 적어 둔다 (play_mode.note_seen). 도감 문서는 홈에서 열 때마다 새로 만든다:
#   목차 '크롤러 도감'  사이트별로 묶은 항목 링크 — 만나 본 적은 파란 링크, 아직이면 '???' 빨간 링크(못 먹음)
#   항목 (적 이름)       등장 사이트 · 행동 방식 · 파훼법 · 메모 + '관찰: 이름' 링크
#   관찰: 이름           그 적이 사는 사이트의 실제 문서 사본에 그 적만 풀어 둔 곳 — 크롤러는 맞지 않음 (body.safe)
import copy
import json
import os

import config
from world.stage import load_site

INDEX = '크롤러 도감'
data = None


def load():
    global data
    if data is None:
        with open(os.path.join(os.path.dirname(config.STAGE_DIR), 'codex.json'), encoding='utf-8') as f:
            data = json.load(f)
    return data


# 적 클래스 이름 → 도감 항목 (ProtectedBlock은 그 클래스 자체만 — 광고·추천 카드·설치 창은 같은 벽이라도 따로 셈)
SEEN = {'RevertBot': 'revert', 'ProtectedBlock': 'protect', 'RefreshBand': 'band', 'CommentNest': 'comments',
        'AdSpawner': 'ads', 'Captcha': 'captcha', 'StarThrower': 'stars', 'TimeDeal': 'deal', 'Recommender': 'recommend',
        'CartRush': 'cart', 'AdBar': 'adbar', 'MiniPlayer': 'mini', 'Autoplay': 'autoplay', 'Buffering': 'buffer',
        'DoubleTap': 'likes', 'SubscribeButton': 'subscribe', 'SpamSwarm': 'spam', 'AttachBomb': 'bomb',
        'VaccineCore': 'core', 'BossEye': 'eye'}


def observe_title(entry):
    return '관찰: ' + entry['name']


def build(seen):
    # seen(항목) → 만나 봤는지. 돌려주는 값: (문서들 {제목: 문서}, 관찰 문서 설정 {제목: 적 배치})
    d = load()
    docs, setups = {}, {}
    count = sum(1 for g, ids in d['groups'] for i in ids if seen(i))
    total = sum(len(ids) for g, ids in d['groups'])
    blocks = [['p', '지금까지 마주친 것들의 기록이다. **파란 이름**을 먹고 그 껍데기를 갉으면 그 항목으로 간다. '
                    '아직 만나지 못한 것은 이름 대신 빨간 ???로 남아 있다.'],
              ['p', '다 읽었으면 [[@home|홈으로 돌아간다]].']]
    for group, ids in d['groups']:
        blocks.append(['h2', group])
        items = []
        for i in ids:
            e = d['entries'][i]
            items.append('[[%s]] — %s' % (e['name'], e['summary']) if seen(i) else '[[!???]] — 아직 마주친 적 없음')
        blocks.append(['list', items])
    docs[INDEX] = {'title': INDEX, 'languages': '%d / %d 기록됨' % (count, total), 'blocks': blocks}
    for i, e in d['entries'].items():
        if not seen(i):
            continue
        hat = '등장: %s' % e['site']
        obs = observe(e) if e['habitat'] else None
        if obs is not None:
            doc, setup = obs
            docs[doc['title']] = doc
            setups[doc['title']] = setup
            hat += ' · [[%s|살아 있는 표본을 관찰한다]] (관찰하는 동안은 맞지 않음)' % doc['title']
        else:
            hat += ' · 이 적은 제자리에서만 관찰할 수 있다'
        docs[e['name']] = {'title': e['name'], 'languages': e['site'], 'hatnote': hat, 'blocks': [
            ['p', '**%s** — %s.' % (e['name'], e['summary'])],
            ['h2', '행동 방식'], *[['p', t] for t in e['behavior']],
            ['h2', '파훼법'], ['list', e['counter']],
            ['h2', '메모'], ['p', e['memo']],
            ['h2', '같이 보기'], ['list', ['[[%s]]' % INDEX]]]}
    return docs, setups


def observe(entry):
    # 관찰 문서: 그 적이 사는 사이트에서 그 적이 있는 문서 하나(다른 적이 가장 적은 것)를 골라 사본을 만든다
    site_id, kind = entry['habitat']
    site = load_site(site_id)

    def has(title):
        setup = site['pages'].get(title, {})
        if kind == 'band':
            return bool(setup.get('beams'))
        if kind == 'protect':
            return setup.get('protect', 0) > 0
        if kind == 'bait':
            return '[[~' in json.dumps(site['docs'][title], ensure_ascii=False)   # 낚시·피싱 링크가 있는 문서
        return setup.get('enemies', {}).get(kind, 0) > 0
    found = [t for t in site['docs'] if t != site['start'] and has(t)] or [t for t in site['docs'] if has(t)]
    if not found:
        return None
    others = lambda t: sum(site['pages'].get(t, {}).get('enemies', {}).values())
    title = min(found, key=others)
    setup = site['pages'].get(title, {})
    if kind == 'band':
        only = {'beams': setup['beams']}
    elif kind == 'protect':
        only = {'protect': setup['protect']}
    elif kind == 'bait':
        only = {}
    else:
        only = {'enemies': {kind: setup['enemies'][kind]}}
    doc = copy.deepcopy(site['docs'][title])
    doc['title'] = observe_title(entry)
    doc['layout'] = doc.get('layout', site['layout'])
    doc['quota'] = 0                                   # 링크를 안 먹어도 '← 뒤로'를 갉을 수 있음
    doc['link_titles'] = list(site['docs'])            # 그 사이트 문서로 가는 링크도 파랗게 (먹을 수는 있지만 갉아 갈 곳은 없음)
    return doc, only
