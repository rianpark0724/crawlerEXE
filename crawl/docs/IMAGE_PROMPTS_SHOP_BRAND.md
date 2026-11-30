# W·E·B 마켓 로고 심볼 (S20)

쇼핑몰 머리글 왼쪽의 로고 **심볼**(그림 부분)만 그림 AI로 만든다. 글자 'W·E·B 마켓'은 게임이 옆에 따로 쓴다 — 그림에 글자를 넣지 않는다.
심볼은 흰색 한 가지로 받아 게임이 색을 입힌다(검은 머리글 위에서 흰색). 실제 쇼핑몰 로고(웃는 화살표, 장바구니 아이콘 등)와 닮지 않게.

## 받는 법
1. 아래 프롬프트를 그림 AI에 넣는다 (GPT 이미지 권장). 마음에 드는 것을 고른다.
2. 자른다 (검은 배경 → 투명, 흰 그림만 남김):
   ```
   python tools/cut_icons.py 받은그림.png --name shop_logo
   ```
   → `assets/images/icons/shop_logo.png` — 게임을 켜면 머리글의 임시 심볼(둥근 네모 + 점 셋) 대신 나온다.

## 콘셉트 — '탭 달린 쇼핑백'
웹 브라우저의 **탭**(창 위에 튀어나온 둥근 사다리꼴 손잡이)이 달린 **쇼핑백**. 가방 손잡이는 **고리 두 개가 엮인 사슬(링크 기호)**로 되어 있고,
가방 앞면에는 **점 세 개**가 가로로 나란히 있어 W·E·B의 가운뎃점(·)을 떠올리게 한다. '웹페이지 속 시장'이라는 뜻.

## 프롬프트
```
A minimal original brand symbol for a fictional online marketplace, pure white (#FFFFFF) shape on a solid pure black
(#000000) background, flat vector logo style, no gradients, no shading, no text, no letters.
The symbol: a rounded shopping bag whose top edge has a small rounded browser-tab shape rising from its left side (like a
web browser tab), the bag handle is made of two interlocking chain links (a hyperlink symbol) arching over the top, and three
small solid dots in a horizontal row across the front of the bag. Bold, simple, geometric, readable at 32 pixels.
Must not resemble any existing company's logo (no smile arrows, no cart icons, no letter 'a').
Centered, about 70% of a square 1024x1024 image.
```

## 대안 (첫 콘셉트가 마음에 안 들 때)
- **커서 가격표**: 마우스 커서 화살표의 끝에 구멍 뚫린 가격표가 달린 모양 — `a mouse cursor arrow whose tail is shaped like a price tag with a punched hole`.
- **세 마디 상자**: 둥근 네모 상자 세 개가 비스듬히 이어진 모양(크롤러의 몸을 닮은 택배 상자 줄) — `three rounded square parcels connected diagonally in a chain, like a tiny caterpillar of boxes`.

## 상태
| 상태 | 파일 |
|---|---|
| 완료 | icons/shop_logo.png |
