# 开盘啦APP数据爬虫

一个用于获取开盘啦APP数据的Python爬虫工具，支持获取市场行情、涨停板块、连板梯队等多种数据。

## 项目主要功能清单

按用途列出 [KaipanlaCrawler](kaipanla_crawler.py) 的 44 个公开查询方法。表中列出方法名，调用参数见源码和 [API 参考](API_REFERENCE.md)。清单依据源码整理，仅部分接口经过联网验证。

### 市场行情与情绪

| 方法 | 用途 |
|---|---|
| `get_daily_data` | 汇总涨跌统计、上证指数、连板梯队及回撤；单日返回 Series，区间返回 DataFrame |
| `get_new_high_data` | 查询单日或区间内每日新增百日新高股票数量 |
| `get_market_sentiment` | 按日期查询涨跌停、实际涨跌停及涨跌平家数 |
| `get_realtime_market_mood` | 查询当前上涨、下跌、涨停和跌停家数 |
| `get_realtime_actual_limit_up_down` | 获取实时实际涨跌停统计 |
| `get_realtime_rise_fall_analysis` | 获取实时涨跌分析 |
| `get_sharp_withdrawal` | 按日期查询大幅回撤股票 |
| `get_realtime_sharp_withdrawal` | 获取实时大幅回撤股票 |

### 涨停复盘与连板梯队

| 方法 | 用途 |
|---|---|
| `get_board_stocks` | [统一查询实时或历史涨停明细](API_REFERENCE.md#统一查询涨停股票)，默认含首板，支持指定梯队；返回封单、主力、成交额、换手率、振幅等已核实字段 |
| `get_limit_up_ladder` | 按日期统计各梯队数量、连板率、破板率和昨日涨停股表现 |
| `get_consecutive_limit_up` | 每日查询二板、三板、四板、五板及以上，按实际连板天数分组并提取最高板 |
| `get_market_limit_up_ladder` | 获取实时或历史市场梯队、反包股和高度标记 |
| `get_sector_limit_up_ladder` | 按板块查看实时或历史连板梯队 |
| `get_realtime_board_stocks` | 查询指定梯队个股；`board_type` 为 1 至 4，或 5（五板及以上） |
| `get_realtime_all_boards_stocks` | 分五次查询并汇总各梯队实时明细及数量 |
| `get_board_stocks_count_and_list` | 返回指定实时梯队的股票数量及列表 |
| `get_historical_broken_limit_up` | 查询指定日期曾涨停但未封住的股票 |
| `get_sector_ranking` | 按涨停原因分组，返回市场概况 `summary` 和板块明细 `sectors` |

### 板块行情与成分股

| 方法 | 用途 |
|---|---|
| `get_sector_capital_data` | 查询板块资金和成交额 |
| `get_sector_intraday` | 获取板块分时价格、成交量和成交额 |
| `get_sector_volume_turnover` | 单独查询板块分时成交量与成交额 |
| `get_sector_strength` | 获取单个板块的强度值 |
| `get_multiple_sectors_strength` | 批量查询多个板块的强度值 |
| `get_sector_strength_history` | 查询单个板块在指定日期区间的历史强度 |
| `get_sector_strength_dataframe` | 将历史强度整理为 DataFrame |
| `get_sector_strength_ndays` | 汇总最近 N 日各板块涨停数量和股票代码，默认 7 日；与板块强度值口径不同 |
| `get_sector_constituent_stocks` | 获取板块核心成分股及第一页数据（最多 30 只） |
| `get_sector_all_stocks` | 分页获取板块相关股票并去重，可用 `max_pages` 限页 |
| `get_sector_bidding_anomaly` | 查询板块竞价异动 |

### 个股、指数与 ETF

| 方法 | 用途 |
|---|---|
| `get_stock_intraday` | 查询个股分时价格、均价和成交量；五字段历史记录缺少的成交额和主力净流入会填 0 |
| `get_stock_big_order_intraday` | 查询个股大单净额分时数据 |
| `get_stock_call_auction_tick` | 读取东方财富竞价成交明细；请求未发送 `date`，无法据此确认历史日期 |
| `get_market_index` | 按日期获取大盘指数行情 |
| `get_index_intraday` | 获取指数分时数据，默认上证指数 `SH000001` |
| `get_realtime_index_trend` | 查看指定指数的实时走势，如昨日涨停股今日表现 |
| `get_realtime_index_list` | 批量获取多个指数的实时行情 |
| `get_etf_ranking` | 按分页索引获取 ETF 榜单 |
| `get_all_etf_ranking` | 自动翻页汇总 ETF 榜单 |

### 龙虎榜、资讯与人气榜

| 方法 | 用途 |
|---|---|
| `get_longhubang_stock_list` | 分页查询当日或历史龙虎榜上榜股票 |
| `get_longhubang_stock_detail` | 查询指定股票的龙虎榜明细 |
| `get_longhubang_dataframe` | 将龙虎榜上榜股票整理为 DataFrame |
| `get_plate_news` | 按板块代码分页查询最新要闻 |
| `get_plate_news_dataframe` | 汇总多页板块新闻为 DataFrame，默认最多 3 页 |
| `get_ths_hot_rank` | 通过 Selenium 和 Chrome 读取同花顺人气榜，默认前 50 名 |

### 实测注意事项（2026-12-29）

- **查当日情绪**：使用 `get_realtime_market_mood`。历史方法 `get_market_sentiment` 查询 12 月 28 日成功，查询当日和 12 月 27 日时返回 `1020`，原方法将错误显示为全零。可用下方[市场情绪脚本](#市场情绪脚本)校验响应。
- **查实时连板明细**：优先用 `get_realtime_all_boards_stocks`。当次分梯队查询共返回 60 只，`get_market_limit_up_ladder` 的普通梯队只列出 7 只，其 `total_limit_up` 仅统计返回的普通梯队股票。
- **查历史梯队统计**：`get_limit_up_ladder` 查询 12 月 28 日成功，查询当日返回 `1020`。以上结果仅反映本次样本。

## 快速开始

### 安装依赖

```bash
pip install requests pandas urllib3
```

### 基本使用

```python
from kaipanla_crawler import KaipanlaCrawler

# 创建爬虫实例
crawler = KaipanlaCrawler()

# 查询全部实时涨停股票、历史首板、历史五板及以上
live = crawler.get_board_stocks()
first = crawler.get_board_stocks(board_type=1, date="2026-12-02")
high = crawler.get_board_stocks(board_type=5, date="2026-12-02")
for stock in high:
    print(stock['stock_name'], stock['consecutive_days'])

# 1. 获取单日市场数据
data = crawler.get_daily_data("2026-01-16")
print(data)

# 2. 获取日期范围数据
df = crawler.get_daily_data("2026-01-16", "2026-01-10")
print(df)

# 3. 获取百日新高数据
new_high = crawler.get_new_high_data("2026-01-16")
print(f"今日新增新高: {new_high} 只")

# 4. 获取最近一周新高数据
new_high_series = crawler.get_new_high_data("2026-01-16", "2026-01-10")
print(new_high_series)

# 5. 获取板块分时数据
intraday = crawler.get_sector_intraday("801346", "2026-01-16")
print(intraday['data'])

# 6. 获取个股分时数据
stock_intraday = crawler.get_stock_intraday("002498", "2026-01-16")
print(stock_intraday['data'])
print(f"主力净流入: {stock_intraday['total_main_inflow']}")

# 7. 获取实时市场情绪
print(crawler.get_realtime_market_mood(timeout=12))

# 8. 按梯队获取实时涨停股票
boards = crawler.get_realtime_all_boards_stocks(timeout=12)
print(boards['statistics'])

# 9. 获取涨停原因板块
limit_up_data = crawler.get_sector_ranking("2026-01-16", timeout=12)
print(limit_up_data['summary'])
for sector in limit_up_data['sectors']:
    print(f"{sector['sector_name']}: {sector['stock_count']}只涨停")
```

### 市场情绪脚本

在项目根目录运行 [check_market_sentiment.py](check_market_sentiment.py)，或在 IDE 中直接运行。无参数时依次查询当日历史接口和实时接口；任一查询失败，脚本最终退出码为 1。

```bash
python check_market_sentiment.py --live
python check_market_sentiment.py 2026-12-28
python check_market_sentiment.py 2026-12-24 2026-12-25 --live
```

脚本保存完整 JSON：历史结果写入 `data/market_sentiment/YYYY-MM-DD.json`，校验通过后更新同日文件；实时快照写入 `data/realtime_market_mood/YYYY-MM-DD_HHMMSS.json`。校验失败的 JSON 单独存入 `data/errors/` 下的对应目录。

## 详细文档

- [百日新高功能说明](docs/README_NEW_HIGH.md)
- [板块分时功能说明](docs/README_SECTOR_INTRADAY.md)
- [涨停原因板块功能说明](docs/README_LIMIT_UP_SECTORS.md)（旧版方法名，现用 `get_sector_ranking`）

## 项目结构

```
kaipanla_crawler/
├── kaipanla_crawler.py      # 主爬虫模块
├── __init__.py               # 包初始化文件
├── README.md                 # 项目说明文档
├── examples/                 # 示例代码
├── tests/                    # 测试文件
├── docs/                     # 文档
├── data/                     # 数据文件
└── archive/                  # 历史版本
```

## API参考

### KaipanlaCrawler 类

#### get_daily_data(end_date, start_date=None)
获取交易日数据

**参数：**
- `end_date` (str): 结束日期，格式"YYYY-MM-DD"
- `start_date` (str, 可选): 起始日期，格式"YYYY-MM-DD"

**返回：**
- 只传end_date: 返回Series（单日数据）
- 传start_date和end_date: 返回DataFrame（日期范围数据）

#### get_new_high_data(end_date, start_date=None)
获取百日新高数据

**参数：**
- `end_date` (str): 结束日期，格式"YYYY-MM-DD"
- `start_date` (str, 可选): 起始日期，格式"YYYY-MM-DD"

**返回：**
- 只传end_date: 返回单日值（int）
- 传start_date和end_date: 返回Series（日期范围数据）

**示例：**
```python
# 单日数据
count = crawler.get_new_high_data("2026-01-16")
print(f"今日新增: {count} 只")

# 日期范围数据
series = crawler.get_new_high_data("2026-01-16", "2026-01-10")
print(series)
print(f"平均: {series.mean():.1f}")
```

#### get_sector_intraday(sector_code, date=None)
获取板块分时数据

**参数：**
- `sector_code` (str): 板块代码，如 "801346"
- `date` (str, 可选): 日期，格式"YYYY-MM-DD"，默认当前日期

**返回：**
- dict: 包含分时数据
  - `date`: 日期
  - `sector_code`: 板块代码
  - `open`: 开盘价
  - `close`: 收盘价
  - `high`: 最高价
  - `low`: 最低价
  - `preclose`: 昨收价
  - `data`: DataFrame（分时数据）
    - `time`: 时间
    - `price`: 价格
    - `volume`: 成交量
    - `turnover`: 成交额
    - `trend`: 涨跌标志 (0=跌, 1=涨, 2=平)

**示例：**
```python
# 获取板块分时数据
data = crawler.get_sector_intraday("801346", "2026-01-16")
print(f"开盘: {data['open']}, 收盘: {data['close']}")
print(data['data'])  # 分时DataFrame

# 数据分析
df = data['data']
print(f"总成交量: {df['volume'].sum()}")
print(f"平均价格: {df['price'].mean()}")
```

#### get_sector_ranking(date=None, index=0, timeout=None)
获取涨停原因板块数据

**参数：**
- `date` (str, 可选): 日期，默认当前日期
- `index` (int): 分页索引
- `timeout` (秒): 默认 `None`，建议显式指定

**返回：** dict，包含summary和sectors

## 示例

`examples/` 和 `tests/` 中部分脚本仍调用旧方法。当前类未定义 `get_abnormal_stocks`、`get_sentiment_indicator` 和 `get_limit_up_sectors`，请以[项目主要功能清单](#项目主要功能清单)为准。

## 测试

```bash
# 运行所有测试
python -m pytest tests/

# 运行特定测试
python check_market_sentiment.py --live
```

## 注意事项

1. 请合理控制请求频率，避免对服务器造成压力
2. 数据仅供学习研究使用
3. 建议在交易日收盘后获取数据，数据更完整

## 更新日志

### v1.2.0 (2026-01-19)
- ✅ 新增百日新高数据功能 (`get_new_high_data`)
- ✅ 支持单日和日期范围查询
- ✅ 返回Series格式便于数据分析

### v1.1.0 (2026-01-19)
- ✅ 新增涨停原因板块功能 (`get_limit_up_sectors`)
- ✅ 修复字段映射错误
- ✅ 优化代码结构
- ✅ 完善文档

### v1.0.0
- 初始版本
- 基础市场数据获取功能

## 许可证

MIT License

## 贡献

欢迎提交Issue和Pull Request！
