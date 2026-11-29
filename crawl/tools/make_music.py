# 배경음 만들기 (S17-1) — 층(스템) 여러 개를 같은 키·템포·길이로 만든다. 게임은 모든 층을 한꺼번에 틀어 두고 소리 크기만 바꾼다.
# 실행: crawl 폴더에서  python tools/make_music.py   → assets/sounds/bgm/<층>.wav
#
# 곡: A단조, 112 BPM, 8마디(약 17초) 반복. 화음 진행 Am – F – Dm – E (2마디씩) — E화음의 G#이 Am으로 돌아가려는 긴장.
# 모든 층이 같은 모티프(MOTIF)를 나눠 씀 — 리드는 그대로, 대선율은 한 박 늦게 한 옥타브 아래, 404(dark)는 느리고 낮게, 글리치는 잘게 부숨
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from synth import SR, freq, silence, tone, noise, lowpass, crush, clip, mix_into, save, sine, tri, saw, pulse

BPM = 112
BEAT = 60 / BPM                    # 약 0.536초
EIGHTH = BEAT / 2
BAR = BEAT * 4
LOOP = BAR * 8                     # 약 17초
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'sounds', 'bgm')

CHORDS = [('A', ['A3', 'C4', 'E4']), ('F', ['F3', 'A3', 'C4']), ('D', ['D3', 'F3', 'A3']), ('E', ['E3', 'G#3', 'B3'])]   # 2마디씩
ROOTS = ['A2', 'F2', 'D2', 'E2']
# 모티프: 화음마다 2마디(8분음표 16칸) 한 줄 — (음, 시작 칸, 길이 칸)
MOTIF = [   # 각진 모티프: 3+3+2 엇박(8분음표 0·3·6칸 / 8·11·14칸) + 끝에 다음으로 넘기는 음, 옥타브로 뛰고 같은 음을 연타 — 모두 짧게 끊음
    [('A4', 0, 1), ('A4', 3, 1), ('E5', 6, 1), ('A5', 8, 1), ('G5', 11, 1), ('E5', 14, 1), ('C5', 15, 1)],
    [('F4', 0, 1), ('F4', 3, 1), ('C5', 6, 1), ('A5', 8, 1), ('F5', 11, 1), ('C5', 14, 1), ('A4', 15, 1)],
    [('D5', 0, 1), ('D5', 3, 1), ('A5', 6, 1), ('D6', 8, 1), ('C6', 11, 1), ('A5', 14, 1), ('F5', 15, 1)],
    [('E5', 0, 1), ('E5', 3, 1), ('B5', 6, 1), ('G#5', 8, 1), ('F5', 10, 1), ('E5', 11, 1), ('D5', 12, 1), ('C5', 13, 1),
     ('B4', 14, 1), ('G#4', 15, 1)],                              # E화음 끝: 반음·온음으로 굴러떨어짐 → 다시 A로
]
ACCENT = (0, 6, 12)                 # 한 마디 16분음표 16칸 중 3+3+2 강세 자리


def down(note, octaves=1):
    return note[:-1] + str(int(note[-1]) - octaves)


def section_start(k):
    return k * BAR * 2


def layer_pad():
    # 바탕 화음: 살짝 어긋난 톱니파 두 겹을 부드럽게 깎아 길게 (2마디씩)
    track = silence(LOOP)
    for k, (name, notes) in enumerate(CHORDS):
        for n in notes:
            mix_into(track, tone(freq(n), BAR * 2 + 0.3, saw, attack=0.5, decay=0.4, sustain=0.8, release=0.5, detune=0.006),
                     section_start(k), 0.3)
    return lowpass(track, 0.85)


def layer_bass():
    # 베이스: 근음을 16분음표로 몰아침 — 박마다 첫 음은 세게, 나머지는 작게 (달려가는 느낌)
    track = silence(LOOP)
    six = EIGHTH / 2
    for k, root in enumerate(ROOTS):
        for i in range(32):
            accent = 0.75 if i % 4 == 0 else (0.5 if i % 2 == 0 else 0.35)
            note = root if i % 8 != 7 else root[:-1] + str(int(root[-1]) + 1)          # 반 마디마다 한 옥타브 위로 튐
            mix_into(track, tone(freq(note), six * 0.9, pulse, attack=0.003, decay=0.06, sustain=0.5, release=0.02),
                     section_start(k) + i * six, accent)
    return lowpass(track, 0.7)


def layer_arp():
    # 아르페지오: 화음 음을 16분음표로 굴리되 아주 짧게 끊고, 3+3+2 강세 자리만 세게 (쿵·쿵·쿵쿵)
    track = silence(LOOP)
    six = EIGHTH / 2
    for k, (name, notes) in enumerate(CHORDS):
        seq = [n[:-1] + str(int(n[-1]) + 1) for n in notes] + [notes[0][:-1] + str(int(notes[0][-1]) + 2)]
        for i in range(32):
            accent = (i % 16) in ACCENT
            mix_into(track, tone(freq(seq[i % 4]), six * 0.6, pulse, attack=0.001, decay=0.04, sustain=0.0, release=0.01),
                     section_start(k) + i * six, 0.45 if accent else 0.12)
    return lowpass(track, 0.3)


def kick():
    return tone(110, 0.35, sine, attack=0.002, decay=0.25, sustain=0.0, release=0.05, slide=0.35)


def snare(seed):
    s = noise(0.2, decay=0.15, seed=seed, smooth=0.3)
    t = tone(190, 0.12, tri, attack=0.002, decay=0.08, sustain=0.0, release=0.02)
    return [a * 0.7 + (t[i] * 0.4 if i < len(t) else 0) for i, a in enumerate(s)]


def layer_drums():
    # 드럼: 킥(1·3박) · 스네어(2·4박) · 하이햇(8분음표 엇박)
    track = silence(LOOP)
    for b in range(32):
        t = b * BEAT
        if b % 2 == 0:
            mix_into(track, kick(), t, 0.9)
        else:
            mix_into(track, snare(b), t, 0.45)
        for h in range(4):                                       # 하이햇 16분음표 (엇박이 조금 더 셈)
            mix_into(track, noise(0.03, decay=0.02, seed=100 + b * 4 + h), t + h * EIGHTH / 2, 0.2 if h == 2 else 0.1)
    for i in range(8):                                           # 8마디 끝 탐탐 필인 (점점 낮아지며 다음 바퀴로)
        mix_into(track, tone(220 - i * 18, 0.18, sine, attack=0.002, decay=0.15, sustain=0.0, release=0.03, slide=0.6),
                 LOOP - BEAT * 2 + i * EIGHTH / 2, 0.55)
    return track


def motif_notes(transform=lambda n: n, delay=0.0):
    for k, phrase in enumerate(MOTIF):
        for note, start, length in phrase:
            yield transform(note), section_start(k) + start * EIGHTH + delay, length * EIGHTH


def layer_lead():
    # 리드 (쇼핑몰부터): 각진 모티프를 날 선 톱니파로 툭툭 끊어 침 + 16분음표 뒤 작은 메아리 (쫓기는 느낌) / 4마디마다 끌어올림
    track = silence(LOOP)
    six = EIGHTH / 2
    for note, t, length in motif_notes():
        f = freq(note)
        mix_into(track, tone(f, six * 0.8, saw, attack=0.001, decay=0.05, sustain=0.35, release=0.02, detune=0.005, slide=0.97), t, 0.6)
        mix_into(track, tone(f * 2, six * 0.4, pulse, attack=0.001, decay=0.03, sustain=0.0, release=0.01), t, 0.15)   # 소리 머리에 높은 딸깍
        mix_into(track, tone(f, six * 0.5, saw, attack=0.001, decay=0.04, sustain=0.2, release=0.01), t + six, 0.22)   # 메아리
    for k in (1, 3):                                             # 끌어올림: 잡음이 높아지며 커짐 (다음 2마디로)
        rise = noise(BAR, attack=BAR * 0.9, decay=0.05, sustain=1.0, release=0.05, seed=40 + k, smooth=0.6)
        mix_into(track, rise, section_start(k) + BAR, 0.25)
    return lowpass(track, 0.25)


def layer_counter():
    # 대선율: 모티프를 8분음표 하나 늦게, 한 옥타브 아래에서 짧게 찍어 대답 — 리드 사이 빈칸을 메워 쉴 틈이 없게
    track = silence(LOOP)
    for note, t, length in motif_notes(lambda n: down(n), EIGHTH):
        mix_into(track, tone(freq(note), EIGHTH * 0.5, pulse, attack=0.002, decay=0.06, sustain=0.2, release=0.02), t, 0.5)
    return lowpass(track, 0.4)


def layer_glitch():
    # 글리치: 모티프 음을 잘게 끊어 되풀이(스터터)하고 비트를 부숨 — 메일 사이트의 지직거림
    rng = random.Random(5)
    track = silence(LOOP)
    for note, t, length in motif_notes():
        if rng.random() < 0.55:
            continue
        piece = EIGHTH / 4
        reps = rng.choice((2, 3, 4))
        for r in range(reps):
            mix_into(track, tone(freq(note) * rng.choice((1, 2)), piece, pulse, attack=0.001, decay=0.03, sustain=0.4,
                                 release=0.01), t + r * piece, 0.4)
    return crush(track, steps=6, hold=6)


def layer_dark():
    # 404: 낮게 깔린 소리(A1·E2)와 한 옥타브 아래로 느리게 늘인 모티프 — 어둡고 먹먹하게
    track = silence(LOOP)
    for n in ('A1', 'E2'):
        mix_into(track, tone(freq(n), LOOP, sine, attack=2.0, decay=0.5, sustain=0.9, release=2.0, vib=0.003, vib_rate=0.3), 0, 0.5)
    for k, phrase in enumerate(MOTIF):                           # 모티프의 강세 음(0·8칸)만 길고 낮게 — 느리고 먹먹하게
        for note, start, length in phrase:
            if start in (0, 8):
                mix_into(track, tone(freq(down(note)), EIGHTH * 7, sine, attack=0.3, decay=0.3, sustain=0.6, release=0.6, detune=0.01),
                         section_start(k) + start * EIGHTH, 0.35)
    return lowpass(track, 0.9)


def layer_boss():
    # 보스: 일그러진 톱니 베이스 16분음표 + 강한 킥(정박마다) + 두 마디마다 쾅
    track = silence(LOOP)
    six = EIGHTH / 2
    for k, root in enumerate(ROOTS):
        for i in range(32):
            mix_into(track, tone(freq(root), six * 0.9, saw, attack=0.002, decay=0.05, sustain=0.7, release=0.02), section_start(k) + i * six, 0.5)
    for b in range(32):
        mix_into(track, kick(), b * BEAT, 1.0)
        if b % 8 == 0:
            mix_into(track, noise(1.0, decay=0.9, seed=300 + b, smooth=0.1), b * BEAT, 0.35)
    return clip(lowpass(track, 0.6), 2.5)


def layer_boss_lead():
    # 보스 변주: 모티프를 두 배 빠르게 압축(2마디 → 1마디)해 두 번, 음마다 반음 아래 꾸밈음 + 마디 끝 사이렌 두 음
    track = silence(LOOP)
    six = EIGHTH / 2
    for k, phrase in enumerate(MOTIF):
        for rep in range(2):
            base = section_start(k) + rep * BAR
            for note, start, length in phrase:
                t = base + start * six
                f = freq(note)
                mix_into(track, tone(f * 2 ** (-1 / 12), six * 0.4, saw, attack=0.001, decay=0.03, sustain=0.3, release=0.01), t, 0.25)
                mix_into(track, tone(f, length * six * 0.9, lambda p: pulse(p, 0.3), attack=0.002, decay=0.06, sustain=0.6,
                                     release=0.02, vib=0.006, vib_rate=8), t + six * 0.4, 0.5)
            for s in range(4):                                   # 사이렌: E5 ↔ F5 번갈아 (반음 — 경보처럼)
                mix_into(track, tone(freq('F5' if s % 2 else 'E5'), EIGHTH, tri, attack=0.01, decay=0.05, sustain=0.6, release=0.02),
                         base + BAR - BEAT * 2 + s * EIGHTH, 0.3)
    return clip(lowpass(track, 0.3), 1.6)


def layer_boss_drive():
    # 보스 파트 3: 2마디마다 커지는 16분음표 스네어 롤 + 4마디마다 크래시 + 모티프 강세 음을 두 옥타브 위에서 찌름
    track = silence(LOOP)
    six = EIGHTH / 2
    for k in range(4):
        for i in range(32):
            mix_into(track, snare(500 + k * 32 + i), section_start(k) + i * six, 0.08 + 0.3 * (i / 31) ** 2)
        if k % 2 == 0:
            mix_into(track, noise(1.4, decay=1.2, seed=700 + k, smooth=0.05), section_start(k), 0.45)
        for note, start, length in MOTIF[k]:
            if start in (0, 6, 8, 14):
                f = freq(note) * 2
                mix_into(track, tone(f, six * 0.5, saw, attack=0.001, decay=0.03, sustain=0.2, release=0.01), section_start(k) + start * EIGHTH, 0.3)
    return clip(track, 1.4)


LAYERS = {'pad': layer_pad, 'bass': layer_bass, 'arp': layer_arp, 'drums': layer_drums, 'lead': layer_lead,
          'counter': layer_counter, 'glitch': layer_glitch, 'dark': layer_dark, 'boss': layer_boss, 'boss_lead': layer_boss_lead,
          'boss_drive': layer_boss_drive}

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    only = sys.argv[1:] or list(LAYERS)
    for name in only:
        save(os.path.join(OUT, name + '.wav'), LAYERS[name]())
        print('made', name)
