# 소리 합성 도구 (S17) — 표준 라이브러리(math, random, wave, array)만으로 소리를 만들어 .wav로 저장한다.
# 배경음(make_music.py)과 효과음(make_sfx.py)이 같이 쓴다. 게임 실행 중에는 쓰지 않는다 (미리 만들어 둔 .wav를 읽음).
#
# 소리 = 숫자 목록(샘플, -1 ~ 1). 1초에 SR개. 음 하나 = 파형(osc) × 소리 크기 변화(envelope).
import array
import math
import random
import wave

SR = 22050                          # 1초에 샘플 수 (게임이 44.1kHz로 늘려 재생)
NOTE = {'C': -9, 'D': -7, 'E': -5, 'F': -4, 'G': -2, 'A': 0, 'B': 2}


def freq(name):
    # 'A4' → 440Hz, 'C5' → 523Hz … (반음마다 2^(1/12)배)
    n = NOTE[name[0]] + (1 if '#' in name else 0)
    octave = int(name[-1])
    return 440.0 * 2 ** ((n + (octave - 4) * 12) / 12)


def silence(seconds):
    return [0.0] * int(seconds * SR)


# ── 파형 (위상 p: 0~1 한 바퀴) ──
def sine(p):
    return math.sin(2 * math.pi * p)


def tri(p):
    return 4 * abs(p - 0.5) - 1


def saw(p):
    return 2 * p - 1


def pulse(p, width=0.5):
    return 1.0 if p < width else -1.0


def tone(f, seconds, wave_fn=sine, attack=0.01, decay=0.1, sustain=0.7, release=0.1, vib=0.0, vib_rate=5.0, slide=0.0, detune=0.0):
    # 음 하나: 주파수 f, 길이 seconds. ADSR(올라감·줄어듦·유지·사라짐)로 소리 크기 변화
    # vib: 떨림 폭(반음 비율), slide: 끝까지 주파수가 이만큼 배 변함(0.5 = 한 옥타브 내려감), detune: 살짝 어긋난 두 번째 소리
    n = int(seconds * SR)
    out = [0.0] * n
    p = p2 = 0.0
    for i in range(n):
        t = i / SR
        k = i / n
        f_now = f * (1 + (slide - 1) * k if slide else 1) * (1 + vib * math.sin(2 * math.pi * vib_rate * t))
        p = (p + f_now / SR) % 1
        v = wave_fn(p)
        if detune:
            p2 = (p2 + f_now * (1 + detune) / SR) % 1
            v = (v + wave_fn(p2)) * 0.5
        out[i] = v * envelope(t, seconds, attack, decay, sustain, release)
    return out


def envelope(t, length, attack, decay, sustain, release):
    if t < attack:
        return t / attack
    if t < attack + decay:
        return 1 - (1 - sustain) * (t - attack) / decay
    if t > length - release:
        return sustain * max(0.0, (length - t) / release)
    return sustain


def noise(seconds, attack=0.002, decay=0.1, sustain=0.0, release=0.02, seed=1, smooth=0.0):
    # 잡음 (드럼·바람·지직). smooth: 0~0.98 — 클수록 낮고 둔한 소리 (간단한 저역 통과)
    rng = random.Random(seed)
    n = int(seconds * SR)
    out, last = [0.0] * n, 0.0
    for i in range(n):
        v = rng.uniform(-1, 1)
        last = last * smooth + v * (1 - smooth)
        out[i] = last * envelope(i / SR, seconds, attack, decay, sustain, release)
    return out


def lowpass(samples, amount):
    # 부드럽게 (amount 0~0.99, 클수록 높은 소리가 깎임)
    out, last = [0.0] * len(samples), 0.0
    for i, v in enumerate(samples):
        last = last * amount + v * (1 - amount)
        out[i] = last
    return out


def crush(samples, steps=8, hold=4):
    # 비트 부수기 (지직거리는 디지털 소리): 크기를 steps단계로, hold샘플씩 같은 값
    out = [0.0] * len(samples)
    v = 0.0
    for i, s in enumerate(samples):
        if i % hold == 0:
            v = round(s * steps) / steps
        out[i] = v
    return out


def clip(samples, drive=2.0):
    # 일그러뜨림: 키운 뒤 부드럽게 잘라냄 (tanh)
    return [math.tanh(v * drive) for v in samples]


def mix_into(track, samples, at, gain=1.0):
    # track의 at초 자리에 samples를 더함 (넘치면 처음으로 돌아감 — 반복 음악이 끊김 없이 이어지게)
    start = int(at * SR)
    n = len(track)
    for i, v in enumerate(samples):
        track[(start + i) % n] += v * gain


def normalize(samples, peak=0.9):
    m = max(1e-9, max(abs(v) for v in samples))
    return [v * peak / m for v in samples]


def save(path, samples, peak=0.9):
    # 16비트 모노 .wav로 저장
    data = array.array('h', (int(max(-1.0, min(1.0, v)) * 32767) for v in normalize(samples, peak)))
    with wave.open(path, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
