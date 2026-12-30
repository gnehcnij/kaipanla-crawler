"""get_sector_ranking() 已确认字段的离线映射测试。"""

import unittest
from unittest.mock import Mock, patch

from kaipanla_crawler import KaipanlaCrawler


class SectorRankingMappingTest(unittest.TestCase):
    def test_confirmed_stock_fields(self):
        row = [
            "002912", "中新赛克", 0, "", 10, 0, 1798507559, 1,
            198400640, "首板", 1, "AI安全、网络安全", 62880819,
            101728202, 3.56, 2857423855, "数据安全", "数据安全+AI安全", 0,
        ]
        raw = {
            "nums": {"SZJS": 3472, "XDJS": 1954, "ZT": 60, "DT": 15,
                     "ZBL": 20, "yestRase": 2.89},
            "list": [{
                "ZSCode": "801584",
                "ZSName": "数字经济",
                "num": 1,
                "StockList": [row],
            }],
            "date": "2026-12-29",
            "Day": ["2026-12-30"],
            "errcode": "0",
        }
        response = Mock()
        response.json.return_value = raw
        response.raise_for_status.return_value = None

        with patch("kaipanla_crawler.requests.post", return_value=response):
            result = KaipanlaCrawler().get_sector_ranking("2026-12-29")

        self.assertEqual(result["summary"]["炸板率(%)"], 20)
        self.assertEqual(result["summary"]["昨日涨停表现(%)"], 2.89)
        self.assertNotIn("涨跌比", result["summary"])
        self.assertNotIn("昨日涨跌比", result["summary"])
        stock = result["sectors"][0]["stocks"][0]
        self.assertEqual(stock["涨停幅度"], 10)
        self.assertEqual(stock["涨停时间"], 1798507559)
        self.assertEqual(stock["封单额"], 198400640)
        self.assertEqual(stock["连板描述"], "首板")
        self.assertEqual(stock["连板天数"], 1)
        self.assertEqual(stock["板块"], "AI安全、网络安全")
        self.assertEqual(stock["主力净额"], 62880819)
        self.assertEqual(stock["成交额"], 101728202)
        self.assertEqual(stock["换手率"], 3.56)
        self.assertEqual(stock["实际流通市值"], 2857423855)
        self.assertEqual(stock["是否开板"], 0)
        self.assertNotIn("首次封板时间", stock)
        self.assertNotIn("涨停价", stock)
        self.assertNotIn("是否首板", stock)


if __name__ == "__main__":
    unittest.main()
