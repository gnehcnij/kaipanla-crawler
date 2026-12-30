"""调用 get_limit_up_ladder()，同时保存原始响应和解析结果。

示例：
    python check_limit_up_ladder_verify.py --date 2026-12-28

保存内容包括：
    - request：实际请求参数
    - raw_response：ZhangTingExpression 的完整原始 JSON
    - parsed_result：get_limit_up_ladder() 返回的 DataFrame 转换结果
    - validation：响应和字段数量校验信息

当前字段约定：info[4] 为二板晋级率，info[5] 为三板晋级率，
info[6] 为高度板晋级率。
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


def save_result(payload, day, success):
    if success:
        folder = DATA_DIR / "limit_up_ladder"
        path = folder / f"{day}_verify.json"
    else:
        stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S_%f")
        folder = DATA_DIR / "errors" / "limit_up_ladder"
        path = folder / f"{day}_verify_{stamp}.json"
    folder.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"验证结果已保存：{path}", file=sys.stderr)
    return path


def check(day, timeout):
    crawler = KaipanlaCrawler()
    original_post = requests.post
    captured = {"request": None, "raw_response": None}

    def capture(*args, **kwargs):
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

    frame = None
    local_error = None
    try:
        with patch("kaipanla_crawler.requests.post", capture):
            frame = crawler.get_limit_up_ladder(day)
    except Exception as exc:
        local_error = f"{type(exc).__name__}: {exc}"

    raw = captured["raw_response"]
    info = raw.get("info") if isinstance(raw, dict) else None
    response_ok = isinstance(raw, dict) and str(raw.get("errcode")) == "0"
    info_valid = isinstance(info, list) and len(info) >= 12
    parsed = [] if frame is None else frame.to_dict(orient="records")
    success = response_ok and info_valid and local_error is None and bool(parsed)

    payload = {
        "request": captured["request"],
        "raw_response": raw,
        "parsed_result": parsed,
        "validation": {
            "requested_date": day,
            "returned_date": raw.get("date") if isinstance(raw, dict) else None,
            "response_ok": response_ok,
            "info_length": len(info) if isinstance(info, list) else None,
            "parsed_row_count": len(parsed),
            "local_error": local_error,
        },
    }
    save_result(payload, day, success)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if success else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--date",
        default=date.today().isoformat(),
        help="查询日期 YYYY-MM-DD，默认今天",
    )
    parser.add_argument("--timeout", type=int, default=12, help="超时秒数，默认 12")
    args = parser.parse_args()

    try:
        day = date.fromisoformat(args.date).isoformat()
    except ValueError:
        parser.error("--date 必须是 YYYY-MM-DD 格式")
    if args.timeout <= 0:
        parser.error("--timeout 必须大于 0")
    return check(day, args.timeout)


if __name__ == "__main__":
    raise SystemExit(main())
