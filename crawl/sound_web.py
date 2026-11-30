# 소리 — 웹(pygame.mixer) 버전. sound_pico.py와 하는 일·함수가 같다. 웹 빌드는 소리를 .ogg로 바꿔 넣는다 (pygbag은 ogg만).
# 배경음 층은 고정 채널에서 소리 0으로 한꺼번에 틀어 두고 크기만 옮긴다 (박자가 늘 맞음).
import os

import pygame

import config

layers = {}          # 층 이름 → {'snd', 'ch'(Channel), 'vol', 'want', 'fade'}
effects = {}
steps = {}
last_step = [0.0]
clock = [0.0]
muted = [False]
ready = [False]
last_play = {}
ducking = 1.0


def find(folder, name):
    # 웹 빌드는 .ogg, 데스크톱에서 웹 모드를 시험할 땐 .wav
    for ext in ('.ogg', '.wav'):
        path = os.path.join(folder, name + ext)
        if os.path.exists(path):
            return path
    return None


def load():
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init()
        pygame.mixer.set_num_channels(config.SOUND_CHANNELS)
        pygame.mixer.set_reserved(len(config.BGM_LAYERS))            # 앞 채널들은 배경음 층 전용
        for ch, name in enumerate(config.BGM_LAYERS):
            path = find(config.BGM_DIR, name)
            if path is None:
                continue
            layers[name] = {'snd': pygame.mixer.Sound(path), 'ch': pygame.mixer.Channel(ch), 'vol': 0.0, 'want': 0.0,
                            'fade': config.BGM_FADE}
        for layer in layers.values():
            layer['ch'].set_volume(0.0)
            layer['ch'].play(layer['snd'], loops=-1)
        if os.path.isdir(config.SFX_DIR):
            for f in os.listdir(config.SFX_DIR):
                if f.endswith(('.ogg', '.wav')):
                    effects.setdefault(f[:-4], pygame.mixer.Sound(os.path.join(config.SFX_DIR, f)))
        if os.path.isdir(config.STEP_DIR):
            for f in os.listdir(config.STEP_DIR):
                if f.endswith(('.ogg', '.wav')):
                    kind, num = f[:-4].split('_')
                    steps.setdefault((kind, int(num)), pygame.mixer.Sound(os.path.join(config.STEP_DIR, f)))
        ready[0] = True
    except Exception:
        ready[0] = False


def set_layers(names, fade=None):
    for name, layer in layers.items():
        layer['want'] = config.BGM_LEVEL.get(name, 1.0) if name in names else 0.0
        layer['fade'] = fade if fade is not None else config.BGM_FADE


def duck(k):
    global ducking
    ducking = k


def update(dt):
    clock[0] += dt
    if not ready[0]:
        return
    for layer in layers.values():
        step_ = dt / max(0.01, layer['fade'])
        want = layer['want'] * ducking
        if layer['vol'] < want:
            layer['vol'] = min(want, layer['vol'] + step_)
        else:
            layer['vol'] = max(want, layer['vol'] - step_)
        layer['ch'].set_volume(0.0 if muted[0] else layer['vol'] * config.BGM_VOLUME)


def play(name, volume=1.0):
    if not ready[0] or muted[0] or name not in effects:
        return
    if clock[0] - last_play.get(name, -1.0) < config.SFX_GAP:
        return
    last_play[name] = clock[0]
    ch = effects[name].play()
    if ch is not None:
        ch.set_volume(max(0.0, min(1.0, volume * config.SFX_VOLUME)))


def step(kind, x):
    if not ready[0] or muted[0] or clock[0] - last_step[0] < config.STEP_GAP:
        return
    n = len([k for k in steps if k[0] == kind])
    if n == 0:
        return
    i = max(0, min(n - 1, int(x / config.SCREEN_W * n)))
    ch = steps[(kind, i)].play()
    if ch is not None:
        ch.set_volume(config.STEP_VOLUME * config.SFX_VOLUME)
        last_step[0] = clock[0]


def toggle_mute():
    muted[0] = not muted[0]
