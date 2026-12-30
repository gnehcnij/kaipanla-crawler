"""采集涨停原因板块接口的完整原始 JSON。

示例：
    python check_sector_ranking_raw.py
    python check_sector_ranking_raw.py --date 2026-12-29
    python check_sector_ranking_raw.py --date 2026-12-29 --index 1
    python check_sector_ranking_raw.py --no-day

脚本不会调用 get_sector_ranking()，避免经过项目当前的字段解析逻辑。
终端标准输出只打印接口原始 JSON；采集说明和保存路径打印到标准错误。
"""

import argparse
import json
import sys
import uuid
from datetime import date
from pathlib import Path

import requests


ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
URL = "https://apphwhq.longhuvip.com/w1/api/index.php"
HEADERS = {
    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
    "User-Agent": (
        "Dalvik/2.1.0 (Linux; U; Android 9; SHARK PRS-A0 "
        "Build/PQ3A.190605.01141736)"
    ),
    "Host": "apphwhq.longhuvip.com",
    "Connection": "Keep-Alive",
    "Accept-Encoding": "gzip",
}


def build_payload(day, index):
    payload = {
        "a": "GetPlateInfo_w38",
        "st": "100",
        "c": "DailyLimitResumption",
        "PhoneOSNew": "1",
        "DeviceID": str(uuid.uuid4()),
        "VerSion": "5.21.0.2",
        "Index": str(index),
        "apiv": "w42",
    }
    if day is not None:
        payload["Day"] = day
    return payload


def save_json(raw, day, index, success):
    if success and day is not None:
        folder = DATA_DIR / "sector_ranking_raw"
        name = f"{day}_index{index}.json"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / name
        path.write_text(
            json.dumps(raw, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    else:
        folder = DATA_DIR / "errors" / "sector_ranking_raw"
        folder.mkdir(parents=True, exist_ok=True)
        stamp = date.today().strftime("%Y-%m-%d")
        name = f"{stamp}_index{index}.json"
        path = folder / name
        suffix = 1
        while path.exists():
            suffix += 1
            path = folder / f"{stamp}_index{index}_{suffix}.json"
        path.write_text(
            json.dumps(raw, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    print(f"完整原始 JSON 已保存：{path}", file=sys.stderr)
    return path


def fetch(day, index, timeout):
    payload = build_payload(day, index)
    print(f"请求参数：{payload}", file=sys.stderr)
    raw = None
    success = False

    try:
        response = requests.post(
            URL,
            data=payload,
            headers=HEADERS,
            verify=True,
            proxies={"http": None, "https": None},
            timeout=timeout,
        )
        response.raise_for_status()
        raw = response.json()
        success = isinstance(raw, dict) and str(raw.get("errcode")) == "0"
    except requests.RequestException as exc:
        raw = {"_local_error": f"{type(exc).__name__}: {exc}"}
        print(f"请求失败：{exc}", file=sys.stderr)
    except ValueError as exc:
        raw = {"_local_error": f"响应不是有效 JSON：{exc}"}
        print(f"响应解析失败：{exc}", file=sys.stderr)
    finally:
        if raw is not None:
            save_json(raw, day, index, success)

    if raw is None:
        raw = {"_local_error": "没有收到响应"}
    print(json.dumps(raw, ensure_ascii=False, indent=2))
    return 0 if success else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--date",
        default=date.today().isoformat(),
        help="请求日期 YYYY-MM-DD，默认今天；日期会原样作为 Day 发送",
    )
    parser.add_argument(
        "--no-day",
        action="store_true",
        help="不发送 Day 参数，用于确认接口是否只返回实时数据",
    )
    parser.add_argument("--index", type=int, default=0, help="分页索引，默认 0")
    parser.add_argument("--timeout", type=int, default=12, help="超时秒数，默认 12")
    args = parser.parse_args()

    try:
        if args.index < 0:
            parser.error("--index 不能小于 0")
        if args.timeout <= 0:
            parser.error("--timeout 必须大于 0")
        day = None if args.no_day else date.fromisoformat(args.date).isoformat()
    except ValueError:
        parser.error("--date 必须是 YYYY-MM-DD 格式")

    return fetch(day, args.index, args.timeout)


if __name__ == "__main__":
    raise SystemExit(main())
