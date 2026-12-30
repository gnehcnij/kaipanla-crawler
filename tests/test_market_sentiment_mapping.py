"""get_market_sentiment() 已确认字段的离线映射测试。"""

import unittest
from unittest.mock import Mock, patch

from kaipanla_crawler import KaipanlaCrawler


class MarketSentimentMappingTest(unittest.TestCase):
    def test_volume_and_change_distribution(self):
        info = {
            "ZT": "53", "SJZT": "44", "DT": "60", "SJDT": "46",
            "SZJS": "2030", "XDJS": "3355", "0": "190",
            "szln": 52052846, "qscln": 113461118,
            "s_zrcs": 55638629, "q_zrcs": 122649720,
            "s_zrtj": 55638629, "q_zrtj": 122649720,
            "ZSZDFB": "828,1322,82,215,272,13,101,181,11,11,37,2,27,23,0,152,136,12,",
            "sign": "市场人气低迷",
        }
        info.update({str(key): str(abs(key) + 100) for key in range(-10, 11)})
        response = Mock()
        response.json.return_value = {
            "info": info,
            "date": "2026-12-28",
            "errcode": "0",
        }
        response.raise_for_status.return_value = None

        with patch("kaipanla_crawler.requests.post", return_value=response):
            frame = KaipanlaCrawler().get_market_sentiment("2026-12-28")

        row = frame.iloc[0]
        self.assertEqual(row["上证量能"], 52052846)
        self.assertEqual(row["沪深量能"], 113461118)
        self.assertEqual(row["昨日上证量能"], 55638629)
        self.assertEqual(row["昨日沪深量能"], 122649720)
        self.assertEqual(row["涨跌幅家数"][-10], 110)
        self.assertEqual(row["涨跌幅家数"][0], 100)
        self.assertEqual(row["涨跌幅家数"][10], 110)
        self.assertEqual(row["市场评价"], "市场人气低迷")
        self.assertEqual(
            row["ZSZDFB"],
            "828,1322,82,215,272,13,101,181,11,11,37,2,27,23,0,152,136,12,",
        )


if __name__ == "__main__":
    unittest.main()
