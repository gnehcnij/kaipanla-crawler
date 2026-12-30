"""离线回归：python -m unittest discover -s tests -p test_board_stocks.py"""

import unittest
from unittest.mock import Mock, patch

from kaipanla_crawler import KaipanlaCrawler


DAY = '2026-12-02'


def row(days):
    values = [0] * 23
    values[0], values[1] = f'{days:06d}', f'股票{days}'
    values[5], values[12], values[15] = '算力', '算力、通信', str(days)
    return values


class BoardStocksTest(unittest.TestCase):
    def setUp(self):
        self.crawler = KaipanlaCrawler()
        self.groups = {1: [row(1)], 2: [row(2)], 3: [], 4: [], 5: [row(5), row(6)]}
        self.payloads = {n: {'errcode': '0', 'info': [rows, DAY]}
                         for n, rows in self.groups.items()}
        mock = patch('kaipanla_crawler.requests.post', side_effect=self.respond)
        self.post = mock.start()
        self.addCleanup(mock.stop)

    def respond(self, url, *, data, **kwargs):
        response = Mock()
        response.json.return_value = self.payloads[int(data['PidType'])]
        return response

    def test_all_boards_and_routes(self):
        live = self.crawler.get_board_stocks()
        self.assertEqual([s['consecutive_days'] for s in live], [1, 2, 5, 6])
        self.assertEqual(live[-1]['board_type'], 5)
        self.assertEqual(self.post.call_count, 5)
        for call in self.post.call_args_list:
            self.assertEqual(call.args[0], self.crawler.sector_base_url)
            self.assertEqual(call.kwargs['data']['c'], 'HomeDingPan')
            self.assertNotIn('Day', call.kwargs['data'])
        self.post.reset_mock()
        self.assertEqual(self.crawler.get_board_stocks(date=DAY, timeout=7), live)
        self.assertEqual(self.post.call_count, 5)
        for call in self.post.call_args_list:
            self.assertEqual(call.args[0], self.crawler.base_url)
            self.assertEqual(call.kwargs['data']['c'], 'HisHomeDingPan')
            self.assertEqual(call.kwargs['data']['Day'], DAY)
            self.assertEqual(call.kwargs['timeout'], 7)

    def test_board_field_mapping(self):
        values = row(5)
        values[:23] = [
            '002212', '天融信', 1, '', 1798508259, '数字经济',
            348137792, 872173632, 119773745, 1242063078,
            -1122289333, 2276713056, '量子科技、AI应用',
            11960204126, 19.84, 5, 0, 13.3, '7天5板',
            '801584', 22, 10.25, 9.98,
        ]
        self.payloads[5] = {'errcode': '0', 'info': [[values], DAY]}
        stock = self.crawler.get_board_stocks(5, DAY)[0]
        self.assertNotIn('timestamp', stock)
        self.assertNotIn('change_pct', stock)
        self.assertTrue(stock['is_margin'])
        self.assertEqual(stock['first_limit_up_time'], 1798508259)
        self.assertEqual(stock['seal_amount'], 348137792)
        self.assertEqual(stock['max_seal_amount'], 872173632)
        self.assertEqual(stock['main_net_amount'], 119773745)
        self.assertEqual(stock['main_buy'], 1242063078)
        self.assertEqual(stock['main_sell'], -1122289333)
        self.assertEqual(stock['turnover'], 2276713056)
        self.assertEqual(stock['circulating_market_cap'], 11960204126)
        self.assertEqual(stock['turnover_rate'], 19.84)
        self.assertEqual(stock['amplitude'], 13.3)
        self.assertEqual(stock['sector_limit_up_count'], 22)

    def test_single_and_invalid_arguments(self):
        for board in (0, 6, True, '1'):
            with self.assertRaises(ValueError):
                self.crawler.get_board_stocks(board)
        with self.assertRaises(ValueError):
            self.crawler.get_board_stocks(date='2026-02-30')
        self.post.assert_not_called()
        self.assertEqual(self.crawler.get_board_stocks(1, DAY)[0]['stock_code'], '000001')
        self.post.assert_called_once()
        self.assertEqual(self.crawler.get_board_stocks(3), [])

    def test_no_partial_results(self):
        for payload in ({'errcode': '1020'}, {'errcode': '0', 'info': [[], '2026-12-01']},
                        {'errcode': '0', 'info': [[row(2)[:13]], DAY]},
                        {'errcode': '0', 'info': [[row(4)], DAY]}):
            self.payloads[2] = payload
            with self.assertRaises(ValueError):
                self.crawler.get_board_stocks()

    def test_legacy_interfaces(self):
        first = self.crawler.get_realtime_board_stocks()
        grouped = self.crawler.get_realtime_all_boards_stocks()
        self.assertEqual(first, grouped['first_board'])
        self.assertEqual(grouped['statistics']['total_stocks'], 4)
        self.assertEqual(len(grouped['fifth_board_plus']), 2)
        self.post.reset_mock()
        self.groups[2][0] = row(2)[:13]
        history = self.crawler.get_consecutive_limit_up(DAY)
        self.assertEqual(self.post.call_count, 4)
        self.assertEqual(list(history['ladder']), [6, 5, 2])
        self.assertEqual(history['ladder'][2][0]['连板天数'], 2)
        self.assertEqual(history['max_consecutive'], 6)
        self.assertEqual(history['max_consecutive_stocks'], '股票6')
        self.assertEqual(history['max_consecutive_concepts'], '算力、通信')
