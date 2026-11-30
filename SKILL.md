---
name: interior-render-loop
description: 현재 공간 사진·손 배치도·요구사항(메일)·예산을 받아 Blender Cycles 실사 렌더로 리모델링 시안을 만들고, 전후 비교 슬라이더·360° 둘러보기·시트지(그래픽) 시안 비교·견적서를 담은 웹페이지를 판(v1, v2…)마다 새 주소로 배포하는 폐루프. "공간 재구성 시안", "도서관/교실 리모델링 렌더", "사진 보고 블렌더로 실사 렌더", "전후 비교 페이지", "360으로 둘러보게", "시트지 시안", "견적서 뽑아줘", "이 배치도로 다시 렌더" 요청에 사용. 첫 사례는 동이초 도서관(~/agents-demo/archive-blender-room, v1~v14).
---

# interior-render-loop — 공간 재구성 실사 렌더 루프

입력(사진·배치도·요구·예산) → 배치 확정 → 장면 스크립트 → 미리보기 → 최종 렌더 → (360°·시트지 시안) → 페이지·견적 → 판별 배포 → 비용 기록. 판마다 앞 판을 복사해 고치고, 앞 판 주소는 그대로 둔다.

## 0. 시작 전에 확인할 것 (한 번에 묻기)
- **손대면 안 되는 것**: 원목·붙박이·기존 마감, 유지할 가구(예: 하얀 책상). 동이초에서는 이걸 늦게 알아 v9까지 "미화"했다가 v10에서 되돌렸다.
- **예산과 작업 범위**: 예산이 있으면 범위 밖 항목(선반 조명, 신규 가구)은 처음부터 넣지 않는다.
- **배치의 모호한 곳**: 단면·방향처럼 두 가지로 읽히는 지시는 렌더 전에 AskUserQuestion(미리보기 ASCII 단면/평면)으로 하나만 묻는다.
- 치수는 대개 실측이 없다. 사진 원근, 창 샷시(교실 반 칸 등), 책장 칸 수(칸당 약 0.40~0.42m)로 추정하고 페이지에 "가정 치수"로 적는다.

## 1. 프로젝트 폴더
```
<proj>/input/현재/*.jpg      현재 사진 (사람은 흐림 처리 사본 → output/<VER>/before/current_0N.jpg)
<proj>/tex/                  Poly Haven CC0 텍스처·HDRI  (tools/fetch_textures.py <proj>)
<proj>/art/                  표지 아틀라스, 표지판 그림, 키오스크 화면 등
<proj>/film/                 시트지 시안 원화 film_X.png, 문 비율 재단본 door_X.jpg
<proj>/work/<VER>/           판별 스크립트·미리보기·보드
<proj>/output/<VER>/         renders/, img/, pano/, index.html, estimate.html, film.html
<proj>/DONE.md               판별 주소·site id·다시 올리는 명령 (장부)
```
판을 새로 시작할 때: `cp templates/scene.py work/<VER>/scene.py` (또는 직전 판 스크립트 복사) 후 고친다. 실행은 `cd <proj> && VER=<VER> blender -b -P work/<VER>/scene.py -- [옵션]`.

## 2. 장면 스크립트 (templates/scene.py) 고칠 곳
- 맨 위 `HX0, HX1, HY0, HY1` = 방 크기(L, D). 천장 `H`. 벽·창·폴딩도어·비상문은 `wall()`/`window()` 호출부.
- 큰 덩어리는 `# ----` 머리줄로 나뉜다: 벽면(벤치·책장·타이틀 띠판), 학습 구역(책상·의자·TV), 표지 진열 서가, 창가 청음 테이블, 서쪽 하부장, 조명·HDRI, 카메라(`CAMS`), 360(`PANOS`).
- 재질: `mat_tex()`는 박스 투영 PBR(UV 불필요). 원목은 `sat≈1.1, val≈1.6`(회색으로 바래면 sat↑). 도장 책장은 흰색 대신 베이지 `(0.70, 0.60, 0.45)`가 원목과 맞았다.
- 옵션: `--final`(64spp, 100%) `--save`(blend 저장, 텍스처 pack) `--cam=a,b` `--pano`(3072×1536, 48spp) `--film=X --suffix`(시트지 시안 X로 굽고 파일명에 _X).
- 카메라 3대는 현재 사진 1·2·3과 같은 자리·방향(전후 비교용). 눈높이 1.4~1.6m, 14~20mm, 수직선 수직.

## 3. 굽기 순서 (한 번에 Blender 하나만)
1. 미리보기: `--cam=` 2~4대, 35%·48spp(대당 약 20초) → `tools/sheet.py`로 보드 한 장만 본다.
2. 최종: 바뀐 컷만 `--final`. 안 바뀐 컷은 앞 판 `renders/*.png`를 복사해 재사용.
3. 360: `--final --pano` 3지점(대당 약 3~5분). 지점은 문 안쪽·방 가운데·핵심 시설 앞.
4. 긴 굽기는 백그라운드 한 줄 + 완료 알림. 사용자 Blender 프로세스는 절대 죽이지 않는다(내 작업은 TaskStop). `/opt/homebrew/bin/blender`는 래퍼라 pkill이 본체(Blender.app)를 못 죽인다.

## 4. 시트지·그래픽 시안 (도형 그리기 금지, 이미지 생성)
- `codex exec -m gpt-6.1-sol -c model_reasoning_effort="low" -s workspace-write --skip-git-repo-check -C <proj>/film -i ref.png < prompt_X.txt` — **`-i`는 뒤 인자를 다 이미지로 먹으므로 프롬프트는 반드시 stdin**. 3안을 동시에 돌린다.
- 공통 지시문: templates/film_prompt_art.txt(글자 없음) / film_prompt_en.txt(지정 영어 단어만). 참고 사진(기존 벽 장식)을 `-i`로 넘겨 색·모양을 잇는다.
- 문 비율(예: 1.86×2.38m)로 맞출 때 글자·나무가 가장자리에 있으면 **자르지 말고 양옆을 가장자리 색으로 채운다**(F안 READ 잘림 사례).
- 생성 글자는 철자 확인 → 페이지에 "출력용은 업체가 벡터·같은 글꼴로 다시"라고 적는다.
- 비교 페이지: templates/film_page.py (원화 + 문 정면 + 문에서 본 컷).

## 5. 페이지·견적
- templates/page.py: 머리말·가정 치수, 360° 뷰어(WebGL, 외부 요청 0, `SPOTS`의 pos/thetaC/yaw/links), 현재↔제안 슬라이더 3개, 장면 갤러리, 요구사항 대조표, 견적 요약, 알아 둘 점. 텍스트 블록(`PAIRS`, `GALLERY`, `REQS`, `SPOTS`)만 판마다 바꾼다.
- templates/estimate.py: 항목별(수량은 모델 치수, 단가는 시세 추정) → estimate.html + estimate.json(요약을 page.py가 읽음). "단가는 추정, 업체 견적으로 맞춤"과 기기 값 미포함을 반드시 적는다.
- 페이지에 실제 인물·학교명·개인정보가 나가는지 배포 전에 본다(사진 속 사람은 흐림).

## 6. 배포 (판마다 새 주소)
- `tools/deploy.sh <deploy_dir> <이름-접두>` → 새 사이트(`--disable-linking`) + site id로 `--no-build` 배포. **폴더 링크에 기대면 앞 판 주소를 덮어쓴다**(v3가 v2를 덮은 사례).
- 다시 올리기는 `netlify deploy --no-build --dir <dir> --prod --site <ID>`. 주소·ID·명령은 DONE.md에 한 줄씩.

## 7. 닫기
- `python3 ~/.claude/tools/agent_cost.py --since <UTC 시작> --main <세션 jsonl> --label <작업명>` 으로 비용 기록(같은 기간 다른 세션도 합산되니 메인 금액을 따로 말한다).
- 판이 계속 바뀌면 지시서가 바뀔 때 새 세션을 제안한다(동이초는 한 세션에 v3~v14를 이어 받음).

## 걸렸던 것 (다시 밟지 말 것)
- 조명 변수 `L`이 방 길이 `L`을 덮어씀 → 조명은 `Lt`.
- 책장 깊이 뒤 벽에 붙인 글자는 윗판에 가려 안 보임 → 책장 앞선에 띠판을 대고 그 위에 글자.
- 비상문 옆·기둥 위치는 원본 사진과 맞출 것(빈 벽을 넉넉히 잡았다가 지적받음). 화분은 기본으로 넣지 않는다.
- 생성 시안/견적의 숫자·문구는 추정임을 페이지에 밝힌다.
