"""调用 get_realtime_rise_fall_analysis()，保存全部原始响应和解析结果。

示例：
    python check_rise_fall_analysis_verify.py

该方法会请求：
    1. RiseFallAnalysis：涨跌分析历史列表
    2. GetTrendIncremental：801900 昨日涨停股指数走势
    3. GetTrendIncremental：801903 昨日断板股指数走势
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

import requests

from kaipanla_crawler import KaipanlaCrawler


ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"


def save_result(payload, success):
    now = datetime.now()
    if success:
        folder = DATA_DIR / "rise_fall_analysis"
        path = folder / f"{now:%Y-%m-%d_%H%M%S}.json"
    else:
        folder = DATA_DIR / "errors" / "rise_fall_analysis"
        path = folder / f"{now:%Y-%m-%d_%H%M%S_%f}.json"
    folder.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"验证结果已保存：{path}", file=sys.stderr)
    return path


def check(timeout):
    crawler = KaipanlaCrawler()
    original_post = requests.post
    captured = []

    def capture(*args, **kwargs):
        kwargs["verify"] = True
        kwargs["timeout"] = timeout
        response = original_post(*args, **kwargs)
        raw = response.json()
        captured.append({
            "request": {
                "url": args[0] if args else kwargs.get("url"),
                "params": kwargs.get("params"),
                "data": kwargs.get("data"),
            },
            "response": raw,
        })
        response.raise_for_status()
        return response

    parsed = None
    local_error = None
    try:
        with patch("kaipanla_crawler.requests.post", capture):
            parsed = crawler.get_realtime_rise_fall_analysis(timeout=timeout)
    except Exception as exc:
        local_error = f"{type(exc).__name__}: {exc}"

    analysis = next(
        (item["response"] for item in captured
         if item["request"]["data"].get("a") == "RiseFallAnalysis"),
        None,
    )
    response_ok = isinstance(analysis, dict) and str(analysis.get("errcode")) == "0"
    info = analysis.get("info") if isinstance(analysis, dict) else None
    info_valid = isinstance(info, list) and bool(info) and all(
        isinstance(row, list) and len(row) >= 7 for row in info
    )
    success = response_ok and info_valid and local_error is None and bool(parsed)

    payload = {
        "requests": captured,
        "parsed_result": parsed,
        "validation": {
            "request_count": len(captured),
            "analysis_info_rows": len(info) if isinstance(info, list) else None,
            "response_ok": response_ok,
            "info_valid": info_valid,
            "local_error": local_error,
        },
    }
    save_result(payload, success)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if success else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timeout", type=int, default=12, help="每个请求的超时秒数，默认 12")
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error("--timeout 必须大于 0")
    return check(args.timeout)


if __name__ == "__main__":
    raise SystemExit(main())
