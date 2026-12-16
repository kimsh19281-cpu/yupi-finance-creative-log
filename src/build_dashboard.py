from pathlib import Path
from collections import defaultdict
from datetime import datetime, timezone
import json, html
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT=Path(__file__).resolve().parents[1]
DATA=json.loads((ROOT/"data/sample_data.json").read_text(encoding="utf-8"))
TRADES_PATH=ROOT/"data/notion_trades.json"
MARKET_PATH=ROOT/"data/market_prices.json"
CHARTS=ROOT/"charts"; CHARTS.mkdir(exist_ok=True)

def configure_font():
    installed={f.name for f in font_manager.fontManager.ttflist}
    for name in ["Noto Sans CJK KR","Noto Sans KR","NanumGothic","Malgun Gothic"]:
        if name in installed:
            plt.rcParams["font.family"]=name; break
    plt.rcParams["axes.unicode_minus"]=False
configure_font()

def money(v,currency):
    return (("$" if currency=="USD" else currency+" ") + f"{v:,.2f}" if currency=="USD" else f"{currency} {v:,.0f}")

def load_portfolio():
    trades_data=json.loads(TRADES_PATH.read_text(encoding="utf-8")) if TRADES_PATH.exists() else {"records":[]}
    market=json.loads(MARKET_PATH.read_text(encoding="utf-8")) if MARKET_PATH.exists() else {"quotes":{},"source":"시세 데이터 없음"}
    records=trades_data.get("records",[])
    if not records:
        return [],{"realized":0,"currency":"USD","quote_time":None,"source":market.get("source","")},market
    by_ticker=defaultdict(list)
    for r in records:
        ticker=str(r.get("종목") or "").strip().upper()
        if not ticker: continue
        by_ticker[ticker].append(r)
    holdings=[]; realized_total=0; currencies=set()
    for ticker,items in sorted(by_ticker.items()):
        items.sort(key=lambda x:(str(x.get("거래일") or ""),str(x.get("거래명") or "")))
        qty=0.0; cost=0.0; realized=0.0
        for tx in items:
            side=str(tx.get("거래유형") or "")
            q=float(tx.get("수량") or 0); p=float(tx.get("거래단가") or 0); fee=float(tx.get("수수료") or 0)
            if q<=0 or p<0: raise ValueError(f"Invalid quantity/price in {tx.get('거래명')}")
            if side=="매수":
                qty+=q; cost+=q*p+fee
            elif side=="매도":
                if q>qty+1e-9: raise ValueError(f"{ticker}: sell quantity {q} exceeds holdings {qty}")
                avg=cost/qty if qty else 0
                realized+=(q*p-fee)-avg*q
                qty-=q; cost-=avg*q
                if abs(qty)<1e-9: qty=0; cost=0
            else: raise ValueError(f"Unknown transaction type: {side}")
        if qty<=0: continue
        quote=market.get("quotes",{}).get(ticker)
        if not quote:
            raise ValueError(f"Missing market quote for {ticker}; refusing to use a fake price.")
        currency=quote.get("currency","USD"); currencies.add(currency)
        avg=cost/qty if qty else 0; price=float(quote["price"]); value=qty*price
        holdings.append({"ticker":ticker,"name":quote.get("short_name",ticker),"quantity":qty,"avg_cost":avg,"cost":cost,"current_price":price,"value":value,"profit":value-cost,"rate":(value-cost)/cost*100 if cost else 0,"realized":realized,"currency":currency,"history":quote.get("history",[])})
        realized_total+=realized
    if len(currencies)>1:
        raise ValueError("Multiple quote currencies found. Add FX conversion before combining portfolio totals.")
    currency=next(iter(currencies),"USD")
    total_cost=sum(h["cost"] for h in holdings); total_value=sum(h["value"] for h in holdings)
    for h in holdings: h["weight"]=h["value"]/total_value*100 if total_value else 0
    return holdings,{"cost":total_cost,"value":total_value,"profit":total_value-total_cost,"rate":(total_value-total_cost)/total_cost*100 if total_cost else 0,"realized":realized_total,"currency":currency,"quote_time":market.get("fetched_at"),"source":market.get("source","")},market

def make_charts(holdings, market):
    # Portfolio allocation
    if holdings:
        fig,ax=plt.subplots(figsize=(7,4.5))
        ax.pie([h["value"] for h in holdings],labels=[h["ticker"] for h in holdings],autopct="%1.1f%%",startangle=90)
        ax.set_title("Portfolio allocation"); fig.tight_layout(); fig.savefig(CHARTS/"investment_allocation.png",dpi=160); plt.close(fig)
        fig,ax=plt.subplots(figsize=(8,4.3))
        ax.bar([h["ticker"] for h in holdings],[h["profit"] for h in holdings])
        ax.axhline(0,color="#555",linewidth=.8); ax.set_title("Unrealized P/L by ticker"); ax.set_ylabel(holdings[0]["currency"])
        fig.tight_layout(); fig.savefig(CHARTS/"asset_profit.png",dpi=160); plt.close(fig)
        fig,ax=plt.subplots(figsize=(9,4.4))
        for h in holdings:
            if h["history"]: ax.plot([x["date"] for x in h["history"]],[x["close"] for x in h["history"]],label=h["ticker"])
        ax.set_title("Market price history (1Y)"); ax.set_ylabel(holdings[0]["currency"]); ax.tick_params(axis="x",rotation=35); ax.legend()
        fig.tight_layout(); fig.savefig(CHARTS/"price_history.png",dpi=160); plt.close(fig)
    else:
        for filename in ["investment_allocation.png","asset_profit.png","price_history.png"]:
            fig,ax=plt.subplots(); ax.text(.5,.5,"No Notion trading records",ha="center",va="center"); ax.axis("off"); fig.savefig(CHARTS/filename); plt.close(fig)

    # Existing creative income/expense chart remains based on project sample data.
    monthly=defaultdict(lambda:{"income":0,"expense":0})
    for tx in DATA["transactions"]: monthly[tx["date"][:7]][tx["type"]]+=tx["amount"]
    months=sorted(monthly)
    fig,ax=plt.subplots(figsize=(9,4))
    ax.plot(months,[monthly[m]["income"] for m in months],marker="o",label="Income")
    ax.plot(months,[monthly[m]["expense"] for m in months],marker="o",label="Expense")
    ax.set_title("Monthly creative and personal cashflow (KRW)"); ax.tick_params(axis="x",rotation=35); ax.legend(); ax.grid(alpha=.2)
    fig.tight_layout(); fig.savefig(CHARTS/"monthly_cashflow.png",dpi=160); plt.close(fig)

def make_html(holdings,summary,market):
    cur=summary["currency"]
    cards=[
      ("Portfolio value",money(summary.get("value",0),cur)),
      ("Unrealized P/L",money(summary.get("profit",0),cur)),
      ("Return",f'{summary.get("rate",0):.2f}%'),
      ("Realized P/L",money(summary.get("realized",0),cur))]
    card_html="".join(f'<div class="card"><small>{html.escape(k)}</small><b>{html.escape(v)}</b></div>' for k,v in cards)
    rows=""
    for h in holdings:
        rows+=f'<tr><td>{html.escape(h["ticker"])}</td><td>{html.escape(h["name"])}</td><td>{h["quantity"]:,.4g}</td><td>{money(h["avg_cost"],cur)}</td><td>{money(h["current_price"],cur)}</td><td>{money(h["value"],cur)}</td><td>{money(h["profit"],cur)} ({h["rate"]:.2f}%)</td><td>{h["weight"]:.1f}%</td><td>{money(h["realized"],cur)}</td></tr>'
    fetched=summary.get("quote_time") or "No quote timestamp"
    source=summary.get("source") or "Yahoo Finance chart endpoint (unofficial)"
    status="Latest available quote data" if holdings else "No open holdings"
    history_img='<img src="charts/price_history.png" alt="1-year market price history">'
    html_doc=f'''<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>YUPI Finance & Creative Log</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#f3f8fc;color:#243746;font:15px/1.6 Arial,'Noto Sans KR',sans-serif}}main{{max-width:1180px;margin:28px auto;padding:0 18px}}header,.panel,.card{{background:white;border:1px solid #e1edf5;border-radius:18px;padding:22px;margin-bottom:16px}}header{{background:linear-gradient(120deg,#dff1ff,#a9d8fa)}}h1{{color:#214f73;margin:6px 0}}h2{{font-size:19px;color:#28628e}}.notice,small,.muted{{color:#718392;font-size:12px}}.grid{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}}.card b{{display:block;font-size:22px;color:#28628e;margin-top:5px}}.tablewrap{{overflow:auto}}table{{width:100%;border-collapse:collapse;min-width:950px;font-size:13px}}th,td{{padding:10px;border-bottom:1px solid #e9eff4;text-align:left;white-space:nowrap}}th{{background:#edf7ff}}.charts{{display:grid;grid-template-columns:1fr 1fr;gap:16px}}.charts img{{width:100%;height:auto}}@media(max-width:760px){{.grid{{grid-template-columns:repeat(2,1fr)}}.charts{{grid-template-columns:1fr}}}}
</style></head><body><main>
<header><small>PERSONAL FINANCE × CREATIVE ARCHIVE</small><h1>YUPI FINANCE & CREATIVE LOG</h1><div>Notion 거래내역 기반 투자 분석 대시보드</div><p class="notice">검증용 가상 거래 4건이 포함되어 있습니다. 실제 투자 내역이 아닙니다. USD 자산만 합산하며 환율 변환은 하지 않습니다.</p></header>
<div class="grid">{card_html}</div>
<section class="panel"><h2>01 / INVESTMENT PORTFOLIO</h2><p class="muted">{html.escape(status)} · 기준시각: {html.escape(str(fetched))}<br>시세 출처: {html.escape(source)} · 비공식 Yahoo Finance chart endpoint, 지연 시세일 수 있음.</p>
<div class="tablewrap"><table><thead><tr><th>Ticker</th><th>Name</th><th>Holding</th><th>Avg. cost</th><th>Current price</th><th>Market value</th><th>Unrealized P/L</th><th>Weight</th><th>Realized P/L</th></tr></thead><tbody>{rows or '<tr><td colspan="9">Notion에 거래내역을 입력하면 포트폴리오가 표시됩니다.</td></tr>'}</tbody></table></div></section>
<section class="panel"><h2>02 / PORTFOLIO CHARTS</h2><div class="charts"><img src="charts/investment_allocation.png" alt="Portfolio allocation"><img src="charts/asset_profit.png" alt="Profit and loss"></div><h3>1-year price history</h3>{history_img}</section>
<section class="panel"><h2>03 / CREATIVE FINANCE</h2><p>창작 수입·지출 샘플 데이터 기반 월별 흐름</p><img src="charts/monthly_cashflow.png" style="width:100%" alt="Monthly cashflow"></section>
<footer class="muted">YUPI ARCHIVE · Python + Matplotlib · Not investment advice</footer>
</main></body></html>'''
    (ROOT/"index.html").write_text(html_doc,encoding="utf-8")

def main():
    holdings,summary,market=load_portfolio()
    make_charts(holdings,market)
    make_html(holdings,summary,market)
    print("Dashboard generated successfully.")
    print(f'Holdings: {len(holdings)} | value: {money(summary.get("value",0),summary["currency"])} | unrealized P/L: {money(summary.get("profit",0),summary["currency"])} | return: {summary.get("rate",0):.2f}% | realized P/L: {money(summary.get("realized",0),summary["currency"])}')
    for h in holdings: print(f'{h["ticker"]}: qty={h["quantity"]:.4g}, avg={h["avg_cost"]:.4f}, price={h["current_price"]:.4f}, P/L={h["profit"]:.2f}, return={h["rate"]:.2f}%')
if __name__=="__main__": main()
