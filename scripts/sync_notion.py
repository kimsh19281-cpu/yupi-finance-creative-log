"""Sync YUPI Trading Log rows from Notion into data/notion_trades.json.

Required environment variables:
  NOTION_TOKEN
  NOTION_DATA_SOURCE_ID
"""
import json
import os
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "notion_trades.json"
API_BASE = "https://api.notion.com/v1"
API_VERSION = "2025-09-03"


def plain_text(prop):
    if not prop:
        return ""
    kind = prop.get("type")
    if kind in ("title", "rich_text"):
        return "".join(x.get("plain_text", "") for x in prop.get(kind, []))
    if kind == "select":
        return (prop.get("select") or {}).get("name", "")
    if kind == "number":
        return prop.get("number")
    if kind == "date":
        return (prop.get("date") or {}).get("start", "")
    return ""


def main():
    token = os.environ["NOTION_TOKEN"]
    data_source_id = os.environ["NOTION_DATA_SOURCE_ID"]
    headers = {
        "Authorization": f"Bearer {token}",
        "Notion-Version": API_VERSION,
        "Content-Type": "application/json",
    }

    rows = []
    cursor = None
    while True:
        body = {"page_size": 100}
        if cursor:
            body["start_cursor"] = cursor
        response = requests.post(
            f"{API_BASE}/data_sources/{data_source_id}/query",
            headers=headers,
            json=body,
            timeout=30,
        )
        response.raise_for_status()
        payload = response.json()

        for page in payload.get("results", []):
            props = page.get("properties", {})
            row = {
                "交易명": plain_text(props.get("거래명")),
                "거래일": plain_text(props.get("거래일")),
                "종목": plain_text(props.get("종목")),
                "거래유형": plain_text(props.get("거래유형")),
                "수량": plain_text(props.get("수량")),
                "거래단가": plain_text(props.get("거래단가")),
                "수수료": plain_text(props.get("수수료")),
                "메모": plain_text(props.get("메모")),
                "notion_page_id": page.get("id"),
                "notion_url": page.get("url"),
            }
            rows.append(row)

        if not payload.get("has_more"):
            break
        cursor = payload.get("next_cursor")

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(
            {
                "source": "Notion YUPI Trading Log",
                "data_source_id": data_source_id,
                "record_count": len(rows),
                "records": rows,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"Synced {len(rows)} Notion trading records to {OUTPUT}")


if __name__ == "__main__":
    main()
