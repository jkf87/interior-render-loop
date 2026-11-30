# interior-render-loop

현재 공간 사진, 손으로 그린 배치도, 요구사항(메일), 예산을 받아서 **Blender Cycles 실사 렌더로 리모델링 시안**을 만들고, 아래 내용을 담은 웹페이지를 **판(v1, v2 …)마다 새 주소로 배포**하는 Claude Code 스킬입니다.

- 현재 사진과 제안 렌더를 겹쳐 보는 비교 슬라이더
- 360° 둘러보기
- 시트지(그래픽) 시안 비교
- 견적서

첫 사례는 **동이초 도서관 공간 정비**(v2~v14)입니다.

---

## 결과물 — 동이초 도서관

### 최종 판 (v14)

| 페이지 | 주소 |
|---|---|
| 렌더 · 360° 둘러보기 · 전후 비교 | https://library-redesign-v14-5c2ec1.netlify.app |
| 견적서 (안) | https://library-redesign-v14-5c2ec1.netlify.app/estimate.html |
| 비상문 시트지 시안 비교 (A~F) | https://library-redesign-v14-5c2ec1.netlify.app/film.html |

v14의 조건과 작업 범위는 아래와 같습니다.

- **손대지 않는 것:** 원목 기둥·벤치·창 아래 하부장, 연두 벽, 하얀 책상, 유리 폴딩도어
- **작업 범위 (예산 1,000만 원):**
  - 창가 청음 테이블 5석과 의자 (콘센트·USB, 헤드셋 걸이, 펜북·오디오북 받침)
  - 기존 책장을 재활용해 4칸으로 쌓고 베이지로 도장
  - 상단 목공 띠판에 영문 타이틀 「DONGI LIBRARY」
  - 비상문 시트지: 시안 D 「ABC Forest」
  - 서가형(표지 진열) 책장: 기존 입구 책장을 개조
- **견적 합계:** 9,834,000원 (부가세 포함). 단가는 시세로 추정한 값이라 업체 견적으로 맞춰야 합니다.

### 판별 기록

| 판 | 주소 | 바뀐 것 |
|---|---|---|
| v2 | https://library-redesign-v2-1022b1.netlify.app | 첫 실사판, 360° 4지점 (복도가 있는 가정 배치) |
| v3 | https://library-redesign-v3-4207d2.netlify.app | 손 배치도에 맞춰 다시 배치, 유리 폴딩도어, 비상문 세계지도 시트지 |
| v4 | https://library-redesign-v4-bf4f98.netlify.app | 흰 붙박이 서가 벽, 창가 아늑한 청음 공간 |
| v5 | https://library-redesign-v5-06013a.netlify.app | 벽 전체 책장, 소파 깊이를 반으로 줄여 발 넣는 홈 |
| v6 | https://library-redesign-v6-ba9287.netlify.app | 1인 소파 3개와 칸막이 2개, 앞선을 기존 소파 라인에 맞춤 |
| v7 | https://library-redesign-v7-beeedc.netlify.app | 책장 속에 붙박이 청음석 |
| v8 | https://library-redesign-v8-a8f15f.netlify.app | 맨 위 칸 글자 띠 (동이초 · READ DREAM GROW) |
| v9 | https://library-redesign-v9-dd77a4.netlify.app | 새 안: 측면 창가 청음 테이블, 책장 22칸 리폼 |
| v10 | https://library-redesign-v10-4177ef.netlify.app | 현실안: 원목 유지, 베이지 도장, 예산 범위만 |
| v11 | https://library-redesign-v11-0613a4.netlify.app | 비상문 옆 공간을 원본에 맞춤, 첫 견적서 |
| v12 | https://library-redesign-v12-0a1cf6.netlify.app | 360° 둘러보기 3지점, 서가형 책장 |
| v13 | https://library-redesign-v13-aa17a2.netlify.app/film.html | 시트지 시안 A~F (이미지 생성) |
| **v14** | https://library-redesign-v14-5c2ec1.netlify.app | **시안 D 「ABC Forest」 반영 (최종)** |

작업 폴더는 `~/agents-demo/archive-blender-room`입니다. 판별 사이트 ID와 다시 올리는 명령은 그 폴더의 `TASK_v3_DONE.md`에 있습니다.

---

## 설치

```sh
git clone https://github.com/jkf87/interior-render-loop ~/.claude/skills/interior-render-loop
```

Claude Code를 다시 열면 스킬 목록에 `interior-render-loop`이 보입니다. 아래처럼 말하면 이 스킬을 씁니다.

> "이 사진이랑 배치도로 공간 재구성 시안 만들어줘", "블렌더로 실사 렌더해서 전후 비교 페이지", "시트지 시안 3개", "견적서 뽑아줘"

### 필요한 것

| 도구 | 용도 | 확인 명령 |
|---|---|---|
| Blender 5.x (Cycles, Metal/CUDA GPU 권장) | 장면 생성·렌더 | `blender --version` |
| Python 3 + Pillow + numpy | 후처리, 보드, 페이지 생성 | `python3 -c "import PIL, numpy"` |
| Netlify CLI (로그인) | 판별 배포 | `netlify status` |
| Codex CLI (선택) | 시트지 일러스트 이미지 생성 | `codex --version` |
| 글꼴 Pretendard | 장면 속 글자 | `~/Library/Fonts/Pretendard-*.ttf` |

---

## 폴더 구성

```
interior-render-loop/
├── SKILL.md                 Claude가 읽는 절차서 (확인할 것 → 장면 → 굽기 → 시안 → 페이지 → 배포 → 닫기)
├── templates/
│   ├── scene.py             Blender 장면 스크립트 (방·벽·책장·벤치·책상·청음 테이블·카메라·360·렌더 설정)
│   ├── page.py              결과 페이지 생성 (360° 뷰어, 전후 슬라이더, 갤러리, 요구사항 표, 견적 요약)
│   ├── estimate.py          견적서 페이지 + estimate.json
│   ├── film_page.py         시트지 시안 비교 페이지
│   ├── film_prompt_art.txt  시트지 이미지 생성 공통 지시문 (글자 없음)
│   └── film_prompt_en.txt   같은 지시문, 지정한 영어 단어만 허용
└── tools/
    ├── fetch_textures.py    Poly Haven CC0 텍스처·HDRI 내려받기
    ├── sheet.py             검수용 보드 (여러 렌더를 한 장으로)
    └── deploy.sh            새 Netlify 사이트를 만들고 사이트 ID로 배포
```

---

## 사용법 (직접 돌릴 때)

모든 명령은 프로젝트 폴더에서 실행합니다. 스크립트는 환경변수 두 개를 읽습니다.

- `PROJ`: 프로젝트 폴더 (없으면 현재 폴더)
- `VER`: 판 이름 (결과는 `output/<VER>`, 작업 파일은 `work/<VER>`에 생깁니다)

### 1. 프로젝트 준비

```sh
mkdir -p ~/projects/my-room/{input/현재,art,film,work/v1,output/v1/before}
cd ~/projects/my-room
python3 ~/.claude/skills/interior-render-loop/tools/fetch_textures.py .      # tex/ 에 텍스처 6종 + HDRI
cp ~/.claude/skills/interior-render-loop/templates/*.py work/v1/
```

- 현재 사진은 `input/현재/`에 넣습니다. 사람 얼굴을 흐리게 한 사본을 `output/v1/before/current_01.jpg`부터 `current_03.jpg`까지 넣습니다.
- 표지 아틀라스(`art/picture_books.jpg`, 4×3칸)와 표지판 그림(`art/audio_label.jpg`, `art/books_label.jpg`)이 있으면 그대로 쓰입니다. 동이초 폴더의 `work/scene_art/`에서 복사해 와도 됩니다.

### 2. 장면 고치기 (`work/v1/scene.py`)

| 고칠 곳 | 위치 (검색어) |
|---|---|
| 방 크기 L × D, 천장 H | `HX0, HX1, HY0, HY1`, `H = 2.7` |
| 벽·창·문 열린 곳 | `wall(`, `window(` 호출 |
| 원목 기둥·벤치·책장·타이틀 띠판 | `# ---- v10 north wall` 구역 |
| 하얀 책상·의자·이동식 화면 | `study zone kept` 구역 (`table`, `chair_spots`, `tv.done`) |
| 표지 진열 서가 | `faceout_display` |
| 창가 청음 테이블 (5석) | `listening desk` 구역 (`NS`, `CX0`, `DY0/DY1`) |
| 정지 카메라 | `CAMS = {` — 현재 사진 1·2·3과 같은 자리·방향 3대 + 장면 컷 |
| 360° 지점 | `PANOS = {` |
| 시트지 그림 | `door_{FILMK}.jpg` (`film/` 폴더) |

재질 메모:
- 원목은 `mat_tex('pine', 'coated_pine', …, sat=1.08, val=1.6)`입니다.
- 도장 책장은 흰색 대신 베이지 `(0.70, 0.60, 0.45)`가 원목과 어울렸습니다.

### 3. 굽기

```sh
export VER=v1
# 미리보기: 35% · 대당 약 20초
blender -b -P work/v1/scene.py -- --cam=current1,current2,current3
python3 ~/.claude/skills/interior-render-loop/tools/sheet.py work/v1/board.jpg work/v1/previews/*.png

# 최종: 100% · 64샘플 · 대당 약 3~4분 (바뀐 컷만)
blender -b -P work/v1/scene.py -- --final --save --cam=current1,current2,current3,desk,hall

# 360°: 3072×1536 · 48샘플 · 지점당 약 3~5분
blender -b -P work/v1/scene.py -- --final --pano
```

| 옵션 | 뜻 |
|---|---|
| `--final` | 최종 품질 (64샘플, 100%) |
| `--save` | `output/<VER>/scene.blend` 저장 (텍스처 포함) |
| `--cam=a,b` | 지정한 카메라만 렌더 |
| `--pano` | `PANOS`의 360° 지점만 렌더 |
| `--film=X --suffix` | 시트지 `film/door_X.jpg`로 렌더하고 파일명 뒤에 `_X`를 붙임 (시안 비교용) |

Blender는 한 번에 하나만 돌립니다. 두 개를 같이 돌리면 GPU를 나눠 써서 둘 다 느려집니다.

### 4. 시트지 시안 (선택)

```sh
cd film
cp ~/.claude/skills/interior-render-loop/templates/film_prompt_en.txt common.txt
printf '%s\n\n%s\n' "$(cat common.txt)" '시안 D 「ABC Forest」: … 파일명 film_D.png' > prompt_D.txt
codex exec -m gpt-6.1-sol -c model_reasoning_effort="low" -s workspace-write --skip-git-repo-check \
  -C "$PWD" -i ref_wall.png < prompt_D.txt
```

- `-i` 뒤의 인자는 모두 이미지로 읽힙니다. 그래서 **프롬프트는 반드시 stdin(`<`)으로** 넘깁니다.
- 문 비율에 맞출 때 글자가 가장자리에 있으면, 자르지 말고 양옆을 그림 가장자리 색으로 채웁니다.
- 결과물은 `film/door_X.jpg`로 저장하고 `--film=X --suffix`로 렌더합니다. 비교 페이지는 `film_page.py`로 만듭니다.

### 5. 페이지와 견적

```sh
python3 work/v1/estimate.py      # output/v1/estimate.html + work/v1/estimate.json
python3 work/v1/page.py          # output/v1/index.html (렌더를 base64로 넣은 단일 파일, 오프라인에서도 열림)
python3 work/v1/film_page.py     # output/v1/film.html (시안 비교, 선택)
```

- `page.py`에서는 텍스트 블록만 고칩니다: `PAIRS`(전후 비교 3쌍), `GALLERY`, `REQS`(요구사항 대조), `SPOTS`(360° 지점과 이동 링크).
- `estimate.py`에서는 `GROUPS`의 품목·단위·수량·단가를 고칩니다. 수량은 모델 치수에서 가져오고, 단가는 추정치라고 페이지에 적습니다.

### 6. 배포 (판마다 새 주소)

```sh
mkdir -p deploy_v1 && cp output/v1/{index,estimate,film}.html deploy_v1/
sh ~/.claude/skills/interior-render-loop/tools/deploy.sh deploy_v1 my-room-v1
# → Production URL 과 site id 출력. DONE.md 에 기록
# 같은 판 다시 올리기: netlify deploy --no-build --dir deploy_v1 --prod --site <site id>
```

`netlify deploy`를 `--site` 없이 쓰면 폴더에 연결된 이전 판 주소를 덮어씁니다(v3가 v2를 덮은 적이 있습니다). 반드시 사이트 ID로 배포합니다.

---

## 처음 묻고 시작할 것 (동이초에서 배운 것)

1. **손대면 안 되는 것**: 원목, 붙박이, 유지할 가구. 이걸 늦게 알아 v9까지 너무 꾸몄다가 v10에서 되돌렸습니다.
2. **예산과 작업 범위**: 범위 밖 항목(선반 조명, 새 가구)은 처음부터 넣지 않습니다.
3. **두 가지로 읽히는 지시**(단면, 방향 등): 렌더 전에 한 번만, 그림(ASCII)을 붙여 묻습니다.
4. **치수**: 실측이 없으면 창 샷시(교실 반 칸), 책장 칸 수(칸당 약 0.40~0.42m), 사진 원근으로 추정하고 페이지에 "가정 치수"로 적습니다.

## 자주 걸린 문제

| 증상 | 원인 → 해결 |
|---|---|
| 장면 스크립트에서 `'<=' not supported … AreaLight` | 조명 변수 `L`이 방 길이 `L`을 덮어씀 → 조명은 `Lt` |
| 벽에 붙인 타이틀이 반쯤 가림 | 책장 깊이 뒤 벽면에 붙여서 → 책장 앞선에 띠판을 대고 그 위에 글자 |
| 원목이 회색으로 바램 | `coated_pine` 채도를 올림 (`sat≈1.1`) |
| 생성 시안 글자가 잘림 | 문 비율로 자르지 말고 양옆을 채움 |
| `codex exec -i …`가 "No prompt" | 프롬프트를 stdin으로 |
| 배포했더니 이전 판이 바뀜 | 폴더 링크 때문 → `--disable-linking`으로 만들고 `--site <ID>`로 배포 |
| Blender를 꺼도 GPU가 계속 바쁨 | `/opt/homebrew/bin/blender`는 래퍼라서 본체(Blender.app)가 남음. 사용자 프로세스는 끄기 전에 꼭 묻기 |

## 출처

- 텍스처·HDRI: [Poly Haven](https://polyhaven.com) CC0 (laminate_floor_02, coated_pine, leather_white, plastered_wall_04, poly_wool_herringbone, oak_veneer_01, green_point_park)
- 표지·시트지 그림: 작업 중에 따로 만든 가상 그림 (실제 책 표지 아님)
