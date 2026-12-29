"""联网核对市场情绪。示例：python check_market_sentiment.py 2026-12-28 --live"""

import argparse
import json
from datetime import date, datetime
from pathlib import Path
from unittest.mock import patch

import requests

from kaipanla_crawler import KaipanlaCrawler


DATA_DIR = Path(__file__).resolve().parent / 'data'


def save_response(payload, day, success):
    folder = DATA_DIR / ('market_sentiment' if day else 'realtime_market_mood')
    now = datetime.now()
    name = day or now.strftime('%Y-%m-%d_%H%M%S')
    if not success:
        folder = DATA_DIR / 'errors' / folder.name
        name = f'{day}_{now:%Y%m%d_%H%M%S}' if day else name
    folder.mkdir(parents=True, exist_ok=True)
    content = json.dumps(payload, ensure_ascii=False, indent=2) + '\n'
    path = folder / f'{name}.json'
    if day and success:
        path.write_text(content, encoding='utf-8')
    else:
        # 同一秒内多次采集，保留每份快照。
        suffix = 1
        while True:
            try:
                with path.open('x', encoding='utf-8') as file:
                    file.write(content)
                break
            except FileExistsError:
                suffix += 1
                path = folder / f'{name}_{suffix}.json'
    print('完整 JSON 已保存：', path)


def check(query, day=None):
    # 仅在本次调用中启用证书校验、限制等待时间，并保留原始响应供核对。
    post = requests.post
    raw = None

    def capture(*args, **kwargs):
        nonlocal raw
        kwargs.update(timeout=12, verify=True)
        response = post(*args, **kwargs)
        raw = response.json()
        response.raise_for_status()
        return response

    print(f'\n{query.__name__} | {day or "实时"}')
    success = False
    try:
        with patch('kaipanla_crawler.requests.post', capture):
            result = query(day) if day else query()
        success = validate(raw or {}, result, day)
        return success
    finally:
        if raw is not None:
            save_response(raw, day, success)


def validate(raw, result, day):
    if str(raw.get('errcode')) != '0':
        print('查询失败：', raw.get('errcode', '无响应'), raw.get('errmsg', ''))
        return False
    if day and raw.get('date') != day:
        print('返回日期与请求不符：', raw.get('date'))
        return False
    fields = ('ZT', 'SJZT', 'DT', 'SJDT', 'SZJS', 'XDJS', '0') if day else (
        'ZTJS', 'DTJS', 'SZJS', 'XDJS')
    data = raw.get('info' if day else 'list') or {}
    missing = [key for key in fields if data.get(key) in (None, '')]
    if missing:
        print('缺少字段：', missing)
        return False
    if day and not result.empty:
        print(result.to_string(index=False))
        if data.get('sign'):
            print('接口评价：', data['sign'])
    elif not day and result:
        print('  '.join(f'{key}: {result[key]}' for key in ('上涨家数', '下跌家数', '涨停家数', '跌停家数')))
    else:
        print('解析结果为空')
        return False
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dates', nargs='*', type=date.fromisoformat, help='历史日期 YYYY-MM-DD，可传多个')
    parser.add_argument('--live', action='store_true', help='同时查询实时市场情绪')
    args = parser.parse_args()
    crawler = KaipanlaCrawler()
    jobs = [(crawler.get_market_sentiment, d.isoformat()) for d in args.dates]
    if not jobs and not args.live:
        jobs.append((crawler.get_market_sentiment, date.today().isoformat()))
    if args.live or not args.dates:
        jobs.append((crawler.get_realtime_market_mood, None))
    success = True
    for method, day in jobs:
        try:
            if not check(method, day):
                success = False
        except Exception as exc:
            print('测试异常：', exc)
            success = False
    return 0 if success else 1


if __name__ == '__main__':
    raise SystemExit(main())
