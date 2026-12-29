"""联网测试连板梯队汇总。示例：python check_limit_up_ladder.py 2026-12-28"""

import argparse
import json
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

import requests

from kaipanla_crawler import KaipanlaCrawler


DATA_DIR = Path(__file__).resolve().parent / 'data'


def previous_weekday():
    # 只跳过周末，遇到休市日可在命令行指定交易日期。
    day = date.today() - timedelta(days=1)
    while day.weekday() >= 5:
        day -= timedelta(days=1)
    return day


def check(day):
    print(f'get_limit_up_ladder | {day}')
    post = requests.post
    response = None

    def capture(*args, **kwargs):
        nonlocal response
        kwargs.update(timeout=12, verify=True)
        response = post(*args, **kwargs)
        return response

    frame = None
    try:
        with patch('kaipanla_crawler.requests.post', capture):
            frame = KaipanlaCrawler().get_limit_up_ladder(day)
    except Exception as exc:
        print('爬虫解析失败：', exc)
    if response is None:
        print('未收到 HTTP 响应')
        return False

    # 即使爬虫解析失败，也保留服务端返回的完整 JSON。
    raw = response.json()
    content = json.dumps(raw, ensure_ascii=False, indent=2)
    print(content)
    success = (
        response.ok and isinstance(raw, dict)
        and str(raw.get('errcode')) == '0'
        and raw.get('date', day) == day
        and frame is not None and not frame.empty
    )
    if success:
        path = DATA_DIR / 'limit_up_ladder' / f'{day}.json'
    else:
        stamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
        path = DATA_DIR / 'errors' / 'limit_up_ladder' / f'{day}_{stamp}.json'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content + '\n', encoding='utf-8')
    print('完整 JSON 已保存：', path)

    if success:
        print(frame.to_string(index=False))
    else:
        print('响应校验失败，未覆盖历史数据。')
    return success


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dates', nargs='*', type=date.fromisoformat,
                        help='YYYY-MM-DD，可传多个，默认上一个工作日（仅排除周末）')
    args = parser.parse_args()
    failed = False
    for day in args.dates or [previous_weekday()]:
        try:
            if not check(day.isoformat()):
                failed = True
        except Exception as exc:
            print(f'{day} 测试异常：{exc}')
            failed = True
    return int(failed)


if __name__ == '__main__':
    raise SystemExit(main())
