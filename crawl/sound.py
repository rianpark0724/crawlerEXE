# 소리 (S17) — 배경음 층(스템)과 효과음. 소리 파일은 tools/make_music.py · make_sfx.py가 미리 만든 .wav.
#
# 배경음: 층마다 고정 채널을 하나씩 잡아 게임을 켤 때 '한꺼번에' 소리 0으로 틀어 둔다 (같은 길이라 박자가 늘 맞음).
#         장소가 바뀌면 set_layers로 켤 층을 정하고, update가 층마다 소리 크기를 천천히 옮겨 자연스럽게 겹쳐 넘어감.
# 효과음: 남은 채널에서 play(이름).
# 오디오 장치가 없거나 파일이 없으면 조용히 넘어감 (게임은 계속).
import os

import pico2d
from sdl2.sdlmixer import Mix_AllocateChannels, Mix_ReserveChannels, Mix_PlayChannel, Mix_Volume

import config

layers = {}          # 층 이름 → {'wav', 'ch'(고정 채널), 'vol'(지금 0~1), 'want'(목표 0~1), 'fade'(초)}
effects = {}         # 효과음 이름 → Wav
muted = [False]
ready = [False]


def load():
    # 창(오디오)이 열린 뒤 한 번: 채널 확보 → 층을 고정 채널에서 소리 0으로 반복 재생 시작 → 효과음 읽기
    try:
        Mix_AllocateChannels(config.SOUND_CHANNELS)
        Mix_ReserveChannels(len(config.BGM_LAYERS))                # 앞 채널들은 배경음 층 전용 (효과음이 못 빼앗게)
        for ch, name in enumerate(config.BGM_LAYERS):
            path = os.path.join(config.BGM_DIR, name + '.wav')
            if not os.path.exists(path):
                continue
            wav = pico2d.load_wav(path)
            layers[name] = {'wav': wav, 'ch': ch, 'vol': 0.0, 'want': 0.0, 'fade': config.BGM_FADE}
        for name, layer in layers.items():                         # 한 프레임 안에 한꺼번에 시작 → 박자가 맞음
            Mix_Volume(layer['ch'], 0)
            Mix_PlayChannel(layer['ch'], layer['wav'].wav, -1)
        if os.path.isdir(config.SFX_DIR):
            for f in os.listdir(config.SFX_DIR):
                if f.endswith('.wav'):
                    effects[f[:-4]] = pico2d.load_wav(os.path.join(config.SFX_DIR, f))
        ready[0] = True
    except Exception:
        ready[0] = False                                           # 소리 없이 계속


def set_layers(names, fade=None):
    # 켤 층들 (나머지는 꺼짐). 층마다 크기는 config.BGM_LEVEL, fade초 동안 천천히
    for name, layer in layers.items():
        layer['want'] = config.BGM_LEVEL.get(name, 1.0) if name in names else 0.0
        layer['fade'] = fade if fade is not None else config.BGM_FADE


def duck(k):
    # 배경음 전체를 잠깐 낮추거나(0~1) 되돌림 (전송 창 등) — 층마다 목표 크기에 곱함
    global ducking
    ducking = k


ducking = 1.0


def update(dt):
    # 층마다 지금 크기를 목표 쪽으로 (fade초에 0 → 1만큼) 옮기고 채널 크기에 반영
    if not ready[0]:
        return
    for layer in layers.values():
        step = dt / max(0.01, layer['fade'])
        want = layer['want'] * ducking
        if layer['vol'] < want:
            layer['vol'] = min(want, layer['vol'] + step)
        else:
            layer['vol'] = max(want, layer['vol'] - step)
        level = 0.0 if muted[0] else layer['vol'] * config.BGM_VOLUME
        Mix_Volume(layer['ch'], int(128 * level))


def play(name, volume=1.0):
    # 효과음 한 번 (없으면 그냥 넘어감)
    if not ready[0] or muted[0] or name not in effects:
        return
    ch = Mix_PlayChannel(-1, effects[name].wav, 0)
    if ch >= 0:
        Mix_Volume(ch, int(128 * max(0.0, min(1.0, volume * config.SFX_VOLUME))))


def toggle_mute():
    muted[0] = not muted[0]
