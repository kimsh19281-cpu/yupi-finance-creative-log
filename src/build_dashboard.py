from pathlib import Path
import json
from collections import defaultdict
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / "data" / "sample_data.json").read_text(encoding="utf-8"))
CHARTS = ROOT / "charts"
CHARTS.mkdir(exist_ok=True)

def won(value):
    return f"₩{value:,.0f}"

def calculate():
    holdings = []
    total_cost = total_value = 0
    categories = defaultdict(float)
    for item in DATA["investments"]:
        cost = item["buy_price"] * item["quantity"]
        value = item["current_price"] * item["quantity"]
        profit = value - cost
        rate = profit / cost * 100 if cost else 0
        holdings.append({**item, "cost":cost, "value":value, "profit":profit, "rate":rate})
        total_cost += cost
        total_value += value
        categories[item["category"]] += value
    total_profit = total_value - total_cost
    total_rate = total_profit / total_cost * 100 if total_cost else 0

    monthly = defaultdict(lambda: {"income":0,"expense":0})
    income_categories = defaultdict(int)
    expense_categories = defaultdict(int)
    for tx in DATA["transactions"]:
        month = tx["date"][:7]
        monthly[month][tx["type"]] += tx["amount"]
        if tx["type"] == "income":
            income_categories[tx["category"]] += tx["amount"]
        else:
            expense_categories[tx["category"]] += tx["amount"]
    return holdings, total_cost, total_value, total_profit, total_rate, categories, monthly, income_categories, expense_categories

def make_charts(result):
    holdings, total_cost, total_value, total_profit, total_rate, categories, monthly, inc_cat, exp_cat = result
    plt.rcParams["font.family"] = ["DejaVu Sans"]
    months = sorted(monthly)
    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.plot(months, [monthly[m]["income"] for m in months], marker="o", label="Income")
    ax.plot(months, [monthly[m]["expense"] for m in months], marker="o", label="Expense")
    ax.plot(months, [monthly[m]["income"]-monthly[m]["expense"] for m in months], marker="o", label="Net")
    ax.set_title("Monthly Income & Expense (KRW)")
    ax.grid(alpha=.2); ax.legend(); fig.tight_layout()
    fig.savefig(CHARTS/"monthly_cashflow.png", dpi=160); plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4.5))
    labels = list(categories.keys())
    values = list(categories.values())
    ax.pie(values, labels=labels, autopct="%1.1f%%", startangle=90)
    ax.set_title("Investment Allocation (Simulated)")
    fig.tight_layout()
    fig.savefig(CHARTS/"investment_allocation.png", dpi=160); plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 4.2))
    labels = [h["name"] for h in holdings]
    profits = [h["profit"] for h in holdings]
    ax.barh(labels, profits)
    ax.axvline(0, linewidth=1)
    ax.set_title("Simulated Profit by Asset (KRW)")
    ax.grid(axis="x", alpha=.2); fig.tight_layout()
    fig.savefig(CHARTS/"asset_profit.png", dpi=160); plt.close(fig)

def make_html(result):
    holdings, total_cost, total_value, total_profit, total_rate, categories, monthly, inc_cat, exp_cat = result
    rows = "".join(
        f"<tr><td>{h['name']}</td><td>{h['category']}</td><td>{h['quantity']}</td><td>{won(h['value'])}</td><td class='{('positive' if h['profit']>=0 else 'negative')}'>{won(h['profit'])} ({h['rate']:.2f}%)</td></tr>"
        for h in holdings
    )
    tx_rows = "".join(
        f"<tr><td>{t['date']}</td><td>{'수입' if t['type']=='income' else '지출'}</td><td>{t['category']}</td><td>{t['description']}</td><td>{won(t['amount'])}</td></tr>"
        for t in DATA["transactions"]
    )
    monthly_rows = ""
    for m in sorted(monthly):
        v = monthly[m]
        monthly_rows += f"<tr><td>{m}</td><td>{won(v['income'])}</td><td>{won(v['expense'])}</td><td>{won(v['income']-v['expense'])}</td></tr>"
    html = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>YUPI Finance & Creative Log</title><style>
:root{{--blue:#8fc9f5;--deep:#28628e;--pale:#edf7ff;--ink:#243746;--muted:#718392}}
*{{box-sizing:border-box}}body{{margin:0;background:#f4f9fd;color:var(--ink);font:15px/1.6 Arial,'Noto Sans KR',sans-serif}}
.wrap{{max-width:1120px;margin:32px auto;padding:0 20px}}header{{background:linear-gradient(120deg,#dff1ff,#a9d8fa);padding:34px;border-radius:22px;margin-bottom:20px}}
.eyebrow{{letter-spacing:3px;color:var(--deep);font-size:11px;font-weight:bold}}h1{{font-size:30px;margin:8px 0;color:#214f73}}.notice{{font-size:12px;color:#456b86}}
.grid{{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:16px 0}}.card,.panel{{background:white;border:1px solid #e2eef7;border-radius:16px;padding:20px;box-shadow:0 5px 18px #315b7710}}
.label{{color:var(--muted);font-size:12px}}.value{{font-size:24px;font-weight:700;color:#28628e;margin-top:6px}}.positive{{color:#16835d}}.negative{{color:#c44f67}}
section{{margin:24px 0}}h2{{font-size:19px;color:#28628e;margin:0 0 12px}}.charts{{display:grid;grid-template-columns:1fr 1fr;gap:16px}}.charts img{{width:100%;border-radius:10px}}
table{{width:100%;border-collapse:collapse;font-size:13px}}th,td{{padding:10px;border-bottom:1px solid #edf2f6;text-align:left}}th{{background:#edf7ff;color:#38698f}}
.pill{{display:inline-block;background:#e6f4ff;color:#28628e;padding:4px 9px;border-radius:20px;font-size:11px}}
@media(max-width:760px){{.grid{{grid-template-columns:repeat(2,1fr)}}.charts{{grid-template-columns:1fr}}.value{{font-size:19px}}}}
</style></head><body><main class="wrap">
<header><div class="eyebrow">PERSONAL FINANCE × CREATIVE ARCHIVE</div><h1>YUPI FINANCE & CREATIVE LOG</h1><div>나의 창작 활동과 자산 흐름을 기록하는 개인 대시보드</div><p class="notice">DEMO DATA · 모든 투자·수입·지출 데이터는 프로젝트 시연을 위한 가상 데이터입니다.</p></header>
<div class="grid">
<div class="card"><div class="label">투자 평가금액</div><div class="value">{won(total_value)}</div></div>
<div class="card"><div class="label">투자 손익</div><div class="value {'positive' if total_profit>=0 else 'negative'}">{won(total_profit)}</div></div>
<div class="card"><div class="label">투자 수익률</div><div class="value {'positive' if total_rate>=0 else 'negative'}">{total_rate:.2f}%</div></div>
<div class="card"><div class="label">총 매입금액</div><div class="value">{won(total_cost)}</div></div></div>
<section class="panel"><h2>01 / ANALYTICS</h2><div class="charts"><img src="charts/monthly_cashflow.png"><img src="charts/investment_allocation.png"><img src="charts/asset_profit.png"></div></section>
<section class="panel"><h2>02 / INVESTMENT PORTFOLIO <span class="pill">SIMULATED</span></h2><div style="overflow-x:auto"><table><thead><tr><th>종목</th><th>분류</th><th>수량</th><th>평가금액</th><th>손익 / 수익률</th></tr></thead><tbody>{rows}</tbody></table></div></section>
<section class="panel"><h2>03 / MONTHLY CASH FLOW</h2><table><thead><tr><th>월</th><th>수입</th><th>지출</th><th>순수익</th></tr></thead><tbody>{monthly_rows}</tbody></table></section>
<section class="panel"><h2>04 / INCOME & EXPENSE LOG</h2><div style="overflow-x:auto"><table><thead><tr><th>날짜</th><th>구분</th><th>카테고리</th><th>내용</th><th>금액</th></tr></thead><tbody>{tx_rows}</tbody></table></div></section>
<section class="panel"><h2>05 / CREATIVE PROJECTS</h2>{''.join(f"<p><b>{p['name']}</b> · {p['type']} · {p['status']} · 진행률 {p['progress']}%</p>" for p in DATA['projects'])}</section>
<footer class="notice" style="text-align:center;padding:25px">YUPI ARCHIVE · Generated by Python · Sample dataset for academic demonstration</footer>
</main></body></html>"""
    (ROOT/"index.html").write_text(html, encoding="utf-8")

if __name__ == "__main__":
    result = calculate()
    make_charts(result)
    make_html(result)
    print("Dashboard generated successfully.")
    print(f"Investment valuation: {won(result[2])} / Profit rate: {result[4]:.2f}%")
