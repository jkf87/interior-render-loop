#!/usr/bin/env python3
"""Rough estimate (견적서 안) for v11. Quantities from the model, unit prices = assumed market rates."""
import html, json, os
ROOT = os.path.abspath(os.environ.get('PROJ', '.'))   # project folder (set PROJ=... or run from it)
VER = os.environ.get('VER', 'v1')                       # version label -> output/<VER>, work/<VER>
GROUPS = [
    ('1. 시트지 작업 (비상문)', [
        ('일러스트 디자인 (시안 2회 수정 포함)', '1식', 1, 400000),
        ('실사출력 시트지 출력·시공 (코팅 포함, 문짝 2장 약 4.4㎡)', '㎡', 5, 60000),
        ('커튼·레일 및 기존 무늬 시트 철거', '1식', 1, 100000),
    ]),
    ('2. 책장 리폼 및 목공', [
        ('기존 책장 해체·운반·재배치 (큐브·입구·창가 책장)', '인', 4, 300000),
        ('4칸 적층 연결·벽체 전도방지 고정 철물, 보강재', '1식', 1, 250000),
        ('책장 베이지 도장 (샌딩·젯소·수성 2회, 102칸)', '인', 4, 280000),
        ('도장 자재 (도료·젯소·부자재)', '1식', 1, 250000),
        ('상단 목공 띠판 제작·연두 도장 (8.8m)', '1식', 1, 600000),
        ('영문 타이틀 「DONGI LIBRARY」 입체 글자 + 나무 장식', '1식', 1, 500000),
        ('벽 장식·액자 떼기 및 옮겨 걸기', '1식', 1, 100000),
    ]),
    ('3. 창가 테이블 (3.8 × 0.5m, 5석)', [
        ('집성목 상판·뒤턱·다리 제작 및 설치', '1식', 1, 1500000),
        ('패브릭 칸막이 (높이 40cm)', '장', 6, 50000),
        ('헤드셋 걸이', '개', 5, 15000),
        ('오디오북·펜북 받침', '개', 5, 25000),
        ('책상 밑 전선 트레이', '1식', 1, 120000),
    ]),
    ('4. 의자', [
        ('원목 학생 의자 (좌판 쿠션)', '개', 5, 110000),
    ]),
    ('5. 배선', [
        ('전용 회로 신설 (차단기 포함)', '1식', 1, 250000),
        ('몰딩 배선 및 콘센트(2구 + USB) 설치', '개소', 5, 90000),
        ('전기 자재', '1식', 1, 150000),
    ]),
    ('6. 서가형 책장 (표지 진열, 기존 입구 책장 개조)', [
        ('기존 입구 책장 이설·운반 (현재모습3 오른쪽 앞 자리)', '1식', 1, 100000),
        ('경사 선반·앞턱 제작 설치 (양면 3단, 표지 18권)', '1식', 1, 350000),
        ('베이지 도장 (양면)', '1식', 1, 150000),
    ]),
]
BUDGET = 10000000
rows = ''; subtotal_rows = ''; total = 0; summary = []
for g, items in GROUPS:
    st = sum(q * p for _, _, q, p in items); total += st; summary.append((g, st))
    rows += f'<tr class="g"><td colspan="5">{html.escape(g)}</td><td class="n">{st:,}</td></tr>'
    for name, unit, q, p in items:
        rows += f'<tr><td>{html.escape(name)}</td><td class="c">{unit}</td><td class="n">{q}</td><td class="n">{p:,}</td><td class="n">{q * p:,}</td><td></td></tr>'
vat = round(total * 0.1); grand = total + vat
summary_html = ''.join(f'<tr><td>{html.escape(g)}</td><td class="n">{v:,}</td></tr>' for g, v in summary)
page = f'''<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>도서관 공간 정비 견적서 (안)</title>
<style>
body{{margin:0;background:#f6f4ef;color:#1f1d1a;font:15px/1.6 -apple-system,"Apple SD Gothic Neo","Pretendard",system-ui,sans-serif}}
main{{max-width:900px;margin:0 auto;padding:40px 24px 64px;background:#fff}}
h1{{font-size:26px;margin:0 0 4px}} .sub{{color:#6b665e;margin:0 0 24px}}
table{{width:100%;border-collapse:collapse;margin:12px 0 24px}} th,td{{padding:8px 10px;border-bottom:1px solid #e4dfd4;text-align:left;vertical-align:top}}
th{{font-size:13px;color:#6b665e;background:#faf8f3}} .n{{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}} .c{{text-align:center;white-space:nowrap}}
tr.g td{{background:#f1ede4;font-weight:600}} .tot td{{font-weight:600}} .grand td{{font-size:17px;font-weight:700;border-top:2px solid #1f1d1a}}
.note{{font-size:14px;color:#6b665e}} .note li{{margin:3px 0}} .ok{{color:#2f5d50;font-weight:600}}
@media print{{body{{background:#fff}} main{{padding:0}} a{{color:inherit}}}}
</style></head><body><main>
<h1>도서관 공간 정비 견적서 (안)</h1>
<p class="sub">v12 렌더안 기준 · 단위: 원 · 부가세 별도 금액에 부가세를 더해 합계를 냈습니다.</p>
<h2 style="font-size:17px">요약</h2>
<table><thead><tr><th>항목</th><th class="n">금액</th></tr></thead><tbody>{summary_html}
<tr class="tot"><td>공급가액</td><td class="n">{total:,}</td></tr>
<tr><td>부가세 (10%)</td><td class="n">{vat:,}</td></tr>
<tr class="grand"><td>합계</td><td class="n">{grand:,}</td></tr>
<tr><td>예산 1,000만 원 대비 남는 금액 (예비비)</td><td class="n ok">{BUDGET - grand:,}</td></tr></tbody></table>
<h2 style="font-size:17px">세부 내역</h2>
<table><thead><tr><th>품목</th><th class="c">단위</th><th class="n">수량</th><th class="n">단가</th><th class="n">금액</th><th class="n">소계</th></tr></thead><tbody>{rows}</tbody></table>
<ul class="note">
<li>수량은 렌더 모델 치수(책장 벽 22칸·8.8m, 창가 테이블 3.8m 5석, 비상문 유리 약 4.4㎡)에서 뽑았습니다. 실측 뒤 달라질 수 있습니다.</li>
<li>단가는 일반 시세를 바탕으로 잡은 추정치입니다. 실제 금액은 업체 견적으로 맞춰야 합니다.</li>
<li>원목(기둥·벤치·창 아래 하부장), 연두 벽, 하얀 책상, 유리 폴딩도어는 손대지 않으므로 넣지 않았습니다.</li>
<li>서가형 책장은 새로 사지 않고 원래 입구에 있던 책장에 경사 선반을 달아 표지 진열용으로 고치는 금액입니다.</li>
<li>헤드셋, 오디오 재생기, 말하는 펜 같은 기기 값은 넣지 않았습니다.</li>
<li>시트지 디자인은 예시이며 바꿀 수 있습니다. 디자인을 바꿔도 시트지 금액은 같습니다.</li>
</ul>
<p class="note"><a href="index.html">← 렌더 페이지로</a></p>
</main></body></html>'''
os.makedirs(ROOT + '/output/' + VER + '', exist_ok=True)
open(ROOT + '/output/' + VER + '/estimate.html', 'w').write(page)
json.dump({'summary': summary, 'supply': total, 'vat': vat, 'grand': grand}, open(ROOT + '/work/' + VER + '/estimate.json', 'w'), ensure_ascii=False)
print('supply', total, 'vat', vat, 'grand', grand, 'left', BUDGET - grand)
