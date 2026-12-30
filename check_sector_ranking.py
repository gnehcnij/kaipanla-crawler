"""调用 get_sector_ranking()，同时保存原始响应和解析结果。

示例：
    python check_sector_ranking.py --date 2026-12-29
    python check_sector_ranking.py --date 2026-12-29 --index 1

输出 JSON 同时包含：
    - request：实际请求参数
    - raw_response：接口返回的完整原始 JSON
    - parsed_result：get_sector_ranking() 的最终返回值
    - validation：日期和响应状态检查结果
"""

import argparse
import json
import sys
from datetime import date, datetime
from pathlib import Path
from unittest.mock import patch

import requests

from kaipanla_crawler import KaipanlaCrawler


ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"


def save_payload(payload, day, index, success):
    folder_name = "sector_ranking" if success else "errors/sector_ranking"
    folder = DATA_DIR / folder_name
    folder.mkdir(parents=True, exist_ok=True)

    if success:
        path = folder / f"{day}_index{index}.json"
        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    else:
        stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
        path = folder / f"{day}_index{index}_{stamp}.json"
        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    print(f"验证结果已保存：{path}", file=sys.stderr)
    return path


def check(day, index, timeout):
    crawler = KaipanlaCrawler()
    original_post = requests.post
    captured = {"request": None, "raw_response": None}

    def capture(*args, **kwargs):
        # 只改变本次验证请求的证书校验和超时时间，不修改项目源码。
        kwargs["verify"] = True
        kwargs["timeout"] = timeout
        captured["request"] = {
            "url": args[0] if args else kwargs.get("url"),
            "params": kwargs.get("params"),
            "data": kwargs.get("data"),
        }
        response = original_post(*args, **kwargs)
        captured["raw_response"] = response.json()
        response.raise_for_status()
        return response

    parsed_result = None
    local_error = None
    try:
        with patch("kaipanla_crawler.requests.post", capture):
            parsed_result = crawler.get_sector_ranking(
                date=day,
                index=index,
                timeout=timeout,
            )
    except Exception as exc:
        local_error = f"{type(exc).__name__}: {exc}"

    raw = captured["raw_response"]
    returned_date = raw.get("date") if isinstance(raw, dict) else None
    response_ok = isinstance(raw, dict) and str(raw.get("errcode")) == "0"
    date_match = returned_date in (None, day)
    success = response_ok and date_match and local_error is None

    payload = {
        "request": captured["request"],
        "raw_response": raw,
        "parsed_result": parsed_result,
        "validation": {
            "requested_date": day,
            "returned_date": returned_date,
            "response_ok": response_ok,
            "date_match": date_match,
            "local_error": local_error,
        },
    }
    save_payload(payload, day, index, success)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if success else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--date",
        default=date.today().isoformat(),
        help="查询日期 YYYY-MM-DD，默认今天",
    )
    parser.add_argument("--index", type=int, default=0, help="分页索引，默认 0")
    parser.add_argument("--timeout", type=int, default=12, help="超时秒数，默认 12")
    args = parser.parse_args()

    try:
        day = date.fromisoformat(args.date).isoformat()
    except ValueError:
        parser.error("--date 必须是 YYYY-MM-DD 格式")
    if args.index < 0:
        parser.error("--index 不能小于 0")
    if args.timeout <= 0:
        parser.error("--timeout 必须大于 0")
    return check(day, args.index, args.timeout)


if __name__ == "__main__":
    raise SystemExit(main())
