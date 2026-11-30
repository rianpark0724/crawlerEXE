# Wiki figure image prompts (S20)

위키 문서 figure용 학술적 기술 도해 6장. 사용자 피드백(2026-11-30)에 따라 판타지 디오라마를 컴퓨터 과학 백과사전 스타일로 전면 교체했다. 실제 개념의 구조와 흐름을 표현하며, 생물·풍경·발광 장식은 사용하지 않는다.

> 받은 그림은 사진 대신 **구조도(다이어그램) 스타일** — 그림 설명(caption)도 구조도에 맞게 고침.

Mode: built-in image_gen. 저장 경로: `assets/images/wiki/`. 게임 표시 크기 220 × 150, 백신 180 × 200의 4배 PNG.

## 공통 프롬프트

> Use case: scientific-educational. A publication-quality computer science encyclopedia figure. Restrained academic technical diagram, flat precise linework, white background, charcoal outlines, very light gray fills and muted blue functional accents; muted red only for blocked or unsafe data. Rigorous alignment and clear visual hierarchy. Diagram must remain readable as a small encyclopedia thumbnail. No fantasy, no creatures, no anthropomorphism, no landscape, no glow, no dramatic lighting, no photorealistic diorama, no decorative 3D, no logos, no letters, no numbers, no labels or readable text. Use simple geometric symbols and directional arrows to explain the actual computing concept.

| 상태 | 파일 | 크기 | 문서 |
|---|---|---|---|
| 완료 | wiki/spider.png | 880 × 600 | 스파이더 |
| 완료 | wiki/cookie.png | 880 × 600 | 쿠키 |
| 완료 | wiki/firewall.png | 880 × 600 | 방화벽 |
| 완료 | wiki/vaccine.png | 720 × 800 (세로) | 백신 |
| 완료 | wiki/webpage.png | 880 × 600 | 웹페이지 |
| 완료 | wiki/cache.png | 880 × 600 | 캐시 |

## wiki/spider.png

(공통) + Explain web spider crawling: a small directed network of seven rectangular webpage nodes, each containing a few gray horizontal strokes and a blue link stroke. A clear blue traversal path moves from the upper-left seed page through several linked pages; other links thin gray. Show hyperlink graph structure, not a literal spider web or animal. Landscape composition 880 by 600 pixels.

## wiki/cookie.png

(공통) + Explain HTTP cookie persistence: a browser panel on the left and a server on the right, with two clearly separated horizontal exchanges. Upper exchange: response arrow from server to browser carries a small blue rectangular cookie token into a browser-local storage compartment. Lower exchange: subsequent request arrow from browser to server carries the same token. Cookie is a data record with two small abstract fields, never a baked cookie or footprints. Simple schematic. Landscape composition 880 by 600 pixels.

## wiki/firewall.png

(공통) + Explain network packet filtering: a left network source, a central vertical firewall boundary containing a compact rule-check grid, and a right protected computer. Three blue packet rectangles follow straight arrows through allowed channels to the right. Two muted-red packet rectangles stop at the boundary with short perpendicular stop bars, no onward red arrows. Firewall is a logical filter, not a brick wall. Landscape composition 880 by 600 pixels.

## wiki/vaccine.png

(공통) + Explain antivirus inspection in a vertically arranged technical schematic. At top three neutral document-file outlines enter a rectangular scanning module; within module a magnifying lens inspects a small matrix of data cells, one muted-red pattern matching a reference pattern. At bottom output branches: clean blue document on left and red suspect document inside a bounded quarantine compartment on right. Plain scientific workflow, no robot, eye, shield character, orbit rings, crosses or medical imagery. Portrait composition 720 by 800 pixels.

## wiki/webpage.png

(공통) + Explain webpage anatomy using a front-facing browser document wireframe and simplified DOM hierarchy. Main central webpage rectangle has a header band, navigation strip, two-column content area with text represented by neutral strokes and image represented by plain gray rectangle, and footer band. On the right a compact branching tree of small rectangles corresponds to those nested page sections, with fine leader lines. Strictly two-dimensional layout, no terrain or aerial landscape. Landscape composition 880 by 600 pixels.

## wiki/cache.png

(공통) + Explain cache lookup with a left client, central small cache memory grid, and right origin server. Two distinct horizontal paths: upper blue hit path returns from an occupied cache cell directly to client; lower gray miss path continues from an empty cache cell to origin server, with a blue return path populating that cache cell and returning to client. Distinct arrows, simple page rectangles as stored data; no warehouse, shelves, boxes, animals or physical room. Landscape composition 880 by 600 pixels.
