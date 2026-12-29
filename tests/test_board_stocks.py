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
