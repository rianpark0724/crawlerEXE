# 아이콘 시트 자르기 (S20) — 그림 AI가 만든 '검은 바탕에 흰 아이콘 6×4 격자' 한 장을 아이콘 24개로 잘라
# assets/images/icons/<이름>.png (96×96, 흰색 + 투명 배경)로 저장한다. 게임은 그릴 때 흰색에 글색을 입힌다.
# 명세: docs/IMAGE_PROMPTS_ICONS.md
#
# 실행 (crawl 폴더에서)
#   python tools/cut_icons.py 시트.png                 시트 한 장 → 24개
#   python tools/cut_icons.py like.png --name like     아이콘 한 개만 다시 (검은 바탕 흰 아이콘 한 장)
#   python tools/cut_icons.py 시트.png --sheet mail      메일 사이트 시트 (MAIL_NAMES 순서)
#   python tools/cut_icons.py --heart                   꽉 찬 하트(heart_fill.png)를 수식으로 그려 만듦 (쇼츠 '더블탭 좋아요')
# Pillow가 필요하다 (개발 도구 전용 — 게임 실행에는 필요 없음)
import math
import os
import sys

from PIL import Image

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
OUT = os.path.join(BASE, 'assets', 'images', 'icons')
SIZE = 96              # 저장 크기 (px)
MARGIN = 0.1           # 아이콘 둘레 여백 (크기의 비율)
DARK, BRIGHT = 40, 215 # 이 밝기 이하는 투명, 이상은 불투명 (사이는 반투명 — 가장자리 부드럽게)
# 시트 순서 (왼쪽 위부터 한 줄에 6개) — docs/IMAGE_PROMPTS_ICONS.md의 표와 같아야 함
NAMES = ['menu', 'search', 'mic', 'create', 'bell', 'more_vert',
         'play', 'pause', 'prev', 'next', 'volume', 'cc',
         'settings', 'theater', 'fullscreen', 'like', 'dislike', 'share',
         'save', 'more_horiz', 'comment', 'remix', 'shorts', 'sort']
# 메일 사이트 시트 (S20, docs/IMAGE_PROMPTS_MAIL_ICONS.md) — python tools/cut_icons.py 시트.png --sheet mail
MAIL_NAMES = ['inbox', 'star', 'snooze', 'sent', 'draft', 'promotions',
              'report', 'trash', 'social', 'help', 'apps', 'edit',
              'archive', 'mark_unread', 'move_to', 'back', 'print', 'open_new',
              'reply', 'reply_all', 'forward', 'attachment', 'refresh', 'emoji']
SHEETS = {'video': NAMES, 'mail': MAIL_NAMES}
COLS, ROWS = 6, 4


def to_icon(gray):
    # 흑백 그림 한 칸 → 흰색 + 밝기만큼 불투명, 그림이 있는 곳만 잘라 정사각형 가운데에 놓고 SIZE로
    alpha = gray.point(lambda v: 0 if v <= DARK else 255 if v >= BRIGHT else int((v - DARK) * 255 / (BRIGHT - DARK)))
    box = alpha.getbbox()
    if box is None:
        return None
    alpha = alpha.crop(box)
    side = int(max(alpha.size) * (1 + 2 * MARGIN))
    square = Image.new('L', (side, side), 0)
    square.paste(alpha, ((side - alpha.width) // 2, (side - alpha.height) // 2))
    square = square.resize((SIZE, SIZE), Image.LANCZOS)
    icon = Image.new('RGBA', (SIZE, SIZE), (255, 255, 255, 0))
    icon.putalpha(square)
    return icon


def cut_sheet(path, names=NAMES):
    gray = Image.open(path).convert('L')
    cw, ch = gray.width / COLS, gray.height / ROWS
    inset = 0.04                                   # 칸 가장자리는 조금 안쪽부터 (옆 칸 그림이 넘어온 것 빼기)
    done = 0
    for i, name in enumerate(names):
        col, row = i % COLS, i // COLS
        cell = gray.crop((int((col + inset) * cw), int((row + inset) * ch), int((col + 1 - inset) * cw), int((row + 1 - inset) * ch)))
        icon = to_icon(cell)
        if icon is None:
            print('  비어 있음:', name)
            continue
        icon.save(os.path.join(OUT, name + '.png'))
        done += 1
    print('아이콘 %d개 저장 → %s' % (done, OUT))


def make_heart():
    # 하트 곡선 x = 16 sin³t, y = 13 cos t − 5 cos 2t − 2 cos 3t − cos 4t 로 꽉 찬 하트를 4배 크게 그려 줄임 (가장자리 부드럽게)
    from PIL import ImageDraw
    big = SIZE * 4
    pts = []
    for i in range(360):
        t = math.radians(i)
        hx = 16 * math.sin(t) ** 3
        hy = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((big / 2 + hx * big / 34, big * 0.46 - hy * big / 34))   # 폭 32 → 그림 폭의 약 94%
    alpha = Image.new('L', (big, big), 0)
    ImageDraw.Draw(alpha).polygon(pts, fill=255)
    icon = Image.new('RGBA', (SIZE, SIZE), (255, 255, 255, 0))
    icon.putalpha(alpha.resize((SIZE, SIZE), Image.LANCZOS))
    icon.save(os.path.join(OUT, 'heart_fill.png'))
    print('저장: heart_fill')


def main():
    os.makedirs(OUT, exist_ok=True)
    args = sys.argv[1:]
    if not args:
        print(__doc__ or '사용법: python tools/cut_icons.py 시트.png  |  python tools/cut_icons.py 그림.png --name 이름')
        return
    if args == ['--heart']:
        make_heart()
    elif '--name' in args:
        name = args[args.index('--name') + 1]
        icon = to_icon(Image.open(args[0]).convert('L'))
        icon.save(os.path.join(OUT, name + '.png'))
        print('저장:', name)
    elif '--sheet' in args:
        cut_sheet(args[0], SHEETS[args[args.index('--sheet') + 1]])
    else:
        cut_sheet(args[0])


if __name__ == '__main__':
    main()
