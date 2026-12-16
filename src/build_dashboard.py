from pathlib import Path
import json
from collections import defaultdict
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / 'data' / 'sample_data.json').read_text(encoding='utf-8'))
CHARTS = ROOT / 'charts'
CHARTS.mkdir(exist_ok=True)

# GitHub Actions installs fonts-noto-cjk. Local runs use an installed Korean font when available.
def configure_korean_font():
    candidates = ['Noto Sans CJK KR', 'Noto Sans KR', 'NanumSquare', 'NanumGothic', 'Malgun Gothic', 'AppleGothic']
    installed = {f.name for f in font_manager.fontManager.ttflist}
    for name in candidates:
        if name in installed:
            plt.rcParams['font.family'] = name
            break
    else:
        plt.rcParams['font.family'] = 'DejaVu Sans'
    plt.rcParams['axes.unicode_minus'] = False

configure_korean_font()
plt.rcParams.update({'figure.facecolor': 'white', 'axes.facecolor': 'white', 'axes.titleweight': 'bold', 'font.size': 10})


def won(value):
    return f"₩{value:,.0f}"


def calculate():
    holdings, total_cost, total_value = [], 0, 0
    categories = defaultdict(float)
    for item in DATA['investments']:
        cost = item['buy_price'] * item['quantity']
        value = item['current_price'] * item['quantity']
        profit = value - cost
        rate = profit / cost * 100 if cost else 0
        weight = 0  # calculated after total valuation is known
        holdings.append({**item, 'cost': cost, 'value': value, 'profit': profit, 'rate': rate, 'weight': weight})
        total_cost += cost
        total_value += value
        categories[item['category']] += value
    total_profit = total_value - total_cost
    total_rate = total_profit / total_cost * 100 if total_cost else 0
    for h in holdings:
        h['weight'] = h['value'] / total_value * 100 if total_value else 0

    monthly = defaultdict(lambda: {'income': 0, 'expense': 0, 'creative_income': 0, 'creative_expense': 0, 'personal_income': 0, 'personal_expense': 0})
    income_categories, expense_categories = defaultdict(int), defaultdict(int)
    creative_income = creative_expense = personal_income = personal_expense = 0
    transactions = DATA['transactions']
    for tx in transactions:
        month = tx['date'][:7]
        domain = tx.get('domain', 'creative' if tx['category'] in ['커미션', '굿즈 판매', '작업비', '제작비', '재료비'] else 'personal')
        monthly[month][tx['type']] += tx['amount']
        if domain == 'creative':
            monthly[month][f"creative_{tx['type']}"] += tx['amount']
        else:
            monthly[month][f"personal_{tx['type']}"] += tx['amount']
        if tx['type'] == 'income':
            income_categories[tx['category']] += tx['amount']
            if domain == 'creative': creative_income += tx['amount']
            else: personal_income += tx['amount']
        else:
            expense_categories[tx['category']] += tx['amount']
            if domain == 'creative': creative_expense += tx['amount']
            else: personal_expense += tx['amount']
    creative_profit = creative_income - creative_expense
    return (holdings, total_cost, total_value, total_profit, total_rate, categories, monthly,
            income_categories, expense_categories, creative_income, creative_expense,
            creative_profit, personal_income, personal_expense)


def save_chart(fig, filename):
    fig.tight_layout()
    fig.savefig(CHARTS / filename, dpi=170, bbox_inches='tight')
    plt.close(fig)


def make_charts(r):
    (holdings, total_cost, total_value, total_profit, total_rate, categories, monthly,
     inc_cat, exp_cat, creative_income, creative_expense, creative_profit,
     personal_income, personal_expense) = r
    months = sorted(monthly)
    labels = [m.replace('-', '.') for m in months]

    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.plot(labels, [monthly[m]['income'] for m in months], marker='o', linewidth=2.4, label='전체 수입')
    ax.plot(labels, [monthly[m]['expense'] for m in months], marker='o', linewidth=2.4, label='전체 지출')
    ax.plot(labels, [monthly[m]['income'] - monthly[m]['expense'] for m in months], marker='o', linewidth=2.4, label='월 순현금흐름')
    ax.set_title('월별 수입 · 지출 · 순현금흐름 (원)')
    ax.set_ylabel('금액 (원)'); ax.grid(alpha=.2); ax.legend(frameon=False, ncol=3)
    save_chart(fig, 'monthly_cashflow.png')

    fig, ax = plt.subplots(figsize=(7, 4.8))
    labels2 = list(categories.keys()); values = list(categories.values())
    ax.pie(values, labels=labels2, autopct='%1.1f%%', startangle=90, pctdistance=.72,
           wedgeprops={'linewidth': 2, 'edgecolor': 'white'})
    ax.set_title('투자 자산 배분')
    save_chart(fig, 'investment_allocation.png')

    fig, ax = plt.subplots(figsize=(9, 4.5))
    names = [h['name'] for h in holdings]; profits = [h['profit'] for h in holdings]
    bars = ax.barh(names, profits, color=['#2696d2' if x >= 0 else '#e17c8b' for x in profits])
    ax.axvline(0, color='#64748b', linewidth=1); ax.set_title('종목별 평가손익 (원)')
    ax.grid(axis='x', alpha=.2)
    for bar, value in zip(bars, profits):
        ax.text(value, bar.get_y()+bar.get_height()/2, f' {value:,.0f}원', va='center', fontsize=8)
    save_chart(fig, 'asset_profit.png')

    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    ax.bar(labels, [monthly[m]['creative_income'] for m in months], label='창작 수입', color='#69b8e8')
    ax.bar(labels, [-monthly[m]['creative_expense'] for m in months], label='창작 지출', color='#f3a6b3')
    ax.axhline(0, color='#64748b', linewidth=.8); ax.set_title('월별 창작 활동 수입 · 지출')
    ax.set_ylabel('금액 (원)'); ax.grid(axis='y', alpha=.2); ax.legend(frameon=False)
    save_chart(fig, 'creative_cashflow.png')

    fig, ax = plt.subplots(figsize=(8, 4.2))
    cats = list(inc_cat.keys()); vals = [inc_cat[c] for c in cats]
    ax.bar(cats, vals, color='#80c5ed'); ax.set_title('수입원별 누적 비중')
    ax.set_ylabel('금액 (원)'); ax.grid(axis='y', alpha=.2)
    save_chart(fig, 'income_sources.png')


def make_html(r):
    (holdings, total_cost, total_value, total_profit, total_rate, categories, monthly,
     inc_cat, exp_cat, creative_income, creative_expense, creative_profit,
     personal_income, personal_expense) = r
    rows = ''.join(
        f"<tr><td><b>{h['name']}</b><small>{h['ticker']}</small></td><td>{h['category']}</td><td>{h['quantity']:,}</td><td>{won(h['buy_price'])}</td><td>{won(h['current_price'])}</td><td>{won(h['value'])}</td><td class='{('positive' if h['profit']>=0 else 'negative')}'>{won(h['profit'])} ({h['rate']:.2f}%)</td><td>{h['weight']:.1f}%</td></tr>"
        for h in holdings)
    tx_rows = ''
    for t in sorted(DATA['transactions'], key=lambda x: x['date'], reverse=True):
        domain = t.get('domain', 'creative' if t['category'] in ['커미션', '굿즈 판매', '작업비', '제작비', '재료비'] else 'personal')
        tx_rows += f"<tr data-type='{t['type']}' data-domain='{domain}'><td>{t['date']}</td><td><span class='pill'>{'창작' if domain == 'creative' else '개인'}</span></td><td>{'수입' if t['type']=='income' else '지출'}</td><td>{t['category']}</td><td>{t['description']}</td><td>{won(t['amount'])}</td></tr>"
    monthly_rows = ''.join(f"<tr><td>{m}</td><td>{won(v['income'])}</td><td>{won(v['expense'])}</td><td class='positive'>{won(v['income']-v['expense'])}</td><td>{won(v['creative_income'])}</td><td>{won(v['creative_expense'])}</td></tr>" for m,v in sorted(monthly.items()))
    projects = ''.join(f"<article class='project'><div class='project-top'><b>{p['name']}</b><span class='pill'>{p['status']}</span></div><p>{p['type']}</p><div class='progress'><i style='width:{p['progress']}%'></i></div><small>진행률 {p['progress']}%</small></article>" for p in DATA['projects'])
    income_items = ''.join(f"<div class='source-row'><span>{c}</span><b>{won(v)}</b></div>" for c,v in inc_cat.items())
    savings_rate = (creative_profit / creative_income * 100) if creative_income else 0
    html = f'''<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>YUPI Finance & Creative Log</title><style>
:root{{--blue:#8fc9f5;--deep:#28628e;--pale:#edf7ff;--ink:#243746;--muted:#718392;--line:#e2eef7;--green:#16835d;--rose:#c44f67}}
*{{box-sizing:border-box}}body{{margin:0;background:#f4f9fd;color:var(--ink);font:15px/1.65 Arial,'Noto Sans KR','Malgun Gothic',sans-serif}}.wrap{{max-width:1180px;margin:30px auto;padding:0 22px}}
header{{background:linear-gradient(120deg,#dff1ff,#a9d8fa);padding:36px;border-radius:24px;margin-bottom:20px}}.eyebrow{{letter-spacing:3px;color:var(--deep);font-size:11px;font-weight:bold}}h1{{font-size:clamp(25px,4vw,34px);margin:8px 0;color:#214f73}}.notice{{font-size:12px;color:#456b86}}
.grid{{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:16px 0}}.card,.panel{{background:white;border:1px solid var(--line);border-radius:17px;padding:21px;box-shadow:0 5px 18px #315b7710}}.label{{color:var(--muted);font-size:12px}}.value{{font-size:clamp(19px,2.5vw,25px);font-weight:750;color:var(--deep);margin-top:6px}}.positive{{color:var(--green)}}.negative{{color:var(--rose)}}
section{{margin:24px 0}}h2{{font-size:19px;color:var(--deep);margin:0 0 15px}}h3{{font-size:15px;color:var(--deep);margin:0 0 10px}}.sub{{font-size:12px;color:var(--muted);margin-top:-9px;margin-bottom:14px}}.charts{{display:grid;grid-template-columns:1fr 1fr;gap:18px}}.chart{{min-width:0;border:1px solid #edf3f8;border-radius:13px;padding:12px}}.chart img{{width:100%;height:auto;display:block}}.wide{{grid-column:1/-1}}
table{{width:100%;border-collapse:collapse;font-size:13px;min-width:700px}}th,td{{padding:11px 10px;border-bottom:1px solid #edf2f6;text-align:left;white-space:nowrap}}th{{background:#edf7ff;color:#38698f;position:sticky;top:0}}td small{{display:block;color:var(--muted);font-size:10px}}.table-wrap{{overflow:auto;border:1px solid #edf2f6;border-radius:10px}}.pill{{display:inline-block;background:#e6f4ff;color:#28628e;padding:3px 9px;border-radius:20px;font-size:11px;white-space:nowrap}}
.two{{display:grid;grid-template-columns:1fr 1fr;gap:16px}}.metric{{background:#f5faff;border-radius:12px;padding:16px}}.metric b{{display:block;font-size:22px;color:var(--deep)}}.source-row,.project-top{{display:flex;justify-content:space-between;gap:12px;align-items:center;padding:9px 0;border-bottom:1px solid #edf2f6}}.source-row b{{color:var(--deep)}}.project{{padding:14px 0;border-bottom:1px solid #edf2f6}}.project p{{font-size:12px;color:var(--muted);margin:4px 0 9px}}.progress{{height:8px;background:#eaf3fa;border-radius:10px;overflow:hidden}}.progress i{{display:block;height:100%;background:linear-gradient(90deg,#8fc9f5,#398fc8);border-radius:10px}}.project small{{color:var(--muted)}}
.controls{{display:flex;gap:8px;flex-wrap:wrap;margin:10px 0 14px}}select,input{{border:1px solid #dceaf4;border-radius:9px;padding:9px 11px;background:white;color:var(--ink);font:inherit}}footer{{text-align:center;padding:28px;color:var(--muted);font-size:12px}}
@media(max-width:800px){{.grid{{grid-template-columns:repeat(2,1fr)}}.charts,.two{{grid-template-columns:1fr}}.wrap{{padding:0 13px}}header{{padding:25px}}}}
@media print{{body{{background:white}}.wrap{{max-width:none;margin:0;padding:0}}.card,.panel{{box-shadow:none;break-inside:avoid}}.controls{{display:none}}}}
</style></head><body><main class="wrap">
<header><div class="eyebrow">PERSONAL FINANCE × CREATIVE ARCHIVE</div><h1>YUPI FINANCE & CREATIVE LOG</h1><div>나의 자산 흐름과 창작 활동을 함께 기록하는 개인 대시보드</div><p class="notice">DEMO DATA · 모든 투자 가격 및 거래 내역은 기능 시연을 위한 가상 데이터입니다. 실제 금융 시세가 아닙니다.</p></header>
<div class="grid">
<div class="card"><div class="label">투자 평가금액</div><div class="value">{won(total_value)}</div></div><div class="card"><div class="label">투자 평가손익</div><div class="value {'positive' if total_profit>=0 else 'negative'}">{won(total_profit)}</div></div><div class="card"><div class="label">누적 투자 수익률</div><div class="value {'positive' if total_rate>=0 else 'negative'}">{total_rate:.2f}%</div></div><div class="card"><div class="label">총 매입금액</div><div class="value">{won(total_cost)}</div></div>
<div class="card"><div class="label">창작 총수입</div><div class="value">{won(creative_income)}</div></div><div class="card"><div class="label">창작 총지출</div><div class="value">{won(creative_expense)}</div></div><div class="card"><div class="label">창작 순이익</div><div class="value {'positive' if creative_profit>=0 else 'negative'}">{won(creative_profit)}</div></div><div class="card"><div class="label">창작 이익률</div><div class="value">{savings_rate:.1f}%</div></div></div>
<section class="panel"><h2>01 / FINANCIAL ANALYTICS</h2><p class="sub">투자 성과와 월별 현금흐름을 시각적으로 분석합니다.</p><div class="charts"><div class="chart"><img src="charts/monthly_cashflow.png" alt="월별 수입 지출 차트"></div><div class="chart"><img src="charts/investment_allocation.png" alt="투자 자산 배분 차트"></div><div class="chart wide"><img src="charts/asset_profit.png" alt="종목별 평가손익 차트"></div></div></section>
<section class="panel"><h2>02 / INVESTMENT PORTFOLIO <span class="pill">SIMULATED</span></h2><p class="sub">매입가와 가상 현재가를 기준으로 평가금액·손익·수익률·자산 비중을 자동 계산합니다.</p><div class="table-wrap"><table><thead><tr><th>종목</th><th>자산 유형</th><th>수량</th><th>매입 단가</th><th>가상 현재가</th><th>평가금액</th><th>평가손익 / 수익률</th><th>비중</th></tr></thead><tbody>{rows}</tbody></table></div></section>
<section class="panel"><h2>03 / CREATIVE BUSINESS ANALYTICS</h2><p class="sub">프리랜서 창작 활동의 매출과 제작 비용을 분리해 수익성을 확인합니다.</p><div class="charts"><div class="chart"><img src="charts/creative_cashflow.png" alt="창작 수입 지출"></div><div class="chart"><img src="charts/income_sources.png" alt="수입원별 분석"></div></div><div class="two" style="margin-top:16px"><div class="metric"><span class="label">개인 생활 수입</span><b>{won(personal_income)}</b></div><div class="metric"><span class="label">개인 생활 지출</span><b>{won(personal_expense)}</b></div></div></section>
<section class="panel"><h2>04 / MONTHLY CASH FLOW</h2><div class="table-wrap"><table><thead><tr><th>월</th><th>전체 수입</th><th>전체 지출</th><th>순현금흐름</th><th>창작 수입</th><th>창작 지출</th></tr></thead><tbody>{monthly_rows}</tbody></table></div></section>
<section class="panel"><h2>05 / TRANSACTION LOG</h2><div class="controls"><select id="domainFilter" aria-label="영역 필터"><option value="all">전체 영역</option><option value="creative">창작 활동</option><option value="personal">개인 생활</option></select><select id="typeFilter" aria-label="거래 유형 필터"><option value="all">전체 거래</option><option value="income">수입</option><option value="expense">지출</option></select><input id="searchTx" type="search" placeholder="내용·카테고리 검색"></div><div class="table-wrap"><table id="txTable"><thead><tr><th>날짜</th><th>영역</th><th>구분</th><th>카테고리</th><th>내용</th><th>금액</th></tr></thead><tbody>{tx_rows}</tbody></table></div></section>
<section class="panel"><h2>06 / CREATIVE PROJECT ARCHIVE</h2><p class="sub">진행 중인 일러스트·굿즈·개인 창작 프로젝트를 관리합니다.</p>{projects}</section>
<section class="panel"><h2>07 / MONTHLY GOALS</h2><div class="two"><div class="metric"><span class="label">월간 창작 수입 목표</span><b>{won(DATA['monthly_goals']['income'])}</b></div><div class="metric"><span class="label">월간 순이익 목표</span><b>{won(DATA['monthly_goals']['net_profit'])}</b></div></div></section>
<footer>YUPI ARCHIVE · Python + Matplotlib · Generated from JSON sample data<br>Academic project demonstration · Not investment advice</footer></main>
<script>
const domain=document.getElementById('domainFilter'), type=document.getElementById('typeFilter'), search=document.getElementById('searchTx');
function filterRows(){{const q=search.value.toLowerCase();document.querySelectorAll('#txTable tbody tr').forEach(row=>{{const okDomain=domain.value==='all'||row.dataset.domain===domain.value;const okType=type.value==='all'||row.dataset.type===type.value;const okText=row.innerText.toLowerCase().includes(q);row.hidden=!(okDomain&&okType&&okText);}});}}
[domain,type].forEach(el=>el.addEventListener('change',filterRows));search.addEventListener('input',filterRows);
</script></body></html>'''
    (ROOT / 'index.html').write_text(html, encoding='utf-8')


if __name__ == '__main__':
    result = calculate()
    make_charts(result)
    make_html(result)
    print('Dashboard generated successfully.')
    print(f"Investment valuation: {won(result[2])} / Profit rate: {result[4]:.2f}%")
    print(f"Creative income: {won(result[9])} / Creative expenses: {won(result[10])}")
