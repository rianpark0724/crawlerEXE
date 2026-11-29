# CRAWL.EXE

다리로 밟아서 긁어모으는 웹 크롤러 액션 게임 — 2D 게임 프로그래밍 텀 프로젝트

- 게임공학과 · 2023184013 · 박준서
- Python 3 · pico2d

## 실행
```
pip install pico2d
python main.py
```

## 조작
- 마우스 이동: 이동 · 좌클릭: 질주/돌진 · 우클릭: 무적 액션 · ESC: 일시정지
- F1: 디버그 뷰 · F12(타이틀): 전체 임시 해금 · M: 소리 켜기/끄기

## 문서
- [PRD](docs/PRD.md) — 게임 명세와 작업 계획
- [COMMITS](docs/COMMITS.md) — 커밋 단위 개발 계획
- [CLAUDE.md](CLAUDE.md) — AI 협업 지침
- [AI_LOG.md](AI_LOG.md) — AI 협업 기록

## 영감
Slava Rybin 〈Crawlers〉의 다리 움직임에서 착안. 규칙·설정·코드는 창작.

## 레퍼런스
- 스테이지 1 배경의 화면 구성은 위키백과(Vector 2022 스킨, 어두운 테마)를 참고했다. 문서 내용(웹 크롤러 "생물" 토막글)은 창작이며 실제 위키백과 문서가 아니다. 위키백과 로고는 쓰지 않는다.

## 사운드 출처
배경음·효과음·착지음은 모두 외부 소리 파일 없이 **직접 합성**했다 (파이썬 표준 라이브러리 `wave`·`math`만 사용).
- `tools/synth.py` — 파형(사인·삼각·톱니·사각)·소리 크기 변화(ADSR)·잡음·간단한 필터·일그러짐
- `tools/make_music.py` → `assets/sounds/bgm/` — 하나의 모티프를 공유하는 배경음 층 11개 (A단조, 112 BPM, 8마디 반복). 게임은 층을 한꺼번에 틀어 두고 장소에 따라 크기만 바꾼다
- `tools/make_sfx.py` → `assets/sounds/sfx/`, `assets/sounds/step/` — 효과음 23개, 착지음(펜타토닉 10음 × 크롤러 3종)

다시 만들기: `python tools/make_music.py` · `python tools/make_sfx.py`
