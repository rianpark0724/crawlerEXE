# 메일 아이콘 · 동영상/메일 로고 요청서 (S20)

세 가지를 받는다. 모두 **검은 배경에 흰 그림**으로 받아 `tools/cut_icons.py`로 자르면 흰 그림 + 투명 배경이 되고, 게임이 색을 입힌다.

| 상태 | 무엇 | 자르는 명령 | 파일 |
|---|---|---|---|
| 완료 | 메일 아이콘 시트 24개 | `python tools/cut_icons.py 받은그림.png --sheet mail` | icons/inbox.png … icons/emoji.png |
| 완료 | 동영상 사이트 로고 심볼 | `python tools/cut_icons.py 받은그림.png --name video_logo` | icons/video_logo.png (빨강을 입힘) |
| 완료 | 메일 사이트 로고 심볼 | `python tools/cut_icons.py 받은그림.png --name mail_logo` | icons/mail_logo.png (빨강을 입힘) |

그림이 오기 전에는 지금 도형·짧은 글자가 대신 보인다.

---

## 1. 메일 아이콘 시트 (6×4, 24개)

동영상 시트(`docs/IMAGE_PROMPTS_ICONS.md`)와 같은 스타일이어야 한다 — 같은 대화에서 이어 만들면 좋다.

| 칸 | 이름 | 모양 | 쓰는 곳 |
|---|---|---|---|
| 1 | `inbox` | 받은편지함 (아래가 움푹 파인 트레이) | 폴더 |
| 2 | `star` | 별 (테두리) | 폴더 · 메일 읽기 |
| 3 | `snooze` | 시계 | 폴더 · 다시 알림 |
| 4 | `sent` | 종이비행기 (오른쪽) | 폴더 |
| 5 | `draft` | 모서리 접힌 문서 | 폴더 |
| 6 | `promotions` | 가격표 (구멍 뚫린 꼬리표) | 폴더 · 탭 |
| 7 | `report` | 원 안의 느낌표 | 폴더(스팸함) · 스팸 신고 |
| 8 | `trash` | 휴지통 | 폴더 · 삭제 |
| 9 | `social` | 사람 두 명 | 탭 |
| 10 | `help` | 원 안의 물음표 | 머리글 |
| 11 | `apps` | 3×3 점 | 머리글 |
| 12 | `edit` | 연필 | 편지쓰기 단추 |
| 13 | `archive` | 아래 화살표가 든 상자 | 보관 |
| 14 | `mark_unread` | 오른쪽 위에 점이 붙은 봉투 | 읽지 않음 표시 |
| 15 | `move_to` | 오른쪽 화살표가 든 폴더 | 이동 |
| 16 | `back` | 왼쪽 화살표 | 뒤로 |
| 17 | `print` | 프린터 | 인쇄 |
| 18 | `open_new` | 네모에서 오른쪽 위로 나가는 화살표 | 새 창 |
| 19 | `reply` | 왼쪽으로 휘어 돌아가는 화살표 | 답장 |
| 20 | `reply_all` | 겹친 두 답장 화살표 | 전체답장 |
| 21 | `forward` | 오른쪽으로 휘어 나가는 화살표 | 전달 |
| 22 | `attachment` | 클립 | 첨부 |
| 23 | `refresh` | 원을 그리며 도는 화살표 | 새로고침 |
| 24 | `emoji` | 웃는 얼굴 | 이모지 반응 |

```
A UI icon sheet: exactly 24 simple user-interface icons for a web email app, arranged in a perfectly even grid of 6 columns
and 4 rows, pure white (#FFFFFF) icons on a solid pure black (#000000) background. 3:2 landscape image, 1536x1024.
Style: clean minimal outline icons, uniform medium stroke width, rounded line caps and corners, flat, no shading, no gradients,
no color, no shadows. Each icon centered in its own grid cell, about 60% of the cell. No grid lines, no borders, no labels,
no numbers, no text anywhere. No real company logos.
Row 1: 1 inbox tray; 2 star outline; 3 clock; 4 paper plane pointing right; 5 document with folded corner; 6 price tag with hole.
Row 2: 7 exclamation mark inside a circle; 8 trash can; 9 two people; 10 question mark inside a circle; 11 3x3 grid of dots; 12 pencil.
Row 3: 13 box with a down arrow (archive); 14 envelope with a small dot at top right; 15 folder with a right arrow;
16 left arrow; 17 printer; 18 square with an arrow leaving to the top right.
Row 4: 19 curved reply arrow pointing left; 20 double reply arrows; 21 curved forward arrow pointing right; 22 paper clip;
23 circular refresh arrow; 24 smiling face.
```

---

## 2. 동영상 사이트 로고 심볼 — 'W·E·B 튜브'

지금은 빨간 둥근 네모 + 흰 재생 삼각형(실제 동영상 사이트와 너무 닮음). 오리지널리티 있게 바꾼다. 글자 'W·E·B 튜브'는 게임이 옆에 쓴다.
흰색으로 받아 게임이 **빨강을 입힌다** — 속이 비는 부분(구멍)은 배경색이 비쳐 보이므로 '흰 모양 + 검은 구멍'으로 그리면 된다.

콘셉트: **브라우저 창 모양의 텔레비전** — 위에 작은 탭 하나와 점 셋(창 단추)이 달린 둥근 네모 화면, 화면 가운데에 재생 삼각형이 **구멍**으로 뚫려 있고,
아래에 짧은 다리 두 개(옛날 TV 다리). 크롤러 세계의 '웹에서 보는 TV'.

```
A minimal original brand symbol for a fictional video-sharing website, pure white (#FFFFFF) solid shape on a solid pure black
(#000000) background, flat vector logo, no gradients, no shading, no text, no letters.
The symbol: a rounded rectangle screen shaped like a small web browser window (a little tab rising from its top-left edge and
three tiny dots on its top bar), with a right-pointing play triangle cut out as a black hole in the center, standing on two
short retro TV legs. Bold, simple, geometric, readable at 32 pixels.
Must not resemble any existing company's logo (not a plain red rounded rectangle with a triangle).
Centered, about 70% of a square 1024x1024 image.
```

## 3. 메일 사이트 로고 심볼 — 'W·E·B 메일'

지금은 봉투 + 빨간 V(실제 메일 서비스와 닮음). 게임이 **빨강을 입힌다**.

콘셉트: **고리 사슬 봉투** — 봉투의 덮개 선이 V 대신 **링크 고리 두 개가 엮인 모양**으로 이어져 있고, 봉투 오른쪽 위 모서리가 브라우저 탭처럼 살짝 솟아 있다.

```
A minimal original brand symbol for a fictional web email service, pure white (#FFFFFF) solid shape on a solid pure black
(#000000) background, flat vector logo, no gradients, no shading, no text, no letters.
The symbol: an envelope whose flap line is formed by two interlocking chain links (a hyperlink symbol) instead of a V,
and the envelope's top-right corner rises slightly like a web browser tab. Bold, simple, geometric, readable at 32 pixels.
Must not resemble any existing company's logo (no multicolor M, no plain red V on an envelope).
Centered, about 70% of a square 1024x1024 image.
```
