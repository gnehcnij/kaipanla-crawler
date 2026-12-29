"""联网测试历史连板明细，示例：python check_consecutive_limit_up.py 2026-12-28"""

import argparse
import json
from datetime import date, datetime
from unittest.mock import patch

import requests

from check_limit_up_ladder import DATA_DIR, previous_weekday
from kaipanla_crawler import KaipanlaCrawler


def check(day):
    print(f'get_consecutive_limit_up | {day}')
    post = requests.post
    responses = {}
    errors = {}

    def capture(*args, **kwargs):
        board = int(kwargs['data']['PidType'])
        kwargs.update(verify=True, timeout=12)
        try:
            response = post(*args, **kwargs)
            responses[board] = response.json()
            response.raise_for_status()
            return response
        except requests.RequestException as exc:
            errors[board] = str(exc)
            raise

    result = {}
    try:
        with patch('kaipanla_crawler.requests.post', capture):
            result = KaipanlaCrawler().get_consecutive_limit_up(day, timeout=12)
    except Exception as exc:
        errors['解析'] = str(exc)

    ladder = result.get('ladder', {})
    boards = (5, 4, 3, 2)
    if set(responses) - set(boards):
        errors['请求'] = '存在无效的 PidType'
    for board in boards:
        if board in errors:
            continue
        raw = responses.get(board)
        if not isinstance(raw, dict):
            errors[board] = '缺少有效 JSON 对象'
            continue
        if str(raw.get('errcode')) != '0':
            errors[board] = f"{raw.get('errcode')} {raw.get('errmsg', '')}"
            continue
        info = raw.get('info')
        if not isinstance(info, list) or not info or not isinstance(info[0], list):
            errors[board] = 'info 格式异常'
        elif raw.get('date', day) != day or (len(info) > 1 and info[1] != day):
            errors[board] = '响应日期不符'
        else:
            expected = sorted((int(row[15]), row[0]) for row in info[0]
                              if len(row) > 15 and str(row[15]).isdecimal())
            actual = sorted((days, stock['股票代码']) for days, stocks in ladder.items()
                            if min(days, 5) == board for stock in stocks)
            if len(expected) != len(info[0]) or expected != actual:
                errors[board] = '连板天数缺失或解析后的股票梯队与原始响应不一致'

    content = json.dumps(responses, ensure_ascii=False, indent=2)
    print(content)
    if errors:
        stamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
        path = DATA_DIR / 'errors' / 'consecutive_limit_up' / f'{day}_{stamp}.json'
        print('校验失败：', errors)
    else:
        path = DATA_DIR / 'consecutive_limit_up' / f'{day}.json'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content + '\n', encoding='utf-8')
    print(f'已保存 {len(responses)}/{len(boards)} 份响应：{path}')
    for board, stocks in ladder.items():
        names = '、'.join(f"{s['股票名称']}({s['股票代码']})" for s in stocks)
        print(f'{board} 板 {len(stocks)} 只：{names}')
    return not errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dates', nargs='*', type=date.fromisoformat,
                        help='YYYY-MM-DD，可传多个，默认上一个工作日（仅排除周末）')
    args = parser.parse_args()
    failed = False
    for day in args.dates or [previous_weekday()]:
        if not check(day.isoformat()):
            failed = True
    return int(failed)


if __name__ == '__main__':
    raise SystemExit(main())
