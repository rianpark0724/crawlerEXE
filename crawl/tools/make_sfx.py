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


EFFECTS = {
    'dark_in': lambda: whoosh(0.9, rise=False),     # 어둠으로 빨려 들어감 (높 → 낮)
    'dark_out': lambda: whoosh(0.55, rise=True),    # 어둠에서 튀어나옴 (낮 → 높, 짧고 날카롭게)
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
