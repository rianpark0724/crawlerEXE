# 아이콘 요청서 (S20 — 동영상 사이트 UI 아이콘)

동영상 사이트의 단추 아이콘(메뉴·검색·재생·좋아요 …)을 그림으로 바꾼다. 지금은 선·사각형으로 대충 그린 모양이 대신 나온다.

## 받는 법 — 시트 한 장으로
아이콘끼리 선 굵기·모서리 모양이 맞아야 해서 **24개를 한 장(6×4 격자)에 한 번에** 만든다.

1. 아래 **시트 프롬프트**를 그림 AI(GPT 이미지 등)에 그대로 넣는다.
2. 받은 그림을 아무 데나 저장하고 자른다:
   ```
   python tools/cut_icons.py 받은그림.png
   ```
   → `assets/images/icons/<이름>.png` 24개 (96×96, 흰 아이콘 + 투명 배경)가 생긴다.
3. 게임을 켜면 바로 바뀐다. 색은 게임이 모드에 맞춰 입힌다(다크: 흰색, 화이트: 검은색, 플레이어 위: 흰색, 쇼츠 로고: 빨강).
4. 몇 개만 마음에 안 들면 그 아이콘만 따로 만들어(아래 **한 개씩 프롬프트**) 다시 넣는다:
   ```
   python tools/cut_icons.py like.png --name like
   ```

## 규칙 (모든 아이콘)
- **검은 배경(#000000)에 흰색(#FFFFFF) 아이콘만.** 회색·색·그라데이션·그림자·광택 없음. (자르는 도구가 밝기를 투명도로 바꿈)
- **선 아이콘(outline)**, 선 굵기 일정, 끝과 모서리는 둥글게. 실제 동영상 사이트에서 흔히 보는 단순한 UI 아이콘 느낌.
  예외: 재생·일시정지·이전·다음은 **꽉 찬(filled)** 모양 (실제 플레이어처럼).
- **글자·숫자·로고 없음.** 단 `cc`(자막)는 'CC' 두 글자가 아이콘 자체라 허용.
- 칸마다 아이콘 하나, 칸 가운데, 칸의 약 60% 크기. **칸 사이 선·번호·이름표를 그리지 않는다.**
- 특정 회사 아이콘을 그대로 베끼지 않는다 — 일반적인 모양으로.

## 시트 순서 (왼쪽 위부터 한 줄에 6개)
| 칸 | 이름 | 모양 | 쓰는 곳 |
|---|---|---|---|
| 1 | `menu` | 가로줄 세 개 (햄버거) | 머리글 맨 왼쪽 |
| 2 | `search` | 돋보기 (동그라미 + 오른쪽 아래 손잡이) | 검색 단추 |
| 3 | `mic` | 마이크 (둥근 캡슐 + 받침 곡선 + 짧은 다리) | 음성 검색 |
| 4 | `create` | 비디오카메라 모양 안에 + | '만들기' 단추 |
| 5 | `bell` | 종 (아래 작은 추) | 알림 |
| 6 | `more_vert` | 세로 점 세 개 ⋮ | 추천 영상 카드 (호버 때) |
| 7 | `play` | 오른쪽을 향한 꽉 찬 삼각형 | (예비) |
| 8 | `pause` | 꽉 찬 세로 막대 두 개 | 플레이어 |
| 9 | `prev` | 세로 막대 + 왼쪽을 향한 꽉 찬 삼각형 | 플레이어 |
| 10 | `next` | 오른쪽을 향한 꽉 찬 삼각형 + 세로 막대 | 플레이어 |
| 11 | `volume` | 스피커 + 소리 물결 두 줄 | 플레이어 |
| 12 | `cc` | 둥근 사각형 안에 'CC' | 자막 |
| 13 | `settings` | 톱니바퀴 (가운데 구멍) | 설정 |
| 14 | `theater` | 가로로 넓은 직사각형 테두리 | 극장 모드 |
| 15 | `fullscreen` | 네 모서리의 ㄱ자 꺾쇠 넷 | 전체 화면 |
| 16 | `like` | 엄지척 손 (위로) | 좋아요 |
| 17 | `dislike` | 엄지 아래 손 | 싫어요 |
| 18 | `share` | 오른쪽으로 휘어 나가는 화살표 | 공유 |
| 19 | `save` | 책갈피 리본 (아래가 V로 파임) | 저장 |
| 20 | `more_horiz` | 가로 점 세 개 ⋯ | 더보기 |
| 21 | `comment` | 말풍선 (점 셋 없이) | 쇼츠 댓글 |
| 22 | `remix` | 서로 엇갈린 두 화살표가 도는 고리 | 쇼츠 리믹스 |
| 23 | `shorts` | 기울어진 둥근 책갈피 모양 안에 재생 삼각형 (쇼츠 로고처럼, 단 실제 로고와 다르게) | 쇼츠 선반 머리 |
| 24 | `sort` | 아래로 갈수록 짧아지는 가로줄 셋 | 댓글 정렬 |

## 시트 프롬프트 (이걸 그대로)
```
A UI icon sheet: exactly 24 simple user-interface icons arranged in a perfectly even grid of 6 columns and 4 rows,
pure white (#FFFFFF) icons on a solid pure black (#000000) background. 3:2 landscape image, 1536x1024.
Style: clean minimal outline icons like a modern video-sharing website's interface, uniform medium stroke width,
rounded line caps and corners, flat, no shading, no gradients, no color, no shadows, no glow.
Each icon is centered in its own grid cell and occupies about 60% of the cell. No grid lines, no borders, no labels,
no numbers, no text anywhere (except the letters CC inside icon 12). No real company logos.

Row 1 (left to right): 1 hamburger menu (three horizontal lines); 2 magnifying glass; 3 microphone (capsule with stand arc
and short stem); 4 video camera with a plus sign inside; 5 notification bell with small clapper; 6 vertical three dots.
Row 2: 7 solid right-pointing play triangle; 8 solid pause (two vertical bars); 9 solid previous-track (bar + left triangle);
10 solid next-track (right triangle + bar); 11 speaker with two sound waves; 12 rounded rectangle containing the letters CC.
Row 3: 13 gear cog with center hole; 14 wide horizontal rectangle outline (theater mode); 15 fullscreen (four corner brackets);
16 thumbs-up hand; 17 thumbs-down hand; 18 curved share arrow pointing right.
Row 4: 19 bookmark ribbon with V-notch bottom; 20 horizontal three dots; 21 speech bubble; 22 remix loop (two curved arrows
chasing each other in a loop); 23 tilted rounded tag shape with a play triangle inside (short-video symbol, generic);
24 sort icon (three horizontal lines getting shorter downward).
Icons 7, 8, 9, 10 are filled solid shapes; all others are outline icons.
```

## 한 개씩 프롬프트 (다시 만들 때)
```
A single simple user-interface icon: <모양 설명 — 위 표의 영어 표현>, pure white (#FFFFFF) on solid pure black (#000000)
background, centered, about 60% of the square image, clean minimal outline style, uniform medium stroke width, rounded caps,
flat, no shading, no color, no text, no logos. Square 512x512.
```

## 상태
| 상태 | 메모 |
|---|---|
| 완료 | 시트 한 장 (24개), assets/images/icons에 96×96 투명 PNG 저장 |
