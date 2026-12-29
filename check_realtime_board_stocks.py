"""实时连板明细。默认查询所有梯队；示例：python check_realtime_board_stocks.py 2 5"""

import argparse
import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

import requests

from kaipanla_crawler import KaipanlaCrawler


DATA_DIR = Path(__file__).resolve().parent / 'data'
BOARDS = (1, 2, 3, 4, 5)


def validate(board, raw, stocks):
    if not isinstance(raw, dict) or str(raw.get('errcode')) != '0':
        raise ValueError(f'业务响应异常：{raw}')
    info = raw.get('info')
    if not isinstance(info, list) or len(info) < 2 or not isinstance(info[0], list):
        raise ValueError('缺少股票列表或行情日期')
    if len(info[0]) != len(stocks):
        raise ValueError(f'原始 {len(info[0])} 只，解析出 {len(stocks)} 只')
    for row, stock in zip(info[0], stocks):
        days = int(stock['consecutive_days'])
        if min(days, 5) != board or days != int(row[15]) or stock['stock_code'] != row[0]:
            raise ValueError(f'股票代码或连板天数不符：{row[0]}')
    return datetime.strptime(info[1], '%Y-%m-%d').date()


def check(boards):
    crawler = KaipanlaCrawler()
    post = requests.post
    responses, errors = {}, {}
    dates = set()
    ladder = defaultdict(list)

    def capture(*args, **kwargs):
        kwargs.update(verify=True, timeout=12)
        response = post(*args, **kwargs)
        responses[int(kwargs['data']['PidType'])] = response.json()
        response.raise_for_status()
        return response

    with patch('kaipanla_crawler.requests.post', capture):
        for board in boards:
            try:
                stocks = crawler.get_realtime_board_stocks(board_type=board, timeout=12)
                if board not in responses:
                    raise ValueError('未收到有效 JSON')
                dates.add(validate(board, responses[board], stocks))
                for stock in stocks:
                    ladder[int(stock['consecutive_days'])].append(stock)
            except (ValueError, KeyError, TypeError, IndexError) as exc:
                errors[board] = str(exc)

    if len(dates) > 1:
        errors['日期'] = '不同梯队的行情日期不一致'
    content = json.dumps(responses, ensure_ascii=False, indent=2)
    print(content)
    folder = (DATA_DIR / 'errors' if errors else DATA_DIR) / 'realtime_board_stocks'
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime('%Y-%m-%d_%H%M%S')
    path = folder / f'{stamp}.json'
    suffix = 1
    while True:
        try:
            with path.open('x', encoding='utf-8') as file:
                file.write(content + '\n')
            break
        except FileExistsError:
            suffix += 1
            path = folder / f'{stamp}_{suffix}.json'
    print(f'已保存 {len(responses)}/{len(boards)} 份响应：{path}')
    if errors:
        print('校验失败：', errors)
        return False
    print(f'行情日期：{next(iter(dates))}，所选梯队共 {sum(map(len, ladder.values()))} 只')
    for days in sorted(ladder, reverse=True):
        stocks = ladder[days]
        names = '、'.join(f"{s['stock_name']}({s['stock_code']})" for s in stocks)
        print(f'{days} 板 {len(stocks)} 只：{names}')
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('boards', nargs='*', type=int, metavar='BOARD',
                        help='1 至 4 对应首板至四板，5 为五板及以上，默认全部')
    boards = list(dict.fromkeys(parser.parse_args().boards or BOARDS))
    if any(board not in BOARDS for board in boards):
        parser.error('只支持 1 至 5；查询五板及以上请传 5')
    return int(not check(boards))


if __name__ == '__main__':
    raise SystemExit(main())
