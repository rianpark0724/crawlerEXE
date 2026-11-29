# 효과음 만들기 (S17-2·3) — synth.py로 합성. 실행: crawl 폴더에서  python tools/make_sfx.py
#   assets/sounds/sfx/<이름>.wav   효과음
#   assets/sounds/step/<크롤러>_<번호>.wav   착지음 — A단조 펜타토닉 두 옥타브(STEP_NOTES), 크롤러마다 음색이 다름
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from synth import SR, freq, tone, noise, lowpass, mix_into, silence, save, sine, tri, saw, pulse

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'sounds')
STEP_NOTES = ['A3', 'C4', 'D4', 'E4', 'G4', 'A4', 'C5', 'D5', 'E5', 'G5']   # 배경음과 같은 음계 (A단조 펜타토닉)


# ── 착지음: 크롤러마다 음색 ──
def step_box(f):
    # □ 사각형: 톡 튕기는 삼각파 (짧게 사라짐)
    return tone(f, 0.16, tri, attack=0.002, decay=0.1, sustain=0.0, release=0.04)


def step_tri(f):
    # △ 삼각형: 날카롭게 찍는 좁은 사각파 + 아주 짧은 딸깍
    body = tone(f, 0.1, lambda p: pulse(p, 0.15), attack=0.001, decay=0.06, sustain=0.0, release=0.02)
    tick = tone(f * 3, 0.02, pulse, attack=0.001, decay=0.015, sustain=0.0, release=0.004)
    return [b + (tick[i] * 0.3 if i < len(tick) else 0) for i, b in enumerate(body)]


def step_orb(f):
    # ○ 원형: 둥근 종소리 (사인 + 높은 배음이 천천히 사라짐)
    a = tone(f, 0.35, sine, attack=0.004, decay=0.3, sustain=0.0, release=0.05)
    b = tone(f * 2.76, 0.2, sine, attack=0.002, decay=0.15, sustain=0.0, release=0.04)   # 종 같은 어긋난 배음
    return [v + (b[i] * 0.3 if i < len(b) else 0) for i, v in enumerate(a)]


STEPS = {'box': step_box, 'tri': step_tri, 'orb': step_orb}


# ── 효과음 ──
def whoosh(seconds, rise):
    # 슈욱: 잡음을 걸러 바람처럼, 크기가 부풀었다 사라지고 '음 높이'(거르는 정도)가 내려가거나(빨려 듦) 올라감(튀어나옴)
    n = int(seconds * SR)
    src = noise(seconds, attack=0.001, decay=0.01, sustain=1.0, release=0.01, seed=11)
    out, last = [0.0] * n, 0.0
    for i in range(n):
        k = i / n
        bright = (0.15 + 0.8 * k) if rise else (0.95 - 0.8 * k)         # 1에 가까울수록 높고 날카로움
        smooth = 0.985 - 0.9 * bright
        last = last * smooth + src[i] * (1 - smooth)
        swell = math.sin(math.pi * min(1.0, k * 1.15)) ** 1.5           # 부풀었다 사라짐
        out[i] = last * swell
    sweep = tone(900 if not rise else 120, seconds, sine, attack=0.05, decay=0.1, sustain=0.6, release=0.15,
                 slide=0.15 if not rise else 7.0)                       # 바람 밑에 깔린 미끄러지는 음
    return [o * 1.4 + (sweep[i] * 0.25 if i < len(sweep) else 0) for i, o in enumerate(out)]


def notes(seq, gap, fn):
    # 음 여러 개를 gap초 간격으로 이어 붙임 (seq: [음 이름, ...])
    out = silence(gap * len(seq) + 0.4)
    for i, n in enumerate(seq):
        mix_into(out, fn(freq(n)), i * gap)
    return out


def blip(f, length=0.08, wave_fn=pulse):
    return tone(f, length, wave_fn, attack=0.001, decay=length * 0.7, sustain=0.0, release=0.01)


def thump(f=90, length=0.25):
    return tone(f, length, sine, attack=0.001, decay=length * 0.8, sustain=0.0, release=0.03, slide=0.4)


def layered(*parts):
    # 여러 소리를 같은 시작점에 겹침 [(소리, 크기), ...]
    n = max(len(p) for p, g in parts)
    out = [0.0] * n
    for p, g in parts:
        for i, v in enumerate(p):
            out[i] += v * g
    return out


EFFECTS = {
    'dark_in': lambda: whoosh(0.9, rise=False),     # 어둠으로 빨려 들어감 (높 → 낮)
    'dark_out': lambda: whoosh(0.55, rise=True),    # 어둠에서 튀어나옴 (낮 → 높, 짧고 날카롭게)
    # ── 기본 동작 ──
    'eat': lambda: notes(['E5', 'A5'], 0.045, lambda f: blip(f, 0.07)),                      # 링크 먹음: 띠링 (위로 두 음)
    'chew': lambda: layered((noise(0.07, decay=0.05, seed=21, smooth=0.5), 0.8), (thump(160, 0.06), 0.5)),   # 갉음: 와작
    'fall': lambda: layered((whoosh(0.45, rise=False), 0.8), (thump(70, 0.4), 0.6)),          # 구멍으로 떨어져 다음 문서로
    'click': lambda: notes(['A4', 'E5'], 0.05, lambda f: blip(f, 0.05, tri)),                # 칸 고름 (메뉴·설치)
    'hit': lambda: layered((noise(0.18, decay=0.14, seed=31, smooth=0.2), 0.9), (thump(130, 0.2), 0.8)),   # 맞음·다리 잘림
    'jump': lambda: tone(300, 0.18, tri, attack=0.002, decay=0.15, sustain=0.0, release=0.02, slide=2.6),     # WAVE·FOLD·BALL: 휙
    'grow': lambda: notes(['A4', 'C5', 'E5', 'A5'], 0.06, lambda f: blip(f, 0.09, tri)),     # 다리 파츠: 띠리리링 (위로)
    'lose': lambda: notes(['E5', 'C5', 'A4'], 0.06, lambda f: blip(f, 0.08)),                # 데이터·링크 잃음 (아래로)
    'clear': lambda: notes(['A4', 'C5', 'E5', 'A5', 'E5', 'A5'], 0.08, lambda f: blip(f, 0.16, tri)),   # 목표 키워드: 빰빠밤
    'die': lambda: layered((tone(400, 1.1, saw, attack=0.01, decay=0.9, sustain=0.0, release=0.1, slide=0.15), 0.6),
                           (noise(1.0, decay=0.9, seed=41, smooth=0.6), 0.4)),                # 다리를 모두 잃음: 주르륵 꺼짐
    'error': lambda: notes(['A#3', 'A#3'], 0.14, lambda f: tone(f, 0.11, pulse, attack=0.002, decay=0.05, sustain=0.7, release=0.02)),   # 오류: 삑삑
    'warn': lambda: blip(freq('E6'), 0.06, tri),                                              # 적 경고: 짧은 삑
    # ── 보스 ──
    'charge': lambda: tone(120, 1.3, saw, attack=0.6, decay=0.2, sustain=0.8, release=0.1, slide=6.0, detune=0.01),   # 레이저 기 모으기
    'beam': lambda: layered((noise(0.9, attack=0.005, decay=0.8, seed=51, smooth=0.1), 0.7),
                            (tone(90, 0.9, saw, attack=0.005, decay=0.7, sustain=0.3, release=0.15, detune=0.02), 0.6)),   # 빔: 지이잉
    'shoot': lambda: tone(700, 0.08, pulse, attack=0.001, decay=0.06, sustain=0.0, release=0.01, slide=0.5),        # 탄 발사
    'pop': lambda: layered((noise(0.25, decay=0.2, seed=61, smooth=0.3), 0.8), (thump(110, 0.25), 0.7)),           # 격리 구역 펑
    'core_hit': lambda: layered((tone(620, 0.25, sine, attack=0.001, decay=0.2, sustain=0.0, release=0.03), 0.6),
                                (tone(620 * 2.4, 0.18, sine, attack=0.001, decay=0.15, sustain=0.0, release=0.03), 0.4),
                                (noise(0.08, decay=0.06, seed=71), 0.6)),                     # 코어 피격: 쨍 (금속)
    'overload': lambda: notes(['A5', 'A5', 'E6', 'A5', 'E6', 'A6'], 0.09, lambda f: blip(f, 0.07)),   # overload.exe 실행: 컴퓨터 삑삑
    'explode': lambda: layered((noise(2.0, decay=1.8, seed=81, smooth=0.4), 1.0), (thump(55, 1.2), 0.9)),            # 격파: 쾅
    'portal': lambda: layered((whoosh(0.6, rise=True), 0.5), (tone(880, 0.6, sine, attack=0.1, decay=0.4, sustain=0.0, release=0.1, vib=0.02, vib_rate=12), 0.3)),   # 구멍 열림: 스르릉
    'gold': lambda: notes(['E5', 'A5', 'C6', 'E6'], 0.07, lambda f: tone(f, 0.3, sine, attack=0.002, decay=0.25, sustain=0.0, release=0.04)),   # 노란 링크 생김: 반짝
}

if __name__ == '__main__':
    sfx = os.path.join(BASE, 'sfx')
    step = os.path.join(BASE, 'step')
    os.makedirs(sfx, exist_ok=True)
    os.makedirs(step, exist_ok=True)
    for kind, fn in STEPS.items():
        for i, note in enumerate(STEP_NOTES):
            save(os.path.join(step, '%s_%d.wav' % (kind, i)), fn(freq(note)), 0.8)
    print('made steps', len(STEPS) * len(STEP_NOTES))
    for name, fn in EFFECTS.items():
        save(os.path.join(sfx, name + '.wav'), fn())
        print('made', name)
