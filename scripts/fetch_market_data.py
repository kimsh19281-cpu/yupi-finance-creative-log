"""Fetch Yahoo Finance chart quotes for tickers present in the Notion trading ledger.
Yahoo's chart endpoint is unofficial and quotes may be delayed.
"""
import json, os, time
from datetime import datetime, timezone
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parents[1]
TRADES = ROOT / "data" / "notion_trades.json"
OUT = ROOT / "data" / "market_prices.json"
BASE = "https://query1.finance.yahoo.com/v8/finance/chart/{}"

def main():
    payload = json.loads(TRADES.read_text(encoding="utf-8")) if TRADES.exists() else {"records":[]}
    tickers = sorted({str(x.get("종목","")).strip().upper() for x in payload.get("records",[]) if x.get("종목")})
    if not tickers:
        OUT.write_text(json.dumps({"source":"Yahoo Finance chart endpoint","fetched_at":datetime.now(timezone.utc).isoformat(),"quotes":{}},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        print("No tickers in Notion ledger; wrote empty quote set.")
        return
    headers={"User-Agent":"Mozilla/5.0 (compatible; YUPI-Dashboard/1.0)"}
    quotes={}
    errors={}
    for ticker in tickers:
        try:
            response=requests.get(BASE.format(ticker),params={"range":"1y","interval":"1d"},headers=headers,timeout=25)
            response.raise_for_status()
            result=response.json().get("chart",{}).get("result")
            if not result:
                raise ValueError(response.json().get("chart",{}).get("error") or "No chart data")
            item=result[0]
            meta=item.get("meta",{})
            price=meta.get("regularMarketPrice")
            if price is None:
                closes=item.get("indicators",{}).get("quote",[{}])[0].get("close",[])
                price=next((v for v in reversed(closes) if v is not None),None)
            if price is None:
                raise ValueError("No usable market price")
            timestamps=item.get("timestamp",[])
            closes=item.get("indicators",{}).get("quote",[{}])[0].get("close",[])
            history=[{"date":datetime.fromtimestamp(ts,timezone.utc).date().isoformat(),"close":float(c)} for ts,c in zip(timestamps,closes) if c is not None]
            quotes[ticker]={"price":float(price),"currency":meta.get("currency","USD"),"exchange":meta.get("exchangeName",""),"short_name":meta.get("shortName") or meta.get("longName") or ticker,"market_time":datetime.fromtimestamp(meta.get("regularMarketTime",timestamps[-1] if timestamps else time.time()),timezone.utc).isoformat(),"history":history}
            print(f"Fetched {ticker}: {price} {quotes[ticker]['currency']} ({len(history)} history points)")
        except Exception as exc:
            errors[ticker]=str(exc)
            print(f"WARNING {ticker}: {exc}")
    if not quotes:
        raise RuntimeError("No market quotes could be fetched: "+json.dumps(errors))
    OUT.write_text(json.dumps({"source":"Yahoo Finance chart endpoint (unofficial; may be delayed)","fetched_at":datetime.now(timezone.utc).isoformat(),"quotes":quotes,"errors":errors},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f"Saved {len(quotes)} market quotes.")

if __name__=="__main__":
    main()
