#!/usr/bin/env python3
import base64, io, os, html
from PIL import Image
ROOT = os.path.abspath(os.environ.get('PROJ', '.'))   # project folder (set PROJ=... or run from it)
VER = os.environ.get('VER', 'v1')                       # version label -> output/<VER>, work/<VER>
OUT = ROOT + '/output/' + VER + ''


def b64(path, maxw=1400, q=85):
    im = Image.open(path).convert('RGB')
    if im.width > maxw:
        im = im.resize((maxw, int(im.height * maxw / im.width)), Image.LANCZOS)
    buf = io.BytesIO(); im.save(buf, 'JPEG', quality=q)
    return 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode()


OPTS_EN = [
    ('D', 'ABC Forest', '나무 수관과 열매가 알파벳 블록인 숲. 아이들이 A, B 블록을 들고 놀고, 위에 "ABC FOREST". 가장 밝고 아이 눈높이에 맞습니다.'),
    ('E', 'Once upon a time', '크게 펼친 동화책에서 숲·여우·토끼·성이 팝업북처럼 솟아오릅니다. 책 위에 손글씨 "Once upon a time...". 위쪽이 비어 있어 문이 가장 가볍게 보입니다.'),
    ('F', 'Read · Dream · Grow', '씨앗(READ) → 새싹(DREAM) → 책 나무(GROW)로 자라는 세 단계. 책장 위 타이틀 문구와 이어지는 포스터형 디자인입니다.'),
]
OPTS = [
    ('A', '글숲', '수관 속에 펼친 책이 들어간 둥근 나무들. 흰 테두리 컷아웃과 주황·하늘색 동그라미가 연두 벽 장식과 그대로 이어집니다.'),
    ('B', '한 그루 큰 나무', '두 문짝에 걸친 큰 나무 한 그루. 문이 닫히면 한 그림이 되고, 가지 위에서 새들이 책을 읽습니다.'),
    ('C', '책 길', '펼친 책 징검다리를 따라 아이들이 숲속으로 걸어 들어갑니다. 색이 가장 진합니다.'),
]
def card(k, name, desc):
    art = b64(f'{ROOT}/film/film_{k}.png', 700)
    door = b64(f'{OUT}/renders/exitdoor_{k}.png')
    c3 = b64(f'{OUT}/renders/current3_{k}.png')
    return f'''<section class="opt"><h2>시안 {k} · {html.escape(name)}</h2><p>{html.escape(desc)}</p>
<div class="row"><figure class="art"><img src="{art}" alt="시안 {k} 원화"><figcaption>원화</figcaption></figure>
<figure><img src="{door}" alt="시안 {k} 비상문 정면"><figcaption>비상문 정면</figcaption></figure>
<figure><img src="{c3}" alt="시안 {k} 문에서 본 모습"><figcaption>문에서 비상문 쪽 (현재모습 3 시점)</figcaption></figure></div></section>'''


cards = '<h2 class="set">영어 컨셉 (새 시안)</h2>' + ''.join(card(*o) for o in OPTS_EN) + '<h2 class="set">이전 시안 (그림만)</h2>' + ''.join(card(*o) for o in OPTS)
page = f'''<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>비상문 시트지 시안 비교</title><style>
body{{margin:0;background:#f6f4ef;color:#1f1d1a;font:16px/1.6 -apple-system,"Apple SD Gothic Neo","Pretendard",system-ui,sans-serif}}
main{{max-width:1240px;margin:0 auto;padding:44px 24px 72px}} h1{{font-size:30px;margin:0 0 8px}} .sub{{color:#6b665e;margin:0 0 8px;max-width:820px}}
.opt{{margin-top:44px;padding-top:24px;border-top:1px solid #e4dfd4}} .opt h2{{font-size:21px;margin:0 0 4px}} .opt p{{margin:0 0 16px;color:#4d4842;max-width:860px}}
.row{{display:grid;grid-template-columns:0.62fr 1fr 1fr;gap:16px;align-items:start}} @media(max-width:860px){{.row{{grid-template-columns:1fr}}}}
figure{{margin:0}} img{{width:100%;display:block;border-radius:10px}} figcaption{{font-size:14px;color:#6b665e;margin-top:6px}}
.set{{font-size:15px;color:#6b665e;margin:52px 0 0;letter-spacing:.02em}} .spec{{margin-top:48px;background:#fff;border-radius:12px;padding:20px 24px}} .spec li{{margin:4px 0}} a{{color:#2f5d50}}
</style></head><body><main>
<h1>비상문 시트지 시안 비교</h1>
<p class="sub">책장 위 「DONGI LIBRARY」 타이틀에 맞춰 영어 컨셉 시안 3개(D·E·F)를 새로 뽑았습니다. 연두 벽의 둥근 나무·색 동그라미 장식과 같은 색을 씁니다. 문과 손잡이, 비상구 표시는 그대로 두고 유리면에만 붙입니다. 고르시면 그 안으로 360° 둘러보기와 전체 렌더를 맞춥니다.</p>
{cards}
<div class="spec"><b>출력·시공 메모</b><ul>
<li>붙이는 면: 양문 유리 2장 + 위 고정창, 전체 약 1.86 × 2.38m (문짝 1장 약 0.9 × 2.0m). 실측 후 업체에서 재단합니다.</li>
<li>재질: 실사출력 시트지(반투명 또는 불투명) + 무광 코팅. 반투명으로 하면 복도 빛이 은은하게 들어옵니다.</li>
<li>지금 시안은 1024 × 1536 크기라 그대로 크게 뽑으면 흐려집니다. 고른 시안을 업체에서 벡터로 다시 그리거나 고해상도로 키워 출력해야 합니다.</li>
<li>영어 시안의 글자는 생성 그림 안에 들어 있어, 출력용은 업체에서 같은 글꼴로 다시 앉혀야 선명합니다. 가운데 문틀이 글자를 가로지르는 곳(D의 ABC FOREST, F의 세 단어)은 실측 후 위치를 조금 옮길 수 있습니다.</li>
<li>견적의 시트지 항목(디자인·출력 시공·철거 80만 원)은 어느 시안을 골라도 같습니다.</li></ul></div>
<p><a href="index.html">← 렌더·360° 페이지로</a> · <a href="estimate.html">견적서</a></p>
</main></body></html>'''
open(OUT + '/film.html', 'w').write(page)
print('wrote film.html', round(len(page) / 1e6, 1), 'MB')
