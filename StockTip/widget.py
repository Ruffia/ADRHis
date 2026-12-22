# -*- coding: utf-8 -*-
"""StockTip 主窗口：背离结果 + 市场温度 + 涨停/跌停 + Delta 策略 + 实时资金流。"""

import re
import sys
import time
from datetime import date as _date
from pathlib import Path

from PySide6.QtCore import (
    Qt, QObject, QDate, QDateTime, QEvent, QMargins, QTimer,
)
from PySide6.QtGui import (
    QBrush, QColor, QCursor, QPalette, QPainter, QShortcut, QKeySequence,
    QStandardItem, QStandardItemModel,
)
from PySide6.QtSql import QSqlDatabase, QSqlQuery, QSqlQueryModel
from PySide6.QtWidgets import (
    QApplication, QWidget, QCheckBox, QComboBox, QDialog, QDialogButtonBox,
    QHBoxLayout, QInputDialog, QLabel, QLineEdit, QMenu, QMessageBox,
    QHeaderView, QAbstractItemView, QPushButton, QSplitter, QTableView,
    QTableWidget, QTableWidgetItem, QTabWidget, QTextEdit, QToolTip,
    QVBoxLayout, QStyledItemDelegate, QStyle, QSizePolicy, QLayout,
)
from PySide6.QtCharts import (
    QBarCategoryAxis, QBarSeries, QBarSet, QChart, QChartView,
    QStackedBarSeries, QValueAxis,
)

from ui_form import Ui_m_MainUI

# ----------------------------- 配置 -----------------------------
DB_PATH = Path(r"U:\Grab\Tip.db")
WRITE_CONNECTION = "stocktip_write"

READ_OPTIONS = "QSQLITE_OPEN_READONLY;QSQLITE_BUSY_TIMEOUT=15000"
WRITE_OPTIONS = "QSQLITE_BUSY_TIMEOUT=15000"

MONEY_COL = "主力净流入"
FLOW_IN_COL = "主力资金流入"
RISE_COL = "涨跌幅"
RISE_COL_SHORT = "涨幅"
CODE_COL_TITLE = "股票代码"
NAME_COL_TITLE = "名称"
ROW_NO_TITLE = "行号"
DETAIL_DAYS = 30

FLOW_LIGHT = 500.0
FLOW_MEDIUM = 1000.0
FLOW_STRONG = 2000.0

CHART_TABLE = "IndividualFundFlow_DC"
RATIO_DAYS = 40
LIMIT_DAYS = 30
RATIO_Y_STEP = 10.0
LIMIT_Y_MAX = 260.0
LIMIT_Y_STEP = 20.0
MARKET_TAB_TITLE = "Market Temperature"
FOCUS_TAB_TITLE = "Focus Stock"

# RealTime 页签
REALTIME_TAB_TITLE = "RealTime"
REALTIME_TAB_OBJECT = "m_tabRealTime"
REALTIME_VIEW_NAME = "m_tableViewIndividualRealTimeFundFlow"   # 旧控件名，兼容用
REALTIME_FOCUS_VIEW_NAME = "m_tableViewRealTimeFundFlow_FocusStock"
REALTIME_VIP_VIEW_NAME = "m_tableViewRealTimeFundFlow_VIP"
VIP_TABLE = "VIP"
REALTIME_BTN_NAME = "m_btnRefresh"
REALTIME_TABLE = "IndividuaRealTimeFundFlow_MainForce"
REALTIME_CODE_TITLE = "股票代码"
REALTIME_NAME_TITLE = "股票名称"
REALTIME_SOURCE_COL = "Source"            # 数据来源：FocusStock / Drop2LimitFocusStock …
REALTIME_SOURCE_TITLE = "来源"
REALTIME_SOURCE_SEP = "，"                # 多张来源表拼接/解析用（全角逗号）
REALTIME_PRICE_COL = "Price"              # 实时价格列（由抓取程序写入）
REALTIME_PRICE_TITLE = "价格"
REALTIME_RISE_COL = "Rise"                # 实时涨幅列（由抓取程序写入，单位 %）
REALTIME_RISE_TITLE = "涨幅(%)"
REALTIME_CONCERN_COL = "Concern"          # 关注标记：0=不关注，1=关注（持久化到库）
REALTIME_DATE_LABEL_NAME = "m_lblRealtimeDate"
FOCUS_DATE_TITLE = "关注日期"               # 实时 Focus 页新增的 FocusDate 列
FOCUS_DATE_TABLES = ("FocusStock", "Rise2LimitFocusStock",
                     "Drop2LimitFocusStock", "DeltaFocusStock",
                     "WeekRiseFocusStock")
MV_COL = "MV"                              # 资金流表新增的市值列（亿元）
MV_TITLE = "MV(亿元)"
TIME_COL_RE = re.compile(r"^T\d{4}$")     # T0945 / T1000 / T1015 ...

# Week Rise 页签（连续周/月上涨 + 近 5 日净流入）
WEEK_RISE_TAB_TITLE = "Week Rise"
WEEK_RISE_TAB_OBJECT = "m_tabWeekRiseStock"
WEEK_RISE_VIEW_NAME = "m_tableViewWeekRiseStock"
WEEK_RISE_FLOW_VIEW_NAME = "m_tableViewWeekRiseStockFundFlow"
WEEK_RISE_FOCUS_TABLE = "WeekRiseFocusStock"
WEEK_RISE_FOCUS_VIEW_NAME = "m_tableViewWeekRiseFocusStock"
WEEK_RISE_FOCUS_FLOW_VIEW_NAME = "m_tableViewWeekRiseFocusStockFundFlow"
WEEK_RISE_KEY = "WeekRise"                # Settings.WeekRise：连续上涨周数
WEEK_RISE_DEFAULT = 2
MONTH_RISE_KEY = "MonthRise"              # Settings.MonthRise：连续上涨月数
MONTH_RISE_DEFAULT = 1
NET_INFLOW_KEY = "NetInflow"              # Settings.NetInflow：近 5 日净流入下限（万元）
NET_INFLOW_DEFAULT = 2000.0
NET_INFLOW_DAYS = 5
WEEK_RISE_MAX_WEEKS = 12                  # 最多展示 12 周
WEEK_RISE_MAX_MONTHS = 12                 # 最多校验 12 个月

# IndividualFundFlow（外层页签 + 四个子页签）
FLOW_TAB_TITLE = "IndividualFundFlow"
FLOW_TAB_OBJECT = "m_tabIndividualFundFlow"
FLOW_INNER_OBJECT = "m_tabWidgetIndividualFundFlow"

FLOW_DC_PAGE = "m_tabIndividualFundFlow_DC"
FLOW_DC_TITLE = "IndividualFundFlow_DC"
FLOW_DC_VIEW = "m_tableViewIndividualFundFlow_DC"

FLOW_XQ_PAGE = "m_tabIndividualFundFlow_XQ"
FLOW_XQ_TITLE = "IndividualFundFlow_XQ"
FLOW_XQ_VIEW = "m_tableViewIndividualFundFlow_XQ"

FLOW_THS_PAGE = "m_tabIndividualFundFlow_THS"
FLOW_THS_TITLE = "IndividualFundFlow_THS"
FLOW_THS_VIEW = "m_tableViewIndividualFundFlow_THS"

# Focus Stock（IndividualFundFlow 的第四个子页签）
FOCUS_SUB_PAGE = "m_tabFocusStockDeviate"
FOCUS_VIEW_NAME = "m_tableViewFocusStockDeviate"
FOCUS_FLOW_VIEW_NAME = "m_tableViewFocusStockDeviateFundFlow"
FOCUS_COMMENT_VIEW_NAME = "m_tableViewFocusStockDeviateComment"   # 旧控件名，兼容用
LEGACY_FOCUS_TAB_OBJECT = "m_tabFocusStock"
REMOVE_EMPTY_FOCUS_TAB = True

LIMIT_TAB_UP = "Rise 2 Limit"
LIMIT_TAB_DOWN = "Drop 2 Limit"
LIMIT_RECENT_SUB_TITLE = "Recent Days"
LIMIT_SHOW_DAYS = 5
LIMIT_PRICE_MAX = 45.0

# Rise2Limit Recent Days：左表（可选新控件名）+ 右侧资金流
RISE_RECENT_VIEW_NAME = "m_tableViewRise2LimitRecentDays"
RISE_RECENT_FLOW_VIEW_NAME = "m_tableViewRise2LimitRecentDaysStockFundFlow"
RISE_RECENT_FLOW_DAYS = 40

# Rise2Limit Characterization Study（特征研究）
RISE_STUDY_PAGE_NAME = "m_tabRise2LimitCharacterizationStudy"
RISE_STUDY_VIEW_NAME = "m_tableViewRise2LimitStudy"
RISE_STUDY_FLOW_VIEW_NAME = "m_tableViewRise2LimitStudyStockFundFlow"
RISE_STUDY_TITLE = "Characterization Study"
RISE_STUDY_DAYS_KEY = "Rise2LimitStudyDays"
RISE_STUDY_DAYS_DEFAULT = 30
RISE_STUDY_DAYS_MIN = 1
RISE_STUDY_DAYS_MAX = 250

# Rise2Limit Inspect（最近 4 个交易日仅出现一次涨停）
RISE_INSPECT_PAGE_NAME = "m_tabRise2LimitInspect"
RISE_INSPECT_VIEW_NAME = "m_tableViewRise2LimitInspect"
RISE_INSPECT_FLOW_VIEW_NAME = "m_tableViewRise2LimitInspectStockFundFlow"
RISE_INSPECT_TITLE = "Rise2Limit Inspect"
RISE_INSPECT_DAYS = 4
RISE_INSPECT_FLOW_PERCENT_KEY = "Rise2LimitInspectFundFlowPercent"
RISE_INSPECT_FLOW_PERCENT_DEFAULT = 100.0

# Drop 2 Limit 的天数从 Settings 读取
LIMIT_DAYS_KEY = "Drop2LimitDays"
LIMIT_DAYS_DEFAULT = 5
LIMIT_DAYS_MIN = 1
LIMIT_DAYS_MAX = 60

RANK_DAYS = 20
RANK_MIN_COUNT = 2
RANK_PRICE_MAX = 50.0
RANK_FLOW_DAYS = 40
RANK_VIEW_NAME = "m_tableViewRise2LimitRanking"
RANK_FLOW_VIEW_NAME = "m_tableViewRise2LimitRankingStockFundFlow"

# Rise2Limit 关注名单（第三个子页签）
RISE_LIMIT_INNER_OBJECT = "m_tabWidgetRise2LimitRecentDays"
RISE_FOCUS_TABLE = "Rise2LimitFocusStock"
RISE_FOCUS_PAGE_NAME = "m_tabRise2LimitFocusStock"
RISE_FOCUS_SUB_TITLE = "Rise2Limit Focus Stock"
RISE_FOCUS_VIEW_NAME = "m_tableViewRise2LimitFocusStock"
RISE_FOCUS_FLOW_VIEW_NAME = "m_tableViewRise2LimitFocusStockFundFlow"
RISE_FOCUS_DAYS = 45

# Drop2Limit 关注名单（第二个子页签）
DROP_FOCUS_TABLE = "Drop2LimitFocusStock"
DROP_FOCUS_PAGE_NAME = "m_tabDrop2LimitFocusStock"
DROP_FOCUS_SUB_TITLE = "Drop2Limit Focus Stock"
DROP_FOCUS_VIEW_NAME = "m_tableViewDrop2LimitFocusStock"
DROP_FOCUS_FLOW_VIEW_NAME = "m_tableViewDrop2LimitFocusStockFundFlow"
DROP_FOCUS_DAYS = 40

# Delta 策略
DELTA_TAB_TITLE = "Delta Strategy"
DELTA_TAB_OBJECT = "m_tabDeltaStrategyMain"
DELTA_INNER_OBJECT = "m_tabWidgetDeltaStrategy"
DELTA_SUB_TITLE = "Delta"
DELTA_VIEW_NAME = "m_tableViewDeltaStock"
DELTA_FLOW_VIEW_NAME = "m_tableViewDeltaStockFundFlow"
DELTA_AVG_DAYS = 20
DELTA_PERCENT_KEY = "DeltaPercent"
DELTA_PERCENT_DEFAULT = 10.0
DELTA_PRICE_MAX = 40.0
DELTA_SMALL_FLOW = 1000.0
DELTA_SMALL_MAX_DAYS = 6
DELTA_WINDOW_DAYS = 20
DELTA_FLOW_DAYS = 40
DELTA_LIMIT_DAYS = 40
DELTA_UP_RISE = 9.8
DELTA_DOWN_RISE = -9.8

# Delta 关注名单（第二个子页签）
DELTA_FOCUS_TABLE = "DeltaFocusStock"
DELTA_FOCUS_SUB_TITLE = "Delta Stock Focus"
DELTA_FOCUS_VIEW_NAME = "m_tableViewDeltaStockFocus"
DELTA_FOCUS_FLOW_VIEW_NAME = "m_tableViewDeltaFocusStockFundFlow"
DELTA_FOCUS_DAYS = 40

SETTINGS_TABLE = "Settings"

DC_TABLE = "IndividualFundFlow_DC"
XQ_TABLE = "IndividualFundFlow_XQ"
THS_TABLE = "IndividualFundFlow_THS"

RATIO_BUCKETS = [
    ("< 10%",     lambda v: v < 10.0,                    "#1B5E20"),
    ("10 ~ 30%",  lambda v: 10.0 <= v < 30.0,            "#2E7D32"),
    ("30 ~ 45%",  lambda v: 30.0 <= v < 45.0,            "#A5D6A7"),
    ("45 ~ 55%",  lambda v: 45.0 <= v < 55.0,            "#EF9A9A"),
    ("55 ~ 65%",  lambda v: 55.0 <= v < 65.0,            "#E53935"),
    (">= 65%",    lambda v: v >= 65.0,                   "#B71C1C"),
]

ALLOWED_TABLES = (DC_TABLE, XQ_TABLE, THS_TABLE)

CODE_NORM = (
    "replace(replace(replace(replace(upper(CAST({col} AS TEXT)), '.', ''), 'SZ', ''), 'SH', ''), 'BJ', '')"
)


def _norm(col: str) -> str:
    return CODE_NORM.format(col=col)


FUND_FLOW_SQL_TEMPLATE = r"""
WITH cal AS (
    SELECT "TradeDate", ROW_NUMBER() OVER (ORDER BY "TradeDate") AS dno
    FROM (SELECT DISTINCT "TradeDate" FROM "{table}")
),
seqd AS (
    SELECT
        f."TradeDate", f."StockCode", f."StockName", f."Price", f."Rise",
        f."FundFlow_MainForce", f."MV",{inspect_col}
        c.dno AS mkt_dno,
        ROW_NUMBER() OVER (PARTITION BY f."StockCode" ORDER BY f."TradeDate") AS seq
    FROM "{table}" f
    JOIN cal c ON c."TradeDate" = f."TradeDate"
),
tagged AS (
    SELECT
        *,
        MAX(CASE WHEN "Rise" >= 9.8 THEN seq END)
            OVER (PARTITION BY "StockCode") AS lu_seq,
        MAX(CASE WHEN "Rise" >= 9.8 THEN mkt_dno END)
            OVER (PARTITION BY "StockCode") AS lu_mkt_dno,
        MAX(CASE WHEN "Rise" >= 9.8 THEN "TradeDate" END)
            OVER (PARTITION BY "StockCode") AS lu_date
    FROM seqd
),
hits AS (
    SELECT * FROM tagged
    WHERE lu_seq IS NOT NULL
      AND seq > lu_seq
      AND seq - lu_seq <= 10
      AND "Rise" < 0
      AND "FundFlow_MainForce" > 0
      AND lu_mkt_dno >= (SELECT MAX(dno) FROM cal) - 10
)
SELECT
    ROW_NUMBER() OVER (ORDER BY "StockCode", "TradeDate") AS "行号",
    "StockCode"          AS "股票代码",
    "StockName"          AS "名称",
    "MV"                 AS "MV(亿元)",
    lu_date              AS "最近涨停日",
    "TradeDate"          AS "背离日",
    seq - lu_seq         AS "涨停后第几天",
    "Rise"               AS "涨跌幅(%)",
    "Price"              AS "最新价",
    "FundFlow_MainForce" AS "主力净流入(万元)",
    COUNT(*) OVER (PARTITION BY "StockCode") AS "该股背离次数"
FROM hits
WHERE Price < 40.0{inspect_filter}
ORDER BY "StockCode", "TradeDate";
"""

DETAIL_SQL = {
    DC_TABLE: """
        SELECT
            "TradeDate"                AS "交易日",
            "StockCode"                AS "股票代码",
            "StockName"                AS "名称",
            "MV"                       AS "MV(亿元)",
            "Price"                    AS "收盘价",
            "Rise"                     AS "涨跌幅(%)",
            "FundFlow_MainForce"       AS "主力净流入(万元)",
            "FundFlow_SuperLargeOrder" AS "超大单净流入(万元)",
            "FundFlow_LargeOrder"      AS "大单净流入(万元)",
            "FundFlow_MediumOrder"     AS "中单净流入(万元)",
            "FundFlow_SmallOrder"      AS "小单净流入(万元)"
        FROM "IndividualFundFlow_DC"
        WHERE {code_norm} = {code}
        ORDER BY "TradeDate" DESC
        LIMIT {limit};
    """,
    XQ_TABLE: """
        SELECT
            "TradeDate"          AS "交易日",
            "StockCode"          AS "股票代码",
            "StockName"          AS "名称",
            "MV"                 AS "MV(亿元)",
            "Price"              AS "收盘价",
            "Rise"               AS "涨跌幅(%)",
            "FundFlow_MainForce" AS "主力净流入(万元)"
        FROM "IndividualFundFlow_XQ"
        WHERE {code_norm} = {code}
        ORDER BY "TradeDate" DESC
        LIMIT {limit};
    """,
    THS_TABLE: """
        SELECT
            "TradeDate"          AS "交易日",
            "StockCode"          AS "股票代码",
            "StockName"          AS "名称",
            "MV"                 AS "MV(亿元)",
            "Price"              AS "收盘价",
            "Rise"               AS "涨跌幅(%)",
            "FundFlow_MainForce" AS "主力净流入(万元)"
        FROM "IndividualFundFlow_THS"
        WHERE {code_norm} = {code}
        ORDER BY "TradeDate" DESC
        LIMIT {limit};
    """,
}

INSERT_FOCUS_SQL = """
INSERT OR IGNORE INTO "FocusStock"
    ("FocusDate", "StockCode", "StockName", "FocusType")
VALUES (?, ?, ?, 0);
"""

DELETE_FOCUS_SQL = """DELETE FROM "FocusStock" WHERE rowid = ?;"""

UPDATE_FOCUS_TYPE_SQL = """UPDATE "FocusStock" SET "FocusType" = ? WHERE rowid = ?;"""

INSERT_DELTA_FOCUS_SQL = """
INSERT OR IGNORE INTO "DeltaFocusStock" ("FocusDate", "StockCode", "StockName")
VALUES (?, ?, ?);
"""

DELETE_DELTA_FOCUS_SQL = """DELETE FROM "DeltaFocusStock" WHERE rowid = ?;"""

INSERT_RISE_FOCUS_SQL = """
INSERT OR IGNORE INTO "Rise2LimitFocusStock" ("FocusDate", "StockCode", "StockName")
VALUES (?, ?, ?);
"""

DELETE_RISE_FOCUS_SQL = """DELETE FROM "Rise2LimitFocusStock" WHERE rowid = ?;"""

INSERT_DROP_FOCUS_SQL = """
INSERT OR IGNORE INTO "Drop2LimitFocusStock" ("FocusDate", "StockCode", "StockName")
VALUES (?, ?, ?);
"""

DELETE_DROP_FOCUS_SQL = """DELETE FROM "Drop2LimitFocusStock" WHERE rowid = ?;"""

INSERT_WEEK_RISE_FOCUS_SQL = """
INSERT OR IGNORE INTO "WeekRiseFocusStock" ("FocusDate", "StockCode", "StockName")
VALUES (?, ?, ?);
"""

DELETE_WEEK_RISE_FOCUS_SQL = """DELETE FROM "WeekRiseFocusStock" WHERE rowid = ?;"""

INSERT_COMMENT_SQL = """
INSERT INTO "FocusStockComment" ("CommentDate", "StockCode", "StockName", "Comment")
VALUES (?, ?, ?, ?);
"""

UPDATE_COMMENT_SQL = """UPDATE "FocusStockComment" SET "Comment" = ? WHERE rowid = ?;"""

STOCK_ROWS_SQL = """
SELECT "TradeDate", "StockCode", "StockName", "Price", "Rise", "FundFlow_MainForce", "MV"
FROM "{table}"
WHERE "StockCode" {op} ?
ORDER BY "TradeDate";
"""

RANK_SQL = """
SELECT "StockCode"      AS "StockCode",
       MAX("StockName") AS "StockName",
       (SELECT m."MV"
          FROM "IndividualFundFlow_DC" m
         WHERE m."StockCode" = f."StockCode"
           AND m."MV" IS NOT NULL
         ORDER BY m."TradeDate" DESC
         LIMIT 1)       AS "MV",
       COUNT(*)         AS "LimitCount",
       MAX("TradeDate") AS "LastDate"
FROM "IndividualFundFlow_DC" f
WHERE "TradeDate" >= ? AND "Rise" >= 9.8 AND "Price" <= ?
GROUP BY "StockCode"
HAVING COUNT(*) >= ?
ORDER BY "LimitCount" DESC, "LastDate" DESC;
"""

# Delta 策略：
#   1) 当日主力净流入 != 0
#   2) 当日 |净流入| < 前 DELTA_AVG_DAYS 日均值 × 比例（Settings.DeltaPercent / 100）
#   3) 命中当日股价 < DELTA_PRICE_MAX
#   4) 前 DELTA_AVG_DAYS 日内 |净流入| < DELTA_SMALL_FLOW 的天数 <= DELTA_SMALL_MAX_DAYS
#   5) 最近 DELTA_LIMIT_DAYS 个交易日内出现过涨停或跌停
DELTA_SQL = """
WITH base AS (
    SELECT "TradeDate", "StockCode", "StockName", "Price", "FundFlow_MainForce",
           "MV", ABS("FundFlow_MainForce") AS a
    FROM "IndividualFundFlow_DC"
    WHERE "TradeDate" >= ?
      AND "FundFlow_MainForce" IS NOT NULL
      AND "FundFlow_MainForce" <> 0
),
win AS (
    SELECT *,
           AVG(a) OVER (
               PARTITION BY "StockCode" ORDER BY "TradeDate"
               ROWS BETWEEN ? PRECEDING AND 1 PRECEDING
           ) AS avg_prev,
           COUNT(*) OVER (
               PARTITION BY "StockCode" ORDER BY "TradeDate"
               ROWS BETWEEN ? PRECEDING AND 1 PRECEDING
           ) AS n_prev,
           SUM(CASE WHEN a < ? THEN 1 ELSE 0 END) OVER (
               PARTITION BY "StockCode" ORDER BY "TradeDate"
               ROWS BETWEEN ? PRECEDING AND 1 PRECEDING
           ) AS small_cnt
    FROM base
),
lim AS (
    SELECT DISTINCT "StockCode"
    FROM "IndividualFundFlow_DC"
    WHERE "TradeDate" >= ?
      AND ("Rise" >= 9.8 OR "Rise" <= -9.8)
)
SELECT "TradeDate"          AS "TradeDate",
       "StockCode"          AS "StockCode",
       "StockName"          AS "StockName",
       "Price"              AS "Price",
       "FundFlow_MainForce" AS "Flow",
       avg_prev             AS "AvgPrev",
       "MV"                 AS "MV"
FROM win
WHERE n_prev = ?
  AND avg_prev > 0
  AND a < ? * avg_prev
  AND "Price" < ?
  AND small_cnt <= ?
  AND "TradeDate" >= ?
  AND "StockCode" IN (SELECT "StockCode" FROM lim)
ORDER BY "TradeDate" DESC, a ASC
LIMIT 2000;
"""

RATIO_SQL_TEMPLATE = """
SELECT
    "TradeDate",
    SUM(CASE WHEN "Rise" >= 0.0 THEN 1 ELSE 0 END) * 100.0 / COUNT(*) AS ratio
FROM "{table}"
GROUP BY "TradeDate"
ORDER BY "TradeDate" DESC
LIMIT {limit};
"""

LIMIT_SQL_TEMPLATE = """
SELECT
    "TradeDate",
    SUM(CASE WHEN "Rise" > 9.8  THEN 1 ELSE 0 END) AS up_cnt,
    SUM(CASE WHEN "Rise" < -9.8 THEN 1 ELSE 0 END) AS down_cnt
FROM "{table}"
GROUP BY "TradeDate"
ORDER BY "TradeDate" DESC
LIMIT {limit};
"""

# ------------------------- Ctrl+F 查找历史 -------------------------
FIND_HISTORY_TABLE = "FindHistory"
FIND_HISTORY_MAX = 30

CREATE_FIND_HISTORY_SQL = """
CREATE TABLE IF NOT EXISTS "FindHistory" (
    "StockCode"    TEXT    NOT NULL,
    "StockName"    TEXT,
    "LastSearchAt" TEXT    NOT NULL,
    "SearchCount"  INTEGER NOT NULL DEFAULT 1,
    PRIMARY KEY ("StockCode")
);
"""

FIND_HISTORY_LOAD_SQL = """
SELECT "StockCode", "StockName", "SearchCount", "LastSearchAt"
FROM "FindHistory"
ORDER BY "LastSearchAt" DESC
LIMIT ?;
"""

FIND_HISTORY_FIND_SQL = (
    'SELECT rowid FROM "FindHistory" WHERE '
    + CODE_NORM.format(col='"StockCode"') + ' = ? LIMIT 1;'
)

FIND_HISTORY_UPDATE_SQL = """
UPDATE "FindHistory"
SET "LastSearchAt" = ?,
    "SearchCount"  = COALESCE("SearchCount", 0) + 1,
    "StockName"    = CASE WHEN ? <> '' THEN ? ELSE "StockName" END,
    "StockCode"    = ?
WHERE rowid = ?;
"""

FIND_HISTORY_INSERT_SQL = """
INSERT OR REPLACE INTO "FindHistory"
    ("StockCode", "StockName", "LastSearchAt", "SearchCount")
VALUES (?, ?, ?, 1);
"""

FIND_HISTORY_CLEAR_SQL = """DELETE FROM "FindHistory";"""


# ------------------------- 工具 -------------------------
def _sql_quote(value) -> str:
    return "'" + str(value).replace("'", "''") + "'"


def _code_core(code) -> str:
    return "".join(ch for ch in str(code).upper() if ch.isdigit())


def _is_bj_code(code) -> bool:
    """是否北交所股票：代码含 .BJ / BJ 标识，或数字部分以 4 / 8 / 92 开头。"""
    text = str(code or "").strip().upper()
    if not text:
        return False
    if text.endswith(".BJ") or text.startswith("BJ"):
        return True
    core = _code_core(text)
    return core.startswith(("4", "8", "92"))


def _code_candidates(code) -> list[str]:
    raw = str(code).strip()
    digits = _code_core(raw)
    upper = raw.upper()

    cands = [raw]
    if digits:
        cands.append(digits)
    for mk in ("SZ", "SH", "BJ"):
        if upper.startswith(mk) and digits:
            cands.append(f"{digits}.{mk}")
        if upper.endswith(mk) and digits:
            cands.append(f"{mk}{digits}")

    seen, out = set(), []
    for cand in cands:
        if cand and cand not in seen:
            seen.add(cand)
            out.append(cand)
    return out


def _is_locked_error(text: str) -> bool:
    t = (text or "").lower()
    return "locked" in t or "busy" in t


def _query_rows(db: QSqlDatabase, sql: str) -> list[list]:
    query = QSqlQuery(db)
    query.setForwardOnly(True)
    rows: list[list] = []
    try:
        if not query.exec(sql):
            err = query.lastError()
            raise RuntimeError(f"{err.text()}\nSQL: {' '.join(sql.split())}")
        col_count = query.record().count()
        while query.next():
            rows.append([query.value(i) for i in range(col_count)])
    finally:
        query.finish()
    return rows


def _query_bound(db: QSqlDatabase, sql: str, params: list) -> list[list]:
    query = QSqlQuery(db)
    query.setForwardOnly(True)
    rows: list[list] = []
    try:
        query.prepare(sql)
        for value in params:
            query.addBindValue(value)
        if not query.exec():
            raise RuntimeError(query.lastError().text())
        col_count = query.record().count()
        while query.next():
            rows.append([query.value(i) for i in range(col_count)])
    finally:
        query.finish()
    return rows


def _table_columns(db: QSqlDatabase, table: str) -> list[str]:
    """用 PRAGMA 读取表的列名，避免依赖硬编码。"""
    if db is None or not db.isOpen():
        return []
    try:
        rows = _query_rows(db, 'PRAGMA table_info("%s")' % table)
    except Exception:
        return []
    return [str(r[1]) for r in rows if r and r[1] is not None]


def _inspect_realtime_table(db: QSqlDatabase):
    """探测实时表的日期列 / 代码列 / 名称列 / 来源列（Source） / 全部 T#### 时间列。"""
    cols = _table_columns(db, REALTIME_TABLE)
    if not cols:
        return None

    times = sorted(c for c in cols if TIME_COL_RE.match(c))

    def pick(*candidates):
        lower = {c.lower(): c for c in cols}
        for name in candidates:
            if name.lower() in lower:
                return lower[name.lower()]
        return None

    date_col = pick("TradeDate") or next(
        (c for c in cols if "date" in c.lower()), None)
    code_col = pick("StockCode", "Code") or next(
        (c for c in cols if c not in times and c != date_col), None)
    name_col = pick("StockName", "Name")
    source_col = pick(REALTIME_SOURCE_COL, "SourceType", "From") or next(
        (c for c in cols if "source" in c.lower()), None)
    price_col = pick(REALTIME_PRICE_COL, "LastPrice", "CurrentPrice") or next(
        (c for c in cols if c.lower() in ("price", "lastprice", "currentprice")), None)
    rise_col = pick(REALTIME_RISE_COL, "PctChange", "ChangePercent", "RisePct") or next(
        (c for c in cols
         if c.lower() in ("rise", "pctchange", "changepercent", "risepct")), None)
    concern_col = pick(REALTIME_CONCERN_COL, "Marked", "IsConcern") or next(
        (c for c in cols if c.lower() in ("concern", "marked", "isconcern")), None)
    mv_col = pick(MV_COL, "MarketValue", "MarketCap") or next(
        (c for c in cols if c.lower() in ("mv", "marketvalue", "marketcap")), None)

    if name_col is None:
        rest = [c for c in cols
                if c not in times
                and c not in (date_col, code_col, source_col, price_col,
                              rise_col, concern_col, mv_col)]
        name_col = rest[0] if rest else None

    return {
        "date": date_col,
        "code": code_col,
        "name": name_col,
        "source": source_col,
        "price": price_col,
        "rise": rise_col,
        "concern": concern_col,
        "mv": mv_col,
        "times": times,
        "all": cols,
    }


def _first_observed_index(rows_values: list[list], min_ratio: float = 0.5) -> int:
    """找出“最早有数据的时点”下标。

    规则：
      1) 优先取第一个非空行数 >= max(1, ceil(总行数 × min_ratio)) 的列；
      2) 若没有任何列达到该比例，退回第一个“至少有一行有值”的列；
      3) 全空时返回 0。
    """
    total = len(rows_values)
    if total == 0:
        return 0

    width = max((len(v) for v in rows_values), default=0)
    need = max(1, int(total * min_ratio + 0.999))

    for i in range(width):
        filled = sum(1 for v in rows_values if i < len(v) and v[i] is not None)
        if filled >= need:
            return i

    for i in range(width):
        if any(i < len(v) and v[i] is not None for v in rows_values):
            return i

    return 0


def _read_setting(db: QSqlDatabase, key: str):
    """从 Settings 读取一项（第 1 列 = 名，第 2 列 = 值）。"""
    if db is None or not db.isOpen():
        return None

    try:
        rows = _query_rows(db, 'SELECT * FROM "%s"' % SETTINGS_TABLE)
    except Exception:
        return None

    wanted = str(key).strip().lower()
    for row in rows:
        cells = ["" if c is None else str(c).strip() for c in row]
        if len(cells) >= 2 and cells[0].lower() == wanted:
            return cells[1]
    return None


def _read_setting_float(db: QSqlDatabase, key: str, default: float) -> float:
    raw = _read_setting(db, key)
    try:
        value = float(raw) if raw is not None else float(default)
    except (TypeError, ValueError):
        value = float(default)
    return value


def load_delta_percent(db: QSqlDatabase) -> float:
    percent = _read_setting_float(db, DELTA_PERCENT_KEY, DELTA_PERCENT_DEFAULT)
    if percent <= 0:
        percent = DELTA_PERCENT_DEFAULT
    return percent


def load_delta_ratio(db: QSqlDatabase) -> float:
    return load_delta_percent(db) / 100.0


def load_limit_days(db: QSqlDatabase, key: str = LIMIT_DAYS_KEY,
                    default: int = LIMIT_DAYS_DEFAULT) -> int:
    raw = _read_setting(db, key)
    try:
        days = int(round(float(raw))) if raw is not None else int(default)
    except (TypeError, ValueError):
        days = int(default)

    return max(int(LIMIT_DAYS_MIN), min(days, int(LIMIT_DAYS_MAX)))


def _load_stock_rows(db: QSqlDatabase, table: str, code: str) -> list[list]:
    for cand in _code_candidates(code):
        rows = _query_bound(db, STOCK_ROWS_SQL.format(table=table, op="="), [cand])
        if rows:
            return rows

    digits = _code_core(code)
    if digits:
        return _query_bound(db, STOCK_ROWS_SQL.format(table=table, op="LIKE"),
                            [f"%{digits}%"])
    return []


def _load_flow_sources(db: QSqlDatabase, code: str) -> dict[str, list[list]]:
    """一次取回 DC / XQ / THS 三张表中该股票的全部行；缺表时该项为空。"""
    out: dict[str, list[list]] = {}
    for table in (DC_TABLE, XQ_TABLE, THS_TABLE):
        try:
            out[table] = _load_stock_rows(db, table, code)
        except Exception:
            out[table] = []
    return out


def _merge_flows(rows_by_table: dict[str, list[list]], code: str):
    """把 DC / XQ / THS 三源按交易日合并。"""
    maps = {}
    for table in (DC_TABLE, XQ_TABLE, THS_TABLE):
        maps[table] = {
            str(r[0])[:10]: r
            for r in rows_by_table.get(table, [])
            if r and r[0] is not None
        }

    dates = sorted({d for m in maps.values() for d in m}, reverse=True)
    merged = []
    matched = 0

    for date in dates:
        dc_row = maps[DC_TABLE].get(date)
        xq_row = maps[XQ_TABLE].get(date)
        ths_row = maps[THS_TABLE].get(date)

        if dc_row is not None and xq_row is not None:
            matched += 1

        base = dc_row or xq_row or ths_row
        price = base[3] if base else None
        rise = base[4] if base else None
        mv = None
        for row in (dc_row, xq_row, ths_row):
            if row is not None and len(row) > 6 and row[6] is not None:
                mv = row[6]
                break

        merged.append((
            date,
            base[1] if base else code,
            base[2] if base else "",
            price,
            rise,
            xq_row[5] if xq_row else None,
            dc_row[5] if dc_row else None,
            ths_row[5] if ths_row else None,
            mv,
        ))

    counts = {
        "XQ": len(maps[XQ_TABLE]),
        "DC": len(maps[DC_TABLE]),
        "THS": len(maps[THS_TABLE]),
    }
    return merged, counts, matched


def _mv_map_for_date(db: QSqlDatabase, trade_date: str) -> dict[str, float]:
    """指定交易日各股票的 MV（亿元）：优先 DC，其次 XQ、THS。"""
    out: dict[str, float] = {}
    date = str(trade_date or "")[:10]
    if not date:
        return out

    for table in (DC_TABLE, XQ_TABLE, THS_TABLE):
        try:
            rows = _query_bound(
                db,
                'SELECT "StockCode", "MV" FROM "%s" WHERE "TradeDate" = ?' % table,
                [date])
        except Exception:
            continue

        for r in rows:
            if not r or r[0] is None or r[1] is None:
                continue
            core = _code_core(r[0])
            if not core or core in out:
                continue
            try:
                out[core] = float(r[1])
            except (TypeError, ValueError):
                continue

    return out


def _latest_mv_map(db: QSqlDatabase) -> dict[str, float]:
    """每只股票最近的 MV（亿元），来自 DC 表最近交易日。"""
    try:
        rows = _query_bound(
            db,
            'SELECT "StockCode", "MV" FROM "IndividualFundFlow_DC" '
            'WHERE "TradeDate" = (SELECT MAX("TradeDate") FROM "IndividualFundFlow_DC")',
            [])
    except Exception:
        return {}

    out: dict[str, float] = {}
    for r in rows:
        if not r or r[0] is None or r[1] is None:
            continue
        core = _code_core(r[0])
        if not core:
            continue
        try:
            out[core] = float(r[1])
        except (TypeError, ValueError):
            continue

    return out


def _mv_history_map(db: QSqlDatabase, code: str) -> dict[str, float]:
    """某只股票各交易日的 MV（亿元）：优先 DC，其次 XQ、THS。"""
    out: dict[str, float] = {}
    for table in (DC_TABLE, XQ_TABLE, THS_TABLE):
        try:
            rows = _load_stock_rows(db, table, code)
        except Exception:
            continue
        for r in rows:
            if not r or len(r) < 7:
                continue
            date = str(r[0])[:10]
            if not date or date in out or r[6] is None:
                continue
            try:
                out[date] = float(r[6])
            except (TypeError, ValueError):
                continue
    return out


def _clean_mv(value):
    try:
        return None if value is None else round(float(value), 2)
    except (TypeError, ValueError):
        return None


def _sparse_labels(labels: list[str], step: int = 2) -> list[str]:
    return [lab if i % step == 0 else "" for i, lab in enumerate(labels)]


def _configure_date_axis(axis: QBarCategoryAxis, labels: list[str],
                         angle: int = -90) -> None:
    if hasattr(axis, "setLabelsAngle"):
        axis.setLabelsAngle(angle)
        axis.append(labels)
    else:
        axis.append(_sparse_labels(labels))


# ------------------------- 颜色规则 -------------------------
def money_flow_color(v: float):
    if v > FLOW_STRONG:
        return "#C62828", "#FFFFFF"
    if v > FLOW_MEDIUM:
        return "#E57373", "#FFFFFF"
    if v > FLOW_LIGHT:
        return "#FFCDD2", "#8B0000"

    if v < -FLOW_STRONG:
        return "#1B5E20", "#FFFFFF"
    if v < -FLOW_MEDIUM:
        return "#43A047", "#FFFFFF"
    if v < -FLOW_LIGHT:
        return "#C8E6C9", "#1B5E20"
    return None


def rise_color(v: float):
    if v < -8:
        return "#2E7D32", "#FFFFFF"
    if v < -5:
        return "#81C784", "#1B5E20"
    if v < -3:
        return "#C8E6C9", "#1B5E20"
    return None


def realtime_rise_color(v: float):
    """实时涨幅配色：红涨绿跌（A 股习惯）。"""
    if v >= 9.8:
        return "#C62828", "#FFFFFF"
    if v >= 5.0:
        return "#E57373", "#FFFFFF"
    if v > 0.0:
        return "#FFCDD2", "#8B0000"
    if v <= -9.8:
        return "#1B5E20", "#FFFFFF"
    if v <= -5.0:
        return "#43A047", "#FFFFFF"
    if v < 0.0:
        return "#C8E6C9", "#1B5E20"
    return None


# ------------------------- 列宽 -------------------------
def fit_view_to_width(view: QTableView, min_col: int = 90, max_col: int = 320,
                      padding: int = 24, sample_rows: int = 50,
                      reserve: int = 0) -> None:
    model = view.model()
    if model is None or model.columnCount() == 0:
        return

    cols = [c for c in range(model.columnCount()) if not view.isColumnHidden(c)]
    if not cols:
        return

    body_fm = view.fontMetrics()
    head_fm = view.horizontalHeader().fontMetrics()
    rows = min(max(model.rowCount(), 0), sample_rows)

    widths = []
    for col in cols:
        title = str(model.headerData(
            col, Qt.Orientation.Horizontal, Qt.ItemDataRole.DisplayRole) or "")
        w = head_fm.horizontalAdvance(title) + padding
        for row in range(rows):
            txt = model.index(row, col).data(Qt.ItemDataRole.DisplayRole)
            if txt is None or txt == "":
                continue
            w = max(w, body_fm.horizontalAdvance(str(txt)) + 16)
        widths.append(int(max(min_col, min(w, max_col))))

    avail = view.viewport().width() - 2 - max(int(reserve), 0)
    if avail <= 0:
        return
    avail = max(avail, len(cols) * min_col)

    total = sum(widths)
    if total < avail:
        extra = avail - total
        widths = [w + int(extra * w / total) for w in widths]
        widths[-1] += avail - sum(widths)
    elif total > avail:
        scale = avail / total
        widths = [max(min_col, int(w * scale)) for w in widths]
        overflow = sum(widths) - avail
        for i in sorted(range(len(widths)), key=lambda k: widths[k], reverse=True):
            if overflow <= 0:
                break
            cut = min(overflow, widths[i] - min_col)
            widths[i] -= cut
            overflow -= cut

    for col, w in zip(cols, widths):
        view.setColumnWidth(col, w)


def fit_columns(view: QTableView, min_col: int = 80, max_col: int = 220,
                padding: int = 24, sample_rows: int = 50):
    model = view.model()
    if model is None or model.columnCount() == 0:
        return

    body_fm = view.fontMetrics()
    head_fm = view.horizontalHeader().fontMetrics()
    rows = min(max(model.rowCount(), 0), sample_rows)

    widths = []
    for col in range(model.columnCount()):
        title = str(model.headerData(
            col, Qt.Orientation.Horizontal, Qt.ItemDataRole.DisplayRole) or "")
        w = head_fm.horizontalAdvance(title) + padding
        for row in range(rows):
            txt = model.index(row, col).data(Qt.ItemDataRole.DisplayRole)
            if txt is None or txt == "":
                continue
            w = max(w, body_fm.horizontalAdvance(str(txt)) + 16)
        widths.append(int(max(min_col, min(w, max_col))))

    avail = view.viewport().width()
    total = sum(widths)
    if avail > 0 and total < avail:
        extra = avail - total
        widths = [w + int(extra * w / total) for w in widths]
        widths[-1] += avail - sum(widths)

    for col, w in enumerate(widths):
        view.setColumnWidth(col, w)


# ------------------------- 柱状图 tooltip -------------------------
def _ratio_tip_text(info) -> str:
    date, ratio = info
    return f"{date}\n上涨占比：{ratio:.1f}%"


def _limit_tip_text(info) -> str:
    date, up, down = info
    text = f"{date}\n涨停：{up} 家\n跌停：{down} 家"
    if up > LIMIT_Y_MAX or down > LIMIT_Y_MAX:
        text += f"\n\n注：超过 {int(LIMIT_Y_MAX)} 的部分已截顶显示"
    return text


def _show_tip(tips: dict, index: int, formatter):
    info = tips.get(index)
    if info is not None:
        QToolTip.showText(QCursor.pos(), formatter(info))


def _hover_tip(tips: dict, status: bool, index: int, formatter):
    if not status:
        QToolTip.hideText()
        return
    _show_tip(tips, index, formatter)


def _connect_bar_tooltip(series, tips: dict, formatter) -> None:
    for name in ("clicked", "barClicked"):
        signal = getattr(series, name, None)
        if signal is None:
            continue
        try:
            signal.connect(
                lambda index, barset=None, t=tips, f=formatter:
                _show_tip(t, index, f))
            break
        except (TypeError, RuntimeError):
            continue

    for name in ("hovered", "barHovered"):
        signal = getattr(series, name, None)
        if signal is None:
            continue
        try:
            signal.connect(
                lambda status, index, barset=None, t=tips, f=formatter:
                _hover_tip(t, status, index, f))
            break
        except (TypeError, RuntimeError):
            continue


# ------------------------- 市场温度图表 -------------------------
def build_ratio_chart(db: QSqlDatabase) -> QChart:
    sql = RATIO_SQL_TEMPLATE.format(table=CHART_TABLE, limit=int(RATIO_DAYS))
    rows = _query_rows(db, sql)
    rows.reverse()

    chart = QChart()
    if not rows:
        chart.setTitle("暂无数据")
        return chart

    categories = [str(r[0])[5:10] for r in rows]
    values = [float(r[1] or 0.0) for r in rows]

    series = QStackedBarSeries()
    for label, predicate, color in RATIO_BUCKETS:
        bar_set = QBarSet(label)
        bar_set.setColor(QColor(color))
        bar_set.setBorderColor(QColor(color))
        bar_set.append([v if predicate(v) else 0.0 for v in values])
        series.append(bar_set)

    chart.addSeries(series)
    chart.setTitle(f"每日上涨股票占比（最近 {len(rows)} 个交易日）")
    chart.legend().setVisible(True)
    chart.legend().setAlignment(Qt.AlignmentFlag.AlignBottom)
    chart.setAnimationOptions(QChart.AnimationOption.SeriesAnimations)
    chart.setMargins(QMargins(8, 8, 8, 30))

    tips = {i: (categories[i], values[i]) for i in range(len(categories))}
    _connect_bar_tooltip(series, tips, _ratio_tip_text)

    axis_x = QBarCategoryAxis()
    _configure_date_axis(axis_x, categories, angle=-90)
    chart.addAxis(axis_x, Qt.AlignmentFlag.AlignBottom)
    series.attachAxis(axis_x)

    axis_y = QValueAxis()
    axis_y.setRange(0.0, 100.0)
    axis_y.setLabelFormat("%.0f")
    axis_y.setTitleText("上涨占比 (%)")
    axis_y.setTickType(QValueAxis.TickType.TicksDynamic)
    axis_y.setTickAnchor(0.0)
    axis_y.setTickInterval(RATIO_Y_STEP)
    chart.addAxis(axis_y, Qt.AlignmentFlag.AlignLeft)
    series.attachAxis(axis_y)
    return chart


def build_limit_chart(db: QSqlDatabase) -> QChart:
    sql = LIMIT_SQL_TEMPLATE.format(table=CHART_TABLE, limit=int(LIMIT_DAYS))
    rows = _query_rows(db, sql)
    rows.reverse()

    chart = QChart()
    if not rows:
        chart.setTitle("暂无数据")
        return chart

    categories = [str(r[0])[5:10] for r in rows]
    up_raw = [int(r[1] or 0) for r in rows]
    down_raw = [int(r[2] or 0) for r in rows]
    cap = int(LIMIT_Y_MAX)
    up = [min(v, cap) for v in up_raw]
    down = [min(v, cap) for v in down_raw]

    up_set = QBarSet("涨停数")
    up_set.append(up)
    up_set.setColor(QColor("#C62828"))
    up_set.setBorderColor(QColor("#8B0000"))

    down_set = QBarSet("跌停数")
    down_set.append(down)
    down_set.setColor(QColor("#2E7D32"))
    down_set.setBorderColor(QColor("#1B5E20"))

    series = QBarSeries()
    series.append(up_set)
    series.append(down_set)

    chart.addSeries(series)
    chart.setTitle(f"每日涨停 / 跌停家数（最近 {len(rows)} 个交易日）")
    chart.legend().setVisible(True)
    chart.legend().setAlignment(Qt.AlignmentFlag.AlignBottom)
    chart.setAnimationOptions(QChart.AnimationOption.SeriesAnimations)
    chart.setMargins(QMargins(8, 8, 8, 30))

    tips = {
        i: (categories[i], up_raw[i], down_raw[i])
        for i in range(len(categories))
    }
    _connect_bar_tooltip(series, tips, _limit_tip_text)

    axis_x = QBarCategoryAxis()
    _configure_date_axis(axis_x, categories, angle=-90)
    chart.addAxis(axis_x, Qt.AlignmentFlag.AlignBottom)
    series.attachAxis(axis_x)

    axis_y = QValueAxis()
    axis_y.setRange(0.0, LIMIT_Y_MAX)
    axis_y.setLabelFormat("%d")
    axis_y.setTitleText("家数")
    axis_y.setTickType(QValueAxis.TickType.TicksDynamic)
    axis_y.setTickAnchor(0.0)
    axis_y.setTickInterval(LIMIT_Y_STEP)
    chart.addAxis(axis_y, Qt.AlignmentFlag.AlignLeft)
    series.attachAxis(axis_y)
    return chart


# ------------------------- Ctrl+F 查找历史（FindHistory 表） -------------------------
class FindHistoryDB:
    """FindHistory 表读写：股票代码与名称存同一行。

    - 写入走 owner._ensure_write_db() 的可写连接（与关注名单一致），读走只读连接；
    - 代码比较统一用 CODE_NORM 归一化，000001 / 000001.SZ / SZ000001 视为同一只；
    - 已存在则更新 LastSearchAt、SearchCount + 1，必要时补全 StockName。
    """

    @staticmethod
    def _write_db(owner):
        if owner is None:
            return None
        ensure = getattr(owner, "_ensure_write_db", None)
        if not callable(ensure):
            return None
        try:
            return ensure()
        except Exception:
            return None

    @staticmethod
    def ensure_table(db) -> bool:
        """表已由用户建好；这里仅兜底，保证首次运行也不报错。"""
        if db is None or not db.isOpen():
            return False
        query = QSqlQuery(db)
        ok = query.exec(CREATE_FIND_HISTORY_SQL)
        query.finish()
        return ok

    # ---------- 读 ----------
    @staticmethod
    def load(db, limit: int = FIND_HISTORY_MAX) -> list[tuple[str, str, int, str]]:
        """返回 [(代码, 名称, 查找次数, 最近查找时间), ...]，最近查找在前。"""
        if db is None or not db.isOpen():
            return []
        try:
            rows = _query_bound(db, FIND_HISTORY_LOAD_SQL, [int(limit)])
        except Exception:
            return []

        out: list[tuple[str, str, int, str]] = []
        seen: set[str] = set()
        for r in rows:
            code = "" if not r or r[0] is None else str(r[0]).strip()
            name = "" if len(r) < 2 or r[1] is None else str(r[1]).strip()
            try:
                count = int(r[2]) if len(r) > 2 and r[2] is not None else 0
            except (TypeError, ValueError):
                count = 0
            stamp = "" if len(r) < 4 or r[3] is None else str(r[3]).strip()

            core = _code_core(code)
            if not code or core in seen:
                continue
            seen.add(core)
            out.append((code, name, count, stamp))
        return out

    # ---------- 写 ----------
    @staticmethod
    def remember(owner, code: str, name: str) -> bool:
        code = str(code or "").strip()
        if not code:
            return False
        name = str(name or "").strip()

        db = FindHistoryDB._write_db(owner)
        if db is None:
            return False

        FindHistoryDB.ensure_table(db)

        stamp = QDateTime.currentDateTime().toString(Qt.DateFormat.ISODateWithMs)
        core = _code_core(code)

        for attempt in range(3):
            rowid = None
            try:
                rows = _query_bound(db, FIND_HISTORY_FIND_SQL, [core])
                if rows and rows[0] and rows[0][0] is not None:
                    rowid = rows[0][0]
            except Exception:
                rowid = None

            query = QSqlQuery(db)
            if rowid is not None:
                query.prepare(FIND_HISTORY_UPDATE_SQL)
                query.addBindValue(stamp)
                query.addBindValue(name)
                query.addBindValue(name)
                query.addBindValue(code)
                query.addBindValue(rowid)
            else:
                query.prepare(FIND_HISTORY_INSERT_SQL)
                query.addBindValue(code)
                query.addBindValue(name)
                query.addBindValue(stamp)

            ok = query.exec()
            err = query.lastError().text()
            query.finish()

            if ok:
                return True
            if not _is_locked_error(err) or attempt == 2:
                return False
            time.sleep(0.3)

        return False

    @staticmethod
    def clear(owner) -> bool:
        db = FindHistoryDB._write_db(owner)
        if db is None:
            return False
        FindHistoryDB.ensure_table(db)

        query = QSqlQuery(db)
        ok = query.exec(FIND_HISTORY_CLEAR_SQL)
        query.finish()
        return ok


# ------------------------- 查找对话框 -------------------------
class FindDialog(QDialog):
    """查找框：上方输入代码/名称，下方列出 FindHistory 的代码、名称、次数、时间。

    - 双击某行 → 直接按该股票代码查找；
    - 单击某行 → 代码填入输入框，名称在表格里可见；
    - 输入代码或名称后按 Enter / 点“查找” → 按输入内容查找。
    """

    COL_CODE, COL_NAME, COL_COUNT, COL_LAST = 0, 1, 2, 3

    def __init__(self, history: list[tuple[str, str, int, str]],
                 current: str = "", parent=None):
        super().__init__(parent)
        self.setWindowTitle("查找股票")
        self.resize(580, 440)

        # ---------- 输入区 ----------
        self.edit = QLineEdit(self)
        self.edit.setPlaceholderText("输入股票代码或名称，按 Enter 查找")
        self.edit.setText(current or "")
        self.edit.returnPressed.connect(self._accept_typed)
        self.edit.textChanged.connect(self._on_text_changed)

        self.lbl_selected = QLabel("", self)
        self.lbl_selected.setStyleSheet("color:#1565C0; padding:1px 0;")
        self.lbl_selected.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse)

        # ---------- 历史表格 ----------
        self.table = QTableWidget(0, 4, self)
        self.table.setHorizontalHeaderLabels(
            ["股票代码", "股票名称", "查找次数", "最近查找"])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(26)
        self.table.setShowGrid(False)

        header = self.table.horizontalHeader()
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignCenter)
        header.setHighlightSections(False)
        header.setSectionResizeMode(self.COL_CODE, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(self.COL_NAME, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(self.COL_COUNT, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(self.COL_LAST, QHeaderView.ResizeMode.ResizeToContents)

        self.table.itemSelectionChanged.connect(self._on_row_selected)
        self.table.itemClicked.connect(self._on_row_clicked)
        self.table.itemDoubleClicked.connect(self._on_row_double_clicked)

        self.history = list(history)
        self._suppress_selection = True
        self._typing_select = False
        self._fill_table(self.history)
        self._suppress_selection = False
        self._apply_current(current or "")

        # ---------- 按钮 ----------
        self.btn_clear = QPushButton("清空历史", self)
        self.btn_clear.setEnabled(bool(self.history))
        self.btn_clear.setToolTip(
            f"清空 {FIND_HISTORY_TABLE} 表（当前 {len(self.history)} 条）")
        self.btn_clear.clicked.connect(self._on_clear)

        hint = QLabel(
            "输入框会显示“代码 名称”，查找时自动只取代码；也可只输入名称。\n"
            "双击历史行可直接查找；输入框留空时，按“查找”会使用当前选中的股票。",
            self)
        hint.setWordWrap(True)
        hint.setStyleSheet("color:#666;")

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel,
            self,
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("查找")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("取消")
        buttons.button(QDialogButtonBox.StandardButton.Ok).clicked.connect(
            self._accept_typed)
        buttons.rejected.connect(self.reject)

        bottom = QHBoxLayout()
        bottom.setContentsMargins(0, 0, 0, 0)
        bottom.addWidget(self.btn_clear)
        bottom.addStretch(1)
        bottom.addWidget(buttons)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.addWidget(QLabel("股票代码或名称：", self))
        layout.addWidget(self.edit)
        layout.addWidget(self.lbl_selected)
        layout.addWidget(QLabel(
            f"最近查找记录（{FIND_HISTORY_TABLE}，最多 {FIND_HISTORY_MAX} 条）：", self))
        layout.addWidget(self.table, 1)
        layout.addWidget(hint)
        layout.addLayout(bottom)

        self.edit.setFocus()
        self.edit.selectAll()

    # ---------- 表格填充 ----------
    @staticmethod
    def _format_stamp(stamp: str) -> str:
        text = str(stamp or "").strip()
        if not text:
            return ""
        # 2026-12-01T11:01:23.456 → 2026-12-01 11:01
        return text.replace("T", " ")[:16]

    def _fill_table(self, history: list[tuple[str, str, int, str]]):
        self.table.setRowCount(0)
        for code, name, count, stamp in history:
            row = self.table.rowCount()
            self.table.insertRow(row)

            item_code = QTableWidgetItem(str(code))
            item_code.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item_code.setToolTip(str(code))
            self.table.setItem(row, self.COL_CODE, item_code)

            item_name = QTableWidgetItem(str(name))
            item_name.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item_name.setToolTip(str(name))
            self.table.setItem(row, self.COL_NAME, item_name)

            item_count = QTableWidgetItem(str(int(count)))
            item_count.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(row, self.COL_COUNT, item_count)

            item_last = QTableWidgetItem(self._format_stamp(stamp))
            item_last.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(row, self.COL_LAST, item_last)

        if self.table.rowCount() > 0:
            self.table.selectRow(0)
        self._update_selected_label()

    # ---------- 行操作 ----------
    def _row_code(self, row: int) -> str:
        if row < 0 or row >= self.table.rowCount():
            return ""
        item = self.table.item(row, self.COL_CODE)
        return "" if item is None else item.text().strip()

    def _current_row_code(self) -> str:
        return self._row_code(self.table.currentRow())

    def _current_row_name(self) -> str:
        row = self.table.currentRow()
        if row < 0:
            return ""
        item = self.table.item(row, self.COL_NAME)
        return "" if item is None else item.text().strip()

    def _update_selected_label(self):
        code = self._current_row_code()
        name = self._current_row_name()
        if code:
            text = f"当前选中：{code} {name}".rstrip()
        else:
            text = ""
        self.lbl_selected.setText(text)

    @staticmethod
    def _code_name_text(code: str, name: str) -> str:
        code = str(code or "").strip()
        name = str(name or "").strip()
        return f"{code} {name}".strip()

    @staticmethod
    def _split_code_name(text: str) -> tuple[str, str]:
        """把 "000001 平安银行" 拆成 ("000001", "平安银行")。

        首段不像股票代码（数字不足 5 位）时返回 ("", 原文)，表示按名称/原文查找。
        """
        raw = str(text or "").strip()
        if not raw:
            return "", ""
        parts = raw.split(None, 1)
        head = parts[0]
        tail = parts[1].strip() if len(parts) > 1 else ""
        digits = "".join(ch for ch in head if ch.isdigit())
        if len(digits) >= 5:
            return head, tail
        return "", raw

    def _row_name(self, row: int) -> str:
        if row < 0 or row >= self.table.rowCount():
            return ""
        item = self.table.item(row, self.COL_NAME)
        return "" if item is None else item.text().strip()

    def _set_edit_text(self, text: str):
        blocked = self.edit.blockSignals(True)
        self.edit.setText(text)
        self.edit.blockSignals(blocked)

    def _on_row_selected(self):
        if getattr(self, "_suppress_selection", False):
            return
        code = self._current_row_code()
        if (code
                and not getattr(self, "_typing_select", False)
                and not self.edit.hasFocus()):
            self._set_edit_text(
                self._code_name_text(code, self._current_row_name()))
        self._update_selected_label()

    def _find_row(self, text: str):
        """按“代码前缀 / 名称包含 / 代码+名称前缀”在历史里定位，返回行号或 None。"""
        raw = str(text or "").strip().lower()
        if not raw:
            return None

        code_part, _name_part = self._split_code_name(raw)
        code_key = code_part.lower()

        for row in range(self.table.rowCount()):
            code = self._row_code(row)
            name = self._row_name(row)
            combined = self._code_name_text(code, name).lower()
            if (code_key and code.lower().startswith(code_key)) \
                    or combined.startswith(raw) \
                    or raw in name.lower():
                return row
        return None

    def _select_by_text(self, text: str) -> bool:
        if not hasattr(self, "table"):
            return False

        row = self._find_row(text)
        if row is None:
            return False

        previous = getattr(self, "_typing_select", False)
        self._typing_select = True
        try:
            self.table.selectRow(row)
            self.table.scrollToItem(
                self.table.item(row, self.COL_CODE),
                QAbstractItemView.ScrollHint.PositionAtCenter)
        finally:
            self._typing_select = previous

        self._update_selected_label()
        return True

    def _apply_current(self, text: str):
        """打开对话框时回填上次查找词；能在历史里找到就显示“代码 名称”。"""
        row = self._find_row(text or "")
        if row is None:
            self._set_edit_text(str(text or "").strip())
            return

        code = self._row_code(row)
        name = self._row_name(row)
        self._set_edit_text(self._code_name_text(code, name))

        previous = self._suppress_selection
        self._suppress_selection = True
        try:
            self.table.selectRow(row)
            self.table.scrollToItem(
                self.table.item(row, self.COL_CODE),
                QAbstractItemView.ScrollHint.PositionAtCenter)
        finally:
            self._suppress_selection = previous

        self._update_selected_label()

    def _on_row_clicked(self, _item):
        code = self._current_row_code()
        if not code:
            return
        self._set_edit_text(
            self._code_name_text(code, self._current_row_name()))
        self._update_selected_label()

    def _on_row_double_clicked(self, _item):
        code = self._current_row_code()
        if not code:
            return
        self._set_edit_text(
            self._code_name_text(code, self._current_row_name()))
        self.accept()

    def _on_text_changed(self, text: str):
        """输入时在历史里匹配并定位到对应行（不覆盖正在输入的内容）。"""
        self._select_by_text(text)

    # ---------- 按钮 ----------
    def _accept_typed(self):
        if self.term():
            self.accept()

    def _on_clear(self):
        answer = QMessageBox.question(
            self, "清空查找历史",
            f"确定要清空 {FIND_HISTORY_TABLE} 表中的全部记录吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return

        FindHistoryDB.clear(self.parent())
        self.history = []
        self.table.setRowCount(0)
        self.lbl_selected.setText("")
        self.btn_clear.setEnabled(False)
        self.edit.setFocus()

    # ---------- 结果 ----------
    def term(self) -> str:
        """输入框可能形如“000001 平安银行”，查找时只取代码。

        - "000001" / "000001.SZ" / "SZ000001" → 代码
        - "000001 平安银行"                    → "000001"
        - "平安银行"                           → 名称（按原样查找）
        """
        text = self.edit.text().strip()
        if not text:
            return self._current_row_code()
        code, _name = self._split_code_name(text)
        return code or text


# ------------------------- Ctrl+F 查找 -------------------------
class TableFinder(QObject):
    HIGHLIGHT_BG = "#1565C0"
    HIGHLIGHT_FG = "#FFFFFF"

    def __init__(self, view: QTableView, owner=None):
        super().__init__(view if owner is None else owner)
        self.view = view
        self.owner = owner
        self.term = ""
        self.matches: list[int] = []
        self.index = -1

        pal = view.palette()
        for group in (QPalette.ColorGroup.Active, QPalette.ColorGroup.Inactive):
            pal.setColor(group, QPalette.ColorRole.Highlight, QColor(self.HIGHLIGHT_BG))
            pal.setColor(group, QPalette.ColorRole.HighlightedText,
                         QColor(self.HIGHLIGHT_FG))
        view.setPalette(pal)

    # ---------- 入口 ----------
    def run(self, parent_widget):
        history = FindHistoryDB.load(self._db())
        dlg = FindDialog(history, self.term, parent_widget)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return

        term = dlg.term()
        if not term:
            return

        self.search(term)

    def search(self, term: str):
        """按 term 查找；与上次相同且已有结果时跳到下一个匹配。"""
        term = str(term).strip()
        if not term:
            return

        if term == self.term and self.matches:
            self.next_match()
            return

        self.term = term
        self._collect()
        if not self.matches:
            self.index = -1
            QToolTip.showText(QCursor.pos(), f"未找到：{term}")
            return

        self.index = 0
        self._goto(self.matches[0])
        self._remember_row(self.matches[0])
        self._notify()

    # ---------- 历史 ----------
    def _db(self):
        return getattr(self.owner, "db", None) if self.owner is not None else None

    def _remember_row(self, row: int):
        """把命中的股票（代码 + 名称）写入 FindHistory。"""
        model = self.view.model()
        if model is None or row < 0:
            return

        code_col = self._column(CODE_COL_TITLE)
        if code_col < 0:
            return
        code = model.index(row, code_col).data()
        if code is None:
            return

        name = ""
        name_col = self._column(NAME_COL_TITLE)
        if name_col < 0:
            name_col = self._column(REALTIME_NAME_TITLE)
        if name_col < 0:
            for col in range(model.columnCount()):
                title = str(model.headerData(col, Qt.Orientation.Horizontal) or "")
                if "名称" in title:
                    name_col = col
                    break
        if name_col >= 0:
            value = model.index(row, name_col).data()
            name = "" if value is None else str(value)

        FindHistoryDB.remember(self.owner, str(code), name)

    # ---------- 查找 ----------
    def refresh(self):
        if not self.term:
            return
        self._collect()
        if self.matches:
            self.index = min(self.index, len(self.matches) - 1)
            self._goto(self.matches[self.index])

    def _notify(self):
        QToolTip.showText(
            self.view.viewport().mapToGlobal(self.view.viewport().rect().bottomRight()),
            f"匹配 {self.index + 1}/{len(self.matches)}：{self.term}")

    def _column(self, title: str) -> int:
        model = self.view.model()
        if model is None:
            return -1
        for col in range(model.columnCount()):
            if str(model.headerData(col, Qt.Orientation.Horizontal) or "") == title:
                return col
        return -1

    def _name_column(self) -> int:
        """名称列：优先“名称”，再试“股票名称”，最后取任意含“名称”的列。"""
        col = self._column(NAME_COL_TITLE)
        if col >= 0:
            return col
        col = self._column(REALTIME_NAME_TITLE)
        if col >= 0:
            return col
        model = self.view.model()
        if model is None:
            return -1
        for c in range(model.columnCount()):
            title = str(model.headerData(c, Qt.Orientation.Horizontal) or "")
            if "名称" in title:
                return c
        return -1

    def _collect(self):
        self.matches = []
        model = self.view.model()
        if model is None or not self.term:
            return

        text = self.term.lower()
        code_col = self._column(CODE_COL_TITLE)
        name_col = self._name_column()
        cols = [c for c in (code_col, name_col) if c >= 0]
        if not cols:
            cols = list(range(model.columnCount()))

        for row in range(model.rowCount()):
            for col in cols:
                value = model.index(row, col).data()
                if value is not None and text in str(value).lower():
                    self.matches.append(row)
                    break

    def next_match(self):
        if not self.matches:
            return
        self.index = (self.index + 1) % len(self.matches)
        self._goto(self.matches[self.index])
        self._notify()

    def _goto(self, row: int):
        model = self.view.model()
        if model is None:
            return
        col = self._column(CODE_COL_TITLE)
        if col < 0:
            col = 0
        index = model.index(row, col)
        self.view.setCurrentIndex(index)
        self.view.selectRow(row)
        self.view.scrollTo(index, QAbstractItemView.ScrollHint.PositionAtCenter)


# ------------------------- 单元格绘制 -------------------------
class ThresholdColorDelegate(QStyledItemDelegate):
    RULES = {
        MONEY_COL: money_flow_color,
        FLOW_IN_COL: money_flow_color,
        RISE_COL: rise_color,
        RISE_COL_SHORT: rise_color,
    }

    FOCUS_FG = QColor("#9E9E9E")

    def __init__(self, parent=None, focused_codes: set[str] | None = None):
        super().__init__(parent)
        self.focused_codes = focused_codes if focused_codes is not None else set()
        self._code_col = -1

    def _code_column(self, model) -> int:
        if self._code_col < 0:
            for col in range(model.columnCount()):
                if str(model.headerData(col, Qt.Orientation.Horizontal) or "") == CODE_COL_TITLE:
                    self._code_col = col
                    break
        return self._code_col

    def _is_focused_row(self, index) -> bool:
        if not self.focused_codes:
            return False
        model = index.model()
        col = self._code_column(model)
        if col < 0:
            return False
        value = model.index(index.row(), col).data()
        if value is None:
            return False
        return _code_core(value) in self.focused_codes

    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)

        option.displayAlignment = Qt.AlignmentFlag.AlignCenter

        if option.state & QStyle.StateFlag.State_Selected:
            return

        if self._is_focused_row(index):
            option.palette.setColor(QPalette.ColorRole.Text, self.FOCUS_FG)
            return

        model = index.model()
        header = model.headerData(
            index.column(), Qt.Orientation.Horizontal, Qt.ItemDataRole.DisplayRole
        ) or ""
        rule = next((fn for name, fn in self.RULES.items() if header.startswith(name)), None)
        if rule is None:
            return

        try:
            number = float(index.data(Qt.ItemDataRole.DisplayRole))
        except (TypeError, ValueError):
            return

        colors = rule(number)
        if colors is None:
            return

        bg, fg = colors
        option.backgroundBrush = QBrush(QColor(bg))
        option.palette.setColor(QPalette.ColorRole.Text, QColor(fg))


class RealTimeFlowDelegate(ThresholdColorDelegate):
    """实时资金流：行号 / 代码 / 名称 / 来源之后的数值列按正负着色。

    行底色优先级：
      1. 选中态（系统高亮）
      2. 手动标记（Concern = 1）→ 浅黄
      3. 重点关注（四个关注表中 FocusType = 1）→ 浅橙
      4. 涨幅列红涨绿跌 / 资金流列正负配色
    """

    SKIP_TITLES = (ROW_NO_TITLE, REALTIME_CODE_TITLE,
                   REALTIME_NAME_TITLE, FOCUS_DATE_TITLE, MV_TITLE,
                   REALTIME_SOURCE_TITLE,
                   REALTIME_PRICE_TITLE, REALTIME_RISE_TITLE)

    MARK_BG = QColor("#FFF59D")     # 浅黄
    MARK_FG = QColor("#4E342E")     # 深褐

    IMPORTANT_BG = QColor("#FFE0B2")   # 浅橙：重点关注
    IMPORTANT_FG = QColor("#8D4E00")   # 深棕

    def __init__(self, parent=None, marked_codes: set[str] | None = None,
                 important_codes: set[str] | None = None):
        super().__init__(parent)
        self.marked_codes = marked_codes if marked_codes is not None else set()
        self.important_codes = (important_codes
                                if important_codes is not None else set())
        self._rt_code_col = -1

    def _first_data_column(self, model) -> int:
        for col in range(model.columnCount()):
            title = str(model.headerData(
                col, Qt.Orientation.Horizontal, Qt.ItemDataRole.DisplayRole) or "")
            if title in self.SKIP_TITLES:
                continue
            return col
        return model.columnCount()

    def _row_code(self, index) -> str:
        model = index.model()
        if model is None:
            return ""

        if self._rt_code_col >= 0:
            title = str(model.headerData(
                self._rt_code_col, Qt.Orientation.Horizontal,
                Qt.ItemDataRole.DisplayRole) or "")
            if title not in (REALTIME_CODE_TITLE, CODE_COL_TITLE):
                self._rt_code_col = -1

        if self._rt_code_col < 0:
            for col in range(model.columnCount()):
                title = str(model.headerData(
                    col, Qt.Orientation.Horizontal,
                    Qt.ItemDataRole.DisplayRole) or "")
                if title in (REALTIME_CODE_TITLE, CODE_COL_TITLE):
                    self._rt_code_col = col
                    break

        if self._rt_code_col < 0:
            return ""
        value = model.index(index.row(), self._rt_code_col).data()
        return "" if value is None else _code_core(value)

    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)

        if option.state & QStyle.StateFlag.State_Selected:
            return

        # 标记行优先：整行浅黄
        if self.marked_codes and self._row_code(index) in self.marked_codes:
            option.backgroundBrush = QBrush(self.MARK_BG)
            option.palette.setColor(QPalette.ColorRole.Text, self.MARK_FG)
            return

        # 重点关注（任一关注表 FocusType = 1）：整行浅橙
        if self.important_codes and self._row_code(index) in self.important_codes:
            option.backgroundBrush = QBrush(self.IMPORTANT_BG)
            option.palette.setColor(QPalette.ColorRole.Text, self.IMPORTANT_FG)
            return

        model = index.model()
        if model is None:
            return

        header = str(model.headerData(
            index.column(), Qt.Orientation.Horizontal,
            Qt.ItemDataRole.DisplayRole) or "")

        # 涨幅列：红涨绿跌
        if header.startswith("涨幅"):
            try:
                value = float(index.data(Qt.ItemDataRole.DisplayRole))
            except (TypeError, ValueError):
                return

            colors = realtime_rise_color(value)
            if colors is None:
                return

            bg, fg = colors
            option.backgroundBrush = QBrush(QColor(bg))
            option.palette.setColor(QPalette.ColorRole.Text, QColor(fg))
            return

        # 价格列不做颜色标记
        if header == REALTIME_PRICE_TITLE:
            return

        if index.column() < self._first_data_column(model):
            return

        try:
            value = float(index.data(Qt.ItemDataRole.DisplayRole))
        except (TypeError, ValueError):
            return

        colors = money_flow_color(value)
        if colors is None:
            return

        bg, fg = colors
        option.backgroundBrush = QBrush(QColor(bg))
        option.palette.setColor(QPalette.ColorRole.Text, QColor(fg))


class RiseFocusRowDelegate(ThresholdColorDelegate):
    """Rise2Limit 表：已在 Rise2LimitFocusStock 中 → 整行浅绿底。"""

    FOCUS_BG = QColor("#C8E6C9")
    FOCUS_FG_NEW = QColor("#1B5E20")

    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)

        if option.state & QStyle.StateFlag.State_Selected:
            return
        if not self._is_focused_row(index):
            return

        option.backgroundBrush = QBrush(self.FOCUS_BG)
        option.palette.setColor(QPalette.ColorRole.Text, self.FOCUS_FG_NEW)


class DropFocusRowDelegate(ThresholdColorDelegate):
    """Drop2Limit 表：已在 Drop2LimitFocusStock 中 → 整行浅紫底。"""

    FOCUS_BG = QColor("#E1BEE7")
    FOCUS_FG_NEW = QColor("#4A148C")

    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)

        if option.state & QStyle.StateFlag.State_Selected:
            return
        if not self._is_focused_row(index):
            return

        option.backgroundBrush = QBrush(self.FOCUS_BG)
        option.palette.setColor(QPalette.ColorRole.Text, self.FOCUS_FG_NEW)


class RiseStudyFlowDelegate(ThresholdColorDelegate):
    """Rise2Limit 特征研究右侧资金流表：高亮“首次涨停日 ~ 再次涨停日”区间内的行。

    区间内按再次涨停与首次涨停的间隔交易日数配色：
    间隔 2 天 → 浅绿；间隔 3 天 → 浅黄；间隔 4 天 → 浅橙。
    """

    DATE_TITLE = "交易日"
    GAP_COLORS = {
        2: (QColor("#C8E6C9"), QColor("#1B5E20")),
        3: (QColor("#FFF59D"), QColor("#4E342E")),
        4: (QColor("#FFE0B2"), QColor("#8D4E00")),
    }
    DEFAULT_COLORS = (QColor("#FFE0B2"), QColor("#8D4E00"))

    def __init__(self, parent=None, focused_codes: set[str] | None = None):
        super().__init__(parent, focused_codes)
        self.ranges: list[tuple[str, str, object]] = []
        self._date_col = -1

    def set_ranges(self, ranges):
        """ranges: [(首次涨停日, 再次涨停日, 间隔交易日数), ...]"""
        out = []
        for item in ranges or []:
            try:
                date_from, date_to, gap = item
            except (TypeError, ValueError):
                continue
            date_from = str(date_from or "")[:10]
            date_to = str(date_to or "")[:10]
            if date_from and date_to:
                out.append((date_from, date_to, gap))
        self.ranges = out

    def colors_for_date(self, date: str):
        """返回该交易日所在区间的 (背景色, 前景色)；不在任何区间返回 None。"""
        date = str(date or "")[:10]
        if not date:
            return None
        for date_from, date_to, gap in self.ranges:
            if date_from <= date <= date_to:
                try:
                    gap_int = int(float(gap))
                except (TypeError, ValueError):
                    gap_int = None
                return self.GAP_COLORS.get(gap_int, self.DEFAULT_COLORS)
        return None

    def _date_column(self, model) -> int:
        if self._date_col < 0:
            for col in range(model.columnCount()):
                title = str(model.headerData(
                    col, Qt.Orientation.Horizontal) or "")
                if title == self.DATE_TITLE:
                    self._date_col = col
                    break
        return self._date_col

    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)

        if option.state & QStyle.StateFlag.State_Selected:
            return
        if not self.ranges:
            return

        model = index.model()
        col = self._date_column(model)
        if col < 0:
            return

        value = model.index(index.row(), col).data()
        colors = self.colors_for_date(str(value or "")[:10])
        if colors is None:
            return

        bg, fg = colors
        option.backgroundBrush = QBrush(bg)
        option.palette.setColor(QPalette.ColorRole.Text, fg)


class VipRowDelegate(ThresholdColorDelegate):
    """Rise2Limit Inspect 表：已在 VIP 表中 → 整行浅蓝底。"""

    VIP_BG = QColor("#BBDEFB")
    VIP_FG = QColor("#0D47A1")

    def __init__(self, parent=None, vip_codes: set[str] | None = None):
        super().__init__(parent)
        self.vip_codes = vip_codes if vip_codes is not None else set()

    def _is_vip_row(self, index) -> bool:
        if not self.vip_codes:
            return False
        model = index.model()
        col = self._code_column(model)
        if col < 0:
            return False
        value = model.index(index.row(), col).data()
        if value is None:
            return False
        return _code_core(value) in self.vip_codes

    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)

        if option.state & QStyle.StateFlag.State_Selected:
            return
        if not self._is_vip_row(index):
            return

        option.backgroundBrush = QBrush(self.VIP_BG)
        option.palette.setColor(QPalette.ColorRole.Text, self.VIP_FG)


class WeekRiseFocusDelegate(ThresholdColorDelegate):
    """Week Rise 表：
    已在 FocusStock 中 → 整行浅绿底；
    已在 WeekRiseFocusStock 中 → 整行浅蓝底（优先显示）。
    """

    FOCUS_BG = QColor("#C8E6C9")
    FOCUS_FG_NEW = QColor("#1B5E20")

    WEEK_RISE_BG = QColor("#BBDEFB")
    WEEK_RISE_FG = QColor("#0D47A1")

    def __init__(self, parent=None, focused_codes: set[str] | None = None,
                 week_rise_codes: set[str] | None = None):
        super().__init__(parent, focused_codes)
        self.week_rise_codes = (week_rise_codes if week_rise_codes is not None
                                else set())

    def _is_week_rise_row(self, index) -> bool:
        if not self.week_rise_codes:
            return False
        model = index.model()
        col = self._code_column(model)
        if col < 0:
            return False
        value = model.index(index.row(), col).data()
        if value is None:
            return False
        return _code_core(value) in self.week_rise_codes

    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)

        if option.state & QStyle.StateFlag.State_Selected:
            return

        if self._is_week_rise_row(index):
            option.backgroundBrush = QBrush(self.WEEK_RISE_BG)
            option.palette.setColor(QPalette.ColorRole.Text, self.WEEK_RISE_FG)
            return

        if not self._is_focused_row(index):
            return

        option.backgroundBrush = QBrush(self.FOCUS_BG)
        option.palette.setColor(QPalette.ColorRole.Text, self.FOCUS_FG_NEW)


class DeltaRowDelegate(ThresholdColorDelegate):
    """Delta 表：已在 DeltaFocusStock 中的股票整行加浅蓝底色。"""

    FOCUS_BG = QColor("#BBDEFB")
    FOCUS_FG_NEW = QColor("#0D47A1")

    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)

        if option.state & QStyle.StateFlag.State_Selected:
            return
        if not self._is_focused_row(index):
            return

        option.backgroundBrush = QBrush(self.FOCUS_BG)
        option.palette.setColor(QPalette.ColorRole.Text, self.FOCUS_FG_NEW)


class DeltaFlowDelegate(ThresholdColorDelegate):
    """资金流表：符合 Delta 特征的那一行整行加底色（选中行保持系统高亮）。"""

    HIGHLIGHT_BG = QColor("#FFE082")
    HIGHLIGHT_FG = QColor("#4E342E")

    def __init__(self, parent=None, is_highlight=None):
        super().__init__(parent)
        self._is_highlight = is_highlight or (lambda index: False)

    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)

        if option.state & QStyle.StateFlag.State_Selected:
            return
        if not self._is_highlight(index):
            return

        option.backgroundBrush = QBrush(self.HIGHLIGHT_BG)
        option.palette.setColor(QPalette.ColorRole.Text, self.HIGHLIGHT_FG)


class FocusTypeDelegate(QStyledItemDelegate):
    IMPORTANT_BG = QColor("#FFE0B2")
    IMPORTANT_FG = QColor("#8D4E00")
    NORMAL_FG = QColor("#333333")

    def __init__(self, parent=None, type_getter=None):
        super().__init__(parent)
        self._type_getter = type_getter or (lambda index: 0)

    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)

        option.displayAlignment = Qt.AlignmentFlag.AlignCenter

        if option.state & QStyle.StateFlag.State_Selected:
            return

        if self._type_getter(index) == 1:
            option.backgroundBrush = QBrush(self.IMPORTANT_BG)
            option.palette.setColor(QPalette.ColorRole.Text, self.IMPORTANT_FG)
        else:
            option.palette.setColor(QPalette.ColorRole.Text, self.NORMAL_FG)


class FocusTypeRowDelegate(ThresholdColorDelegate):
    """按隐藏列 _focus_type 给整行上色：1 = 重点关注（浅橙底）。"""

    IMPORTANT_BG = QColor("#FFE0B2")
    IMPORTANT_FG = QColor("#8D4E00")

    def __init__(self, parent=None, type_col: int = -1):
        super().__init__(parent)
        self.type_col = int(type_col)

    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)

        if option.state & QStyle.StateFlag.State_Selected:
            return
        if self.type_col < 0:
            return

        model = index.model()
        if model is None or index.row() < 0:
            return

        try:
            raw = model.index(index.row(), self.type_col).data()
            value = int(float(raw)) if raw is not None else 0
        except (TypeError, ValueError):
            value = 0

        if value == 1:
            option.backgroundBrush = QBrush(self.IMPORTANT_BG)
            option.palette.setColor(QPalette.ColorRole.Text, self.IMPORTANT_FG)


class FundFlowQueryModel(QSqlQueryModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.error_text = ""
        self._base_sql = ""
        self._db = None
        self._sort_col = -1
        self._sort_order = Qt.SortOrder.AscendingOrder

    def refresh(self, sql: str, db: QSqlDatabase) -> bool:
        self._base_sql = sql
        self._db = db
        return self._apply_sort()

    def _apply_sort(self) -> bool:
        """按当前排序状态重新执行查询（默认保持 SQL 自带顺序）。"""
        if self._db is None or not self._base_sql:
            return False

        sql = self._base_sql
        if self._sort_col >= 0:
            base = sql.strip()
            if base.endswith(";"):
                base = base[:-1]

            # 去掉原有末尾 ORDER BY（窗口函数里的 ORDER BY 在括号内，rfind 取最后一个即可）
            pos = base.upper().rfind("ORDER BY")
            if pos > 0:
                base = base[:pos].rstrip()

            order = ("DESC" if self._sort_order == Qt.SortOrder.DescendingOrder
                     else "ASC")
            sql = "%s\nORDER BY %d %s, 1 ASC" % (
                base, self._sort_col + 1, order)

        self.setQuery(sql, self._db)
        err = self.lastError()
        if err.isValid():
            self.error_text = err.text()
            return False
        self.error_text = ""
        return True

    def sort(self, column: int, order: Qt.SortOrder = Qt.SortOrder.AscendingOrder):
        if column < 0:
            return
        self._sort_col = int(column)
        self._sort_order = order
        if self._base_sql and self._db is not None:
            self._apply_sort()

    def fetch_all(self):
        guard = 0
        while self.canFetchMore() and guard < 20000:
            self.fetchMore()
            guard += 1


def apply_table_style(view: QTableView, colorize: bool = True,
                      focused_codes: set[str] | None = None):
    view.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    view.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    view.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    view.setAlternatingRowColors(True)
    view.setWordWrap(False)
    view.setShowGrid(False)
    view.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
    view.verticalHeader().setVisible(False)
    view.verticalHeader().setDefaultSectionSize(28)

    header = view.horizontalHeader()
    header.setDefaultAlignment(Qt.AlignmentFlag.AlignCenter)
    header.setHighlightSections(False)
    header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
    header.setStretchLastSection(False)
    header.setMinimumHeight(34)
    font = header.font()
    font.setBold(True)
    header.setFont(font)

    if colorize:
        view.setItemDelegate(ThresholdColorDelegate(view, focused_codes))


# ------------------------- 实时资金流：历史窗口 -------------------------
class RealTimeHistoryDialog(QDialog):
    """某只股票在 IndividuaRealTimeFundFlow_MainForce 中的全部记录，按日期降序。

    默认显示原始快照；勾选后切换为变化量（Delta）：
      - 每个交易日以“当日第一个有数据的时点”为起点显示累计值；
      - 其后各列显示与上一个有值数据的变化量。
    """

    def __init__(self, code: str, name: str, db: QSqlDatabase,
                 meta: dict | None = None, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.code = code
        self.name = name
        self.db = db
        self.meta = meta if meta is not None else _inspect_realtime_table(db)
        self.times: list[str] = list(self.meta.get("times") or []) if self.meta else []
        self.records: list[tuple] = []
        self.has_source = False
        self.has_price = False
        self.has_rise = False
        self._fitted = False

        self.setWindowTitle(
            f"{code} {name} · 实时资金流向历史（{REALTIME_TABLE}）")
        self.resize(1400, 640)

        self.model = QStandardItemModel(0, 0, self)
        self.view = QTableView(self)
        apply_table_style(self.view)
        self.view.setModel(self.model)
        self.view.setItemDelegate(RealTimeFlowDelegate(self.view))

        self.chk_delta = QCheckBox("显示 15 分钟变化量 Delta（相邻时点相减）", self)
        self.chk_delta.setChecked(True)
        self.chk_delta.setToolTip(
            "勾选（默认）：每个交易日以当日第一个有数据的时点为起点显示累计值，\n"
            "其后各列显示与上一个 15 分钟时点的变化量；\n"
            "不勾选：显示每个交易日的原始快照。")
        self.chk_delta.toggled.connect(self._render)

        self.status = QLabel("正在加载…", self)
        self.status.setWordWrap(True)
        self.status.setStyleSheet("color:#555; padding:2px 4px;")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)

        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.addWidget(self.chk_delta)
        top.addStretch(1)

        layout.addLayout(top)
        layout.addWidget(self.view, 1)
        layout.addWidget(self.status)

        QTimer.singleShot(0, self.load)

    # ---------- 数据 ----------
    def load(self):
        meta = self.meta
        if not meta or not meta.get("code") or not self.times:
            self.status.setText(
                f"无法读取 {REALTIME_TABLE} 的结构（表不存在或缺 T#### 列）")
            return

        date_col = meta["date"]
        code_col = meta["code"]
        name_col = meta["name"]
        source_col = meta.get("source")
        price_col = meta.get("price")
        rise_col = meta.get("rise")
        mv_col = meta.get("mv")
        if not date_col:
            self.status.setText(f"{REALTIME_TABLE} 中没有日期列")
            return

        select_cols = [date_col, code_col]
        if name_col:
            select_cols.append(name_col)
        if source_col:
            select_cols.append(source_col)
        if price_col:
            select_cols.append(price_col)
        if rise_col:
            select_cols.append(rise_col)
        if mv_col:
            select_cols.append(mv_col)
        select_cols += self.times

        where = CODE_NORM.format(col='"%s"' % code_col)
        base_sql = 'SELECT %s FROM "%s" WHERE %s %s ORDER BY "%s" DESC' % (
            ", ".join('"%s"' % c for c in select_cols),
            REALTIME_TABLE,
            where,
            "%s",
            date_col)

        core = _code_core(self.code)
        rows: list[list] = []
        try:
            rows = _query_bound(self.db, base_sql % "= ?", [core])
            if not rows:
                rows = _query_bound(self.db, base_sql % "LIKE ?", ["%" + core + "%"])
        except Exception as exc:
            self.status.setText(f"查询失败：{exc}")
            return

        has_name = name_col is not None
        has_source = source_col is not None
        has_price = price_col is not None
        has_rise = rise_col is not None
        has_mv = mv_col is not None
        self.has_source = has_source
        self.has_price = has_price
        self.has_rise = has_rise

        cursor = 2
        name_idx = cursor if has_name else -1
        cursor += 1 if has_name else 0
        source_idx = cursor if has_source else -1
        cursor += 1 if has_source else 0
        price_idx = cursor if has_price else -1
        cursor += 1 if has_price else 0
        rise_idx = cursor if has_rise else -1
        cursor += 1 if has_rise else 0
        mv_idx = cursor if has_mv else -1
        cursor += 1 if has_mv else 0
        time_start = cursor

        def _cell(row, idx):
            return row[idx] if 0 <= idx < len(row) else None

        def _num(row, idx):
            raw = _cell(row, idx)
            try:
                return None if raw is None else float(raw)
            except (TypeError, ValueError):
                return None

        records = []
        for r in rows:
            values = []
            for i in range(len(self.times)):
                raw = _cell(r, time_start + i)
                try:
                    values.append(None if raw is None else float(raw))
                except (TypeError, ValueError):
                    values.append(None)

            date_text = str(r[0])[:10] if r[0] is not None else ""
            records.append((
                date_text,
                r[1] if len(r) > 1 else self.code,
                (_cell(r, name_idx) or ""),
                _num(r, mv_idx),
                (_cell(r, source_idx) or ""),
                _num(r, price_idx),
                _num(r, rise_idx),
                values,
            ))

        self.records = records
        self._render()

    # ---------- 渲染 ----------
    def _render(self, checked=None):
        delta = bool(self.chk_delta.isChecked()) if hasattr(self, "chk_delta") else False

        if not self.times:
            self.model.clear()
            self.status.setText("没有可显示的时间列")
            return

        has_source = bool(getattr(self, "has_source", False))
        has_price = bool(getattr(self, "has_price", False))
        has_rise = bool(getattr(self, "has_rise", False))

        headers = ["交易日", "股票代码", "股票名称", MV_TITLE]
        if has_source:
            headers.append(REALTIME_SOURCE_TITLE)
        if has_price:
            headers.append(REALTIME_PRICE_TITLE)
        if has_rise:
            headers.append(REALTIME_RISE_TITLE)
        if delta:
            headers.append("%s(累计)" % self.times[0])
            headers += ["%s-%s" % (self.times[i], self.times[i - 1])
                        for i in range(1, len(self.times))]
        else:
            headers += list(self.times)

        self.model.clear()
        self.model.setColumnCount(len(headers))
        self.model.setHorizontalHeaderLabels(headers)

        for date, code, name, mv, source, price, rise, values in self.records:
            cells = [date, code, name, _clean_mv(mv)]
            if has_source:
                cells.append(source)
            if has_price:
                cells.append(None if price is None else round(price, 2))
            if has_rise:
                cells.append(None if rise is None else round(rise, 2))
            if delta:
                last = None
                for cur in values:
                    if cur is None:
                        cells.append(None)
                        continue
                    if last is None:
                        # 当日第一个有数据的时点 → 累计值
                        cells.append(round(cur, 2))
                    else:
                        cells.append(round(cur - last, 2))
                    last = cur
            else:
                cells += [None if v is None else round(v, 2) for v in values]

            items = []
            for value in cells:
                item = QStandardItem()
                if value is not None:
                    item.setData(value, Qt.ItemDataRole.DisplayRole)
                item.setEditable(False)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                items.append(item)
            self.model.appendRow(items)

        mode = "15 分钟变化量 Delta（每日起点为累计值）" if delta else "原始快照"

        first = self.records[0][0] if self.records else "-"
        last_date = self.records[-1][0] if self.records else "-"

        skipped_note = ""
        if self.records:
            starts = []
            for _d, _c, _n, _mv, _s, _p, _r, values in self.records:
                idx = next((i for i, v in enumerate(values) if v is not None), None)
                if idx is not None:
                    starts.append(idx)
            if starts and max(starts) > 0:
                latest_base = self.times[max(starts)]
                skipped_note = (
                    f"　部分日期起点晚于 {self.times[0]}（最晚起点 {latest_base}）")

        self.status.setText(
            f"{self.code} {self.name} · {len(self.records)} 条记录"
            f"（{last_date} ~ {first}，日期降序）· 当前显示：{mode}{skipped_note}")

        self._refit()

    def _refit(self):
        if self.model.columnCount() == 0:
            return
        fit_view_to_width(self.view, min_col=70, max_col=200)

    def showEvent(self, event):
        super().showEvent(event)
        if not self._fitted:
            self._fitted = True
            QTimer.singleShot(0, self._refit)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        QTimer.singleShot(0, self._refit)


# ------------------------- 实时资金流面板 -------------------------
class RealTimeFlowPanel(QObject):
    """IndividuaRealTimeFundFlow_MainForce 透视：

       股票代码 | 股票名称 | 来源 | <起点时点>(累计值) | <下一时点>-<起点> | ...
    """

    def __init__(self, view: QTableView, button, db: QSqlDatabase,
                 owner: "Widget" = None, date_label=None, mode: str = "focus"):
        super().__init__(view)
        self.view = view
        self.button = button
        self.db = db
        self.owner = owner
        self.date_label = date_label
        self.mode = mode
        self.trade_date = ""
        self.time_cols: list[str] = []
        self.base_time = ""
        self.meta: dict | None = None
        self.raw_row_count = 0
        self.shown_row_count = 0
        self.orphan_count = 0
        self.duplicate_count = 0
        # 标记状态：与 IndividuaRealTimeFundFlow_MainForce.Concern 同步（0/1），
        # 重启程序后从库中恢复，因此同一天只需标记一次。
        self.marked_codes: set[str] = set()
        self.has_concern = False

        # VIP 股票集合（由 Widget 维护，就地更新）
        self.vip_codes: set[str] = (
            owner.vip_codes
            if owner is not None and hasattr(owner, "vip_codes")
            else set()
        )

        # 重点关注集合（四个关注表中 FocusType = 1 的股票，由 Widget 维护）
        self.important_codes: set[str] = (
            owner.important_codes
            if owner is not None and hasattr(owner, "important_codes")
            else set()
        )

        self.model = QStandardItemModel(0, 0, self)
        apply_table_style(view)
        view.setModel(self.model)
        view.setItemDelegate(
            RealTimeFlowDelegate(view,
                                 marked_codes=self.marked_codes,
                                 important_codes=self.important_codes))

        view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        view.customContextMenuRequested.connect(self._show_context_menu)

        if button is not None:
            if not str(button.text()).strip():
                button.setText("Refresh")
            button.clicked.connect(self.load)
            button.setToolTip("重新从 %s 读取当前交易日的实时资金流" % REALTIME_TABLE)

        self._fit_timer = QTimer(self)
        self._fit_timer.setSingleShot(True)
        self._fit_timer.setInterval(60)
        self._fit_timer.timeout.connect(self._refit)
        view.installEventFilter(self)

        self.load()

    # ---------- 当前交易日 ----------
    def _resolve_trade_date(self, date_col: str) -> str:
        if not date_col:
            return ""

        today = QDate.currentDate().toString(Qt.DateFormat.ISODate)
        sql = ('SELECT MAX("%s") FROM "%s" WHERE "%s" <= ?'
               % (date_col, REALTIME_TABLE, date_col))
        try:
            rows = _query_bound(self.db, sql, [today])
        except Exception:
            rows = []

        value = rows[0][0] if rows and rows[0] else None

        if value is None:
            try:
                rows = _query_rows(
                    self.db,
                    'SELECT MAX("%s") FROM "%s"' % (date_col, REALTIME_TABLE))
            except Exception:
                return ""
            value = rows[0][0] if rows and rows[0] else None

        return "" if value is None else str(value)[:10]

    # ---------- 去重 / 孤儿行 / 日期标签 ----------
    def _allowed_codes(self):
        """返回允许显示的代码集合。

        - focus 模式：四个关注表当前包含的代码并集；全为空时返回 None（不做过滤）。
        - vip 模式：VIP 表中的代码集合（可能为空集合，表示全部过滤掉）。
        """
        if self.mode == "vip":
            return set(self.vip_codes)

        owner = self.owner
        if owner is None:
            return None

        allowed: set[str] = set()
        for name in ("focused_codes", "rise_focus_codes",
                     "drop_focus_codes", "delta_focus_codes",
                     "week_rise_focus_codes"):
            value = getattr(owner, name, None)
            if value:
                allowed |= set(value)

        return allowed or None

    def _load_focus_dates(self) -> dict[str, str]:
        """每个股票在四个关注表中的 FocusDate，多表时取离今天最近（最大）的日期。"""
        dates: dict[str, str] = {}

        for table in FOCUS_DATE_TABLES:
            try:
                rows = _query_rows(
                    self.db, 'SELECT "StockCode", "FocusDate" FROM "%s"' % table)
            except Exception:
                continue

            for r in rows:
                if not r or len(r) < 2 or r[0] is None or r[1] is None:
                    continue
                core = _code_core(r[0])
                if not core:
                    continue
                value = str(r[1])[:10]
                if not value:
                    continue
                if core not in dates or value > dates[core]:
                    dates[core] = value

        return dates

    def _load_vip_dates(self) -> dict[str, str]:
        """VIP 表中每个股票的 FocusDate，多行时取离今天最近（最大）的日期。"""
        dates: dict[str, str] = {}
        try:
            rows = _query_rows(
                self.db,
                'SELECT "StockCode", "FocusDate" FROM "%s"' % VIP_TABLE)
        except Exception:
            return dates

        for r in rows:
            if not r or len(r) < 2 or r[0] is None or r[1] is None:
                continue
            core = _code_core(r[0])
            if not core:
                continue
            value = str(r[1])[:10]
            if not value:
                continue
            if core not in dates or value > dates[core]:
                dates[core] = value

        return dates

    @staticmethod
    def _non_null_count(values) -> int:
        return sum(1 for v in values if v is not None)

    def _filter_rows(self, raw_rows: list[tuple]):
        """按归一化代码去重，并过滤掉不在任何关注表中的行。

        返回 (保留的行, 孤儿行数, 重复行数)。
        重复时保留时点数据更完整的一行。
        """
        allowed = self._allowed_codes()
        kept: dict[str, tuple] = {}
        orphans = 0
        duplicates = 0

        for item in raw_rows:
            core = _code_core(item[0])
            if not core:
                orphans += 1
                continue
            if allowed is not None and core not in allowed:
                orphans += 1
                continue

            prev = kept.get(core)
            if prev is None:
                kept[core] = item
                continue

            duplicates += 1
            if self._non_null_count(item[6]) > self._non_null_count(prev[6]):
                kept[core] = item

        return list(kept.values()), orphans, duplicates

    def _update_date_label(self, trade_date: str):
        if self.date_label is None:
            return

        if not trade_date:
            self.date_label.setText("交易日：-")
            return

        today = QDate.currentDate().toString(Qt.DateFormat.ISODate)
        if trade_date == today:
            note = "（今日）"
        else:
            note = f"（今日 {today} 暂无数据，当前显示上一交易日）"

        stats = ""
        if self.raw_row_count:
            stats = f"　显示 {self.shown_row_count}/{self.raw_row_count} 行"
            if self.orphan_count:
                stats += f"，过滤孤儿 {self.orphan_count} 行"
            if self.duplicate_count:
                stats += f"，去重 {self.duplicate_count} 行"

        self.date_label.setText(f"交易日：{trade_date} {note}{stats}")

    # ---------- 数据加载 ----------
    def _clear_stats(self):
        self.raw_row_count = 0
        self.shown_row_count = 0
        self.orphan_count = 0
        self.duplicate_count = 0

    def load(self):
        previous_row = self.view.currentIndex().row()

        meta = _inspect_realtime_table(self.db)
        self.meta = meta

        if meta is None:
            self.time_cols = []
            self.base_time = ""
            self._clear_stats()
            self._render([], [])
            self._update_date_label("")
            self.view.setToolTip(
                f"读取表结构失败：{REALTIME_TABLE}（表可能不存在）")
            return

        if not meta["code"] or not meta["times"]:
            self.time_cols = []
            self.base_time = ""
            self._clear_stats()
            self._render([], [])
            self._update_date_label("")
            self.view.setToolTip(
                f"{REALTIME_TABLE} 缺少代码列或时间列（T####）")
            return

        trade_date = self._resolve_trade_date(meta["date"])
        if not trade_date:
            self.time_cols = []
            self.base_time = ""
            self._clear_stats()
            self._render([], [])
            self._update_date_label("")
            self.view.setToolTip(f"{REALTIME_TABLE} 中没有可用数据")
            return

        times = meta["times"]
        has_name = meta["name"] is not None
        has_source = meta.get("source") is not None
        has_price = meta.get("price") is not None
        has_rise = meta.get("rise") is not None
        has_concern = meta.get("concern") is not None
        has_mv = meta.get("mv") is not None
        self.has_concern = has_concern

        select_cols = [meta["code"]]
        if has_name:
            select_cols.append(meta["name"])
        if has_source:
            select_cols.append(meta["source"])
        if has_price:
            select_cols.append(meta["price"])
        if has_rise:
            select_cols.append(meta["rise"])
        if has_concern:
            select_cols.append(meta["concern"])
        if has_mv:
            select_cols.append(meta["mv"])
        select_cols += times

        sql = 'SELECT %s FROM "%s" WHERE "%s" = ?' % (
            ", ".join('"%s"' % c for c in select_cols),
            REALTIME_TABLE,
            meta["date"])

        try:
            rows = _query_bound(self.db, sql, [trade_date])
        except Exception as exc:
            self.time_cols = []
            self.base_time = ""
            self._clear_stats()
            self._render([], [])
            self._update_date_label("")
            self.view.setToolTip(f"查询实时资金流失败：{exc}")
            return

        # 先解析成 (代码, 名称, 来源, 价格, 涨幅, 关注标记, [各时点原始值])
        cursor = 1
        name_idx = cursor if has_name else -1
        cursor += 1 if has_name else 0
        source_idx = cursor if has_source else -1
        cursor += 1 if has_source else 0
        price_idx = cursor if has_price else -1
        cursor += 1 if has_price else 0
        rise_idx = cursor if has_rise else -1
        cursor += 1 if has_rise else 0
        concern_idx = cursor if has_concern else -1
        cursor += 1 if has_concern else 0
        mv_idx = cursor if has_mv else -1
        cursor += 1 if has_mv else 0
        time_start = cursor

        def _cell(row, idx):
            return row[idx] if 0 <= idx < len(row) else None

        def _num(row, idx):
            raw = _cell(row, idx)
            try:
                return None if raw is None else float(raw)
            except (TypeError, ValueError):
                return None

        def _concern(row):
            raw = _cell(row, concern_idx)
            try:
                return 0 if raw is None else int(float(raw))
            except (TypeError, ValueError):
                return 0

        raw_rows: list[tuple] = []
        for r in rows:
            values = []
            for i in range(len(times)):
                raw = _cell(r, time_start + i)
                try:
                    values.append(None if raw is None else float(raw))
                except (TypeError, ValueError):
                    values.append(None)
            raw_rows.append((
                r[0],
                (_cell(r, name_idx) or ""),
                (_cell(r, source_idx) or ""),
                _num(r, price_idx),
                _num(r, rise_idx),
                _concern(r),
                values,
                _num(r, mv_idx),
            ))

        # 去重（同一代码的不同写法只保留一行）+ 过滤已不在任何关注表的孤儿行
        self.raw_row_count = len(raw_rows)
        raw_rows, orphans, duplicates = self._filter_rows(raw_rows)
        self.orphan_count = orphans
        self.duplicate_count = duplicates
        self.shown_row_count = len(raw_rows)

        # Focus / VIP 页：取各股票最近的 FocusDate，并按其降序排列（日期相同的保持原顺序）
        show_date = True
        focus_dates: dict[str, str] = {}
        if self.mode == "vip":
            focus_dates = self._load_vip_dates()
        else:
            focus_dates = self._load_focus_dates()
        raw_rows.sort(
            key=lambda item: focus_dates.get(_code_core(item[0]), ""),
            reverse=True)

        # 从库中的 Concern 恢复标记状态（同一天只需标记一次，重启仍可见）
        restored = {
            _code_core(row[0])
            for row in raw_rows
            if row[5] == 1 and _code_core(row[0])
        }
        self.marked_codes.clear()
        self.marked_codes.update(restored)

        # 起点：最早有数据的时点（T0945 没数据就自动退到 T1000 / T1015 …）
        start = _first_observed_index(
            [v for (_c, _n, _s, _p, _r, _m, v, _mv) in raw_rows])
        used_times = list(times[start:]) or list(times)
        if not used_times:
            start = 0
            used_times = list(times)

        headers = [ROW_NO_TITLE, REALTIME_CODE_TITLE]
        if has_name:
            headers.append(REALTIME_NAME_TITLE)
        headers.append(MV_TITLE)
        if show_date:
            headers.append(FOCUS_DATE_TITLE)
        if has_source:
            headers.append(REALTIME_SOURCE_TITLE)
        if has_price:
            headers.append(REALTIME_PRICE_TITLE)
        if has_rise:
            headers.append(REALTIME_RISE_TITLE)
        headers.append(used_times[0])
        for i in range(1, len(used_times)):
            headers.append("%s-%s" % (used_times[i], used_times[i - 1]))

        data = []
        for seq, (code, name, source, price, rise, _concern, values, mv) in enumerate(
                raw_rows, start=1):
            cells = [seq, code]
            if has_name:
                cells.append(name)
            cells.append(_clean_mv(mv))
            if show_date:
                cells.append(focus_dates.get(_code_core(code), ""))
            if has_source:
                cells.append(source)
            if has_price:
                cells.append(None if price is None else round(price, 2))
            if has_rise:
                cells.append(None if rise is None else round(rise, 2))

            last = None
            for cur in values[start: start + len(used_times)]:
                if cur is None:
                    cells.append(None)
                    continue
                if last is None:
                    # 该行第一个有值的时点：显示累计值
                    cells.append(round(cur, 2))
                else:
                    cells.append(round(cur - last, 2))
                last = cur

            while len(cells) < len(headers):
                cells.append(None)
            data.append(tuple(cells))

        self.time_cols = used_times
        self.base_time = used_times[0]
        self.trade_date = trade_date
        self._render(headers, data)

        # 刷新/删除后保持原来的行号位置（删除末行时自动回退到新的末行）
        if self.model.rowCount() > 0:
            target = previous_row if previous_row >= 0 else 0
            self.view.selectRow(min(target, self.model.rowCount() - 1))

        skipped = times[:start]
        skip_note = ""
        if skipped:
            skip_note = f"（{'、'.join(skipped)} 当日无数据，已自动跳过）"

        self._update_date_label(trade_date)

        filter_note = ""
        if self.orphan_count:
            filter_note += f"；已过滤 {self.orphan_count} 行（不在任何关注表中）"
        if self.duplicate_count:
            filter_note += f"；已合并 {self.duplicate_count} 行重复代码"

        if self.mode == "vip":
            date_note = (
                f"；{FOCUS_DATE_TITLE}取该股票在 {VIP_TABLE} 表中最近的日期，"
                f"并按此日期降序排列")
        else:
            date_note = (
                f"；{FOCUS_DATE_TITLE}取该股票在 FocusStock / Rise2LimitFocusStock / "
                f"Drop2LimitFocusStock / DeltaFocusStock / WeekRiseFocusStock "
                f"中最近的日期，并按此日期降序排列")

        self.view.setToolTip(
            f"{REALTIME_TABLE} · 交易日 {trade_date}：{len(data)} 行；"
            f"起点 {self.base_time} 显示累计值{skip_note}，"
            f"其后 {max(len(used_times) - 1, 0)} 列为相邻时点变化量（Delta）；"
            f"某行若前面时点缺数据，该行第一个有值的列显示累计值；"
            f"“{REALTIME_PRICE_TITLE}”“{REALTIME_RISE_TITLE}”为抓取程序写入的实时价格与涨幅；"
            f"“{REALTIME_SOURCE_TITLE}”列 = 该股票被哪些关注表收录"
            f"{date_note}"
            f"{filter_note}；"
            f"右键可查看资金流向或实时流向历史")

    def _render(self, headers: list[str], rows: list[tuple]):
        self.model.clear()
        if headers:
            self.model.setColumnCount(len(headers))
            self.model.setHorizontalHeaderLabels(headers)
        else:
            self.model.setColumnCount(0)

        source_col = (headers.index(REALTIME_SOURCE_TITLE)
                      if REALTIME_SOURCE_TITLE in headers else -1)

        for row in rows:
            items = []
            for col, value in enumerate(row):
                item = QStandardItem()
                if value is not None:
                    item.setData(value, Qt.ItemDataRole.DisplayRole)
                item.setEditable(False)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if col == source_col and value:
                    item.setToolTip(str(value))
                items.append(item)
            if items:
                self.model.appendRow(items)

        self._refit()

    # ---------- 右键菜单 ----------
    def _row_code_name(self, row: int):
        """按表头标题取代码与名称，列顺序变化（例如新增行号列）也不会错位。"""
        model = self.model
        if row < 0 or model.columnCount() == 0:
            return "", ""

        code = ""
        name = ""
        for col in range(model.columnCount()):
            title = str(model.headerData(
                col, Qt.Orientation.Horizontal, Qt.ItemDataRole.DisplayRole) or "")
            if title == REALTIME_CODE_TITLE:
                value = model.index(row, col).data()
                code = "" if value is None else str(value)
            elif title == REALTIME_NAME_TITLE:
                value = model.index(row, col).data()
                name = "" if value is None else str(value)

        return code, name

    def _row_source(self, row: int) -> str:
        """读取当前行“来源”列的文本。"""
        model = self.model
        if row < 0 or model.columnCount() == 0:
            return ""
        for col in range(model.columnCount()):
            title = str(model.headerData(
                col, Qt.Orientation.Horizontal, Qt.ItemDataRole.DisplayRole) or "")
            if title == REALTIME_SOURCE_TITLE:
                value = model.index(row, col).data()
                return "" if value is None else str(value)
        return ""

    # ---------- 关注标记（写入 Concern 字段，重启后仍保留） ----------
    def is_marked(self, code: str) -> bool:
        core = _code_core(code)
        return bool(core) and core in self.marked_codes

    def _db_concern(self, code: str) -> int:
        """读取该股票在当前交易日的 Concern 真值（0/1）。"""
        core = _code_core(code)
        if not core or not self.trade_date or not self.has_concern:
            return 0

        try:
            rows = _query_bound(
                self.db,
                'SELECT "Concern" FROM "%s" WHERE "TradeDate" = ? AND %s = ?'
                % (REALTIME_TABLE, CODE_NORM.format(col='"StockCode"')),
                [self.trade_date, core])
        except Exception:
            return 0

        value = rows[0][0] if rows and rows[0] else None
        try:
            return int(float(value))
        except (TypeError, ValueError):
            return 0

    def _is_marked_row(self, code: str) -> bool:
        core = _code_core(code)
        if not core:
            return False
        return (core in self.marked_codes
                or core in self.important_codes
                or self._db_concern(core) == 1)

    def _set_concern(self, codes: list[str], value: int) -> int:
        """把若干股票在当前交易日的 Concern 设为 value。

        返回受影响行数；-1 表示写库失败；0 表示没有可写库/没有 Concern 列。
        """
        date = str(self.trade_date or "").strip()
        if not date or not self.has_concern:
            return 0

        owner = self.owner
        ensure = getattr(owner, "_ensure_write_db", None) if owner is not None else None
        if not callable(ensure):
            return -1
        try:
            db = ensure()
        except Exception:
            db = None
        if db is None:
            return -1

        sql = ('UPDATE "%s" SET "Concern" = ? WHERE "TradeDate" = ? AND %s = ?'
               % (REALTIME_TABLE, CODE_NORM.format(col='"StockCode"')))

        total = 0
        for code in codes:
            core = _code_core(code)
            if not core:
                continue

            query = QSqlQuery(db)
            query.prepare(sql)
            query.addBindValue(int(value))
            query.addBindValue(date)
            query.addBindValue(core)
            ok = query.exec()
            affected = query.numRowsAffected() if ok else 0
            query.finish()

            if not ok:
                return -1
            total += max(int(affected or 0), 0)

        return total

    def toggle_mark(self, code: str, source_text: str = "",
                    mark: bool | None = None) -> bool:
        """切换标记状态：写 Concern，同时把该股票在各关注表中的 FocusType 置 1/0。

        mark 为 None 时按当前状态取反；为 True/False 时强制标记/取消标记。
        已因 FocusType = 1 显示重点关注颜色时，同样视为“已标记”。
        """
        core = _code_core(code)
        if not core:
            return False

        if mark is None:
            marked = not self._is_marked_row(core)
        else:
            marked = bool(mark)

        if self.has_concern:
            affected = self._set_concern([core], 1 if marked else 0)
            if affected < 0:
                QMessageBox.warning(
                    self.view, "标记失败",
                    f"无法更新 {REALTIME_TABLE} 的 Concern 字段，"
                    "本次标记状态未改变。")
                return self._is_marked_row(core)

        if self.owner is not None:
            try:
                if marked:
                    # 标记：把来源表中的 FocusType 置 1（重点关注）
                    if source_text:
                        self.owner.set_focus_type_in_sources(
                            core, source_text, 1)
                else:
                    # 取消标记：四个关注表中该股票的 FocusType 全部置 0
                    self.owner.clear_focus_type_for_code(core)
            except Exception:
                pass

        if marked:
            self.marked_codes.add(core)
        else:
            self.marked_codes.discard(core)

        # 选中态的系统高亮会盖住标记色，切完标记后取消选中让颜色立即可见
        self.view.clearSelection()
        self.view.viewport().update()
        return marked

    def clear_marks(self):
        """清除当前交易日的全部标记（同时把 Concern 置 0）。"""
        if not self.marked_codes:
            return

        codes = list(self.marked_codes)
        if self.has_concern:
            self._set_concern(codes, 0)

        self.marked_codes.clear()
        self.view.clearSelection()
        self.view.viewport().update()

    def _show_context_menu(self, pos):
        index = self.view.indexAt(pos)
        if not index.isValid():
            return

        code, name = self._row_code_name(index.row())
        if not code:
            return

        self.view.selectRow(index.row())
        owner = self.owner

        menu = QMenu(self.view)

        act_flow = menu.addAction("查看资金流向（XQ / DC / THS）")
        act_flow.setData("flow")
        act_flow.setEnabled(owner is not None)

        act_history = menu.addAction("查看实时流向历史")
        act_history.setData("history")
        act_history.setEnabled(owner is not None)

        is_vip_mode = self.mode == "vip"

        if not is_vip_mode:
            is_marked = self._is_marked_row(code)

            act_mark = menu.addAction("取消标记" if is_marked else "标记")
            act_mark.setData("toggle_mark")
            act_mark.setToolTip(
                "取消标记：把该股票在各关注表中的 FocusType 置 0"
                if is_marked else
                "标记：写入 Concern 字段，并把来源表中的 FocusType 置 1")

        in_vip = _code_core(code) in self.vip_codes
        if is_vip_mode:
            act_vip = menu.addAction("Remove from VIP")
            act_vip.setData("remove_vip")
            act_vip.setEnabled(owner is not None and in_vip)
        else:
            act_vip = menu.addAction("已在 VIP 中" if in_vip else "Add to VIP")
            act_vip.setData("add_vip")
            act_vip.setEnabled(owner is not None and not in_vip)

        if not is_vip_mode:
            menu.addSeparator()

            act_source = menu.addAction("按关注表重算来源（Source）")
            act_source.setData("source")
            act_source.setEnabled(owner is not None)

            menu.addSeparator()

            source_text = self._row_source(index.row())
            act_remove = menu.addAction("删除（从来源关注表中移除）")
            act_remove.setData("remove_source")
            act_remove.setEnabled(owner is not None and bool(source_text))
            if not source_text:
                act_remove.setToolTip("该行“来源”为空，没有可删除的关注表记录")

        menu.addSeparator()

        act_copy = menu.addAction("复制股票代码")
        act_copy.setData("copy")

        chosen = menu.exec(self.view.viewport().mapToGlobal(pos))
        if chosen is None:
            return

        action = chosen.data()
        if action == "flow" and owner is not None:
            owner.show_stock_flow(code, name)
        elif action == "history" and owner is not None:
            owner.show_realtime_history(code, name)
        elif action == "toggle_mark":
            self.toggle_mark(code, self._row_source(index.row()))
        elif action == "add_vip" and owner is not None:
            owner.add_to_vip(code, name)
        elif action == "remove_vip" and owner is not None:
            owner.remove_from_vip(code, name)
        elif action == "source" and owner is not None:
            owner.rebuild_realtime_sources(self.trade_date)
        elif action == "remove_source" and owner is not None:
            owner.remove_from_sources(code, name, self._row_source(index.row()))
        elif action == "copy":
            QApplication.clipboard().setText(code)

    def _refit(self):
        if self.model.columnCount() == 0:
            return
        fit_view_to_width(self.view, min_col=70, max_col=200)

        for col in range(self.model.columnCount()):
            title = str(self.model.headerData(
                col, Qt.Orientation.Horizontal, Qt.ItemDataRole.DisplayRole) or "")
            if title == ROW_NO_TITLE:
                self.view.setColumnWidth(col, 56)
                break

    def eventFilter(self, obj, event):
        if obj is self.view and event.type() == QEvent.Type.Resize:
            self._fit_timer.start()
        return super().eventFilter(obj, event)


# ------------------------- Week Rise 面板 -------------------------
class WeekRisePanel(QObject):
    """筛选“连续 N 周上涨 + 连续 M 月上涨 + 近 5 日主力净流入 ≥ X”的股票。

    统计基准为“上一交易日”（严格早于今天的最新交易日），
    数据来源 IndividualFundFlow_DC。
    """

    BASE_HEADERS = ["行号", "股票代码", "股票名称", MV_TITLE,
                    "最新价", "近5日净流入(万元)"]
    FLOW_HEADERS = ["交易日", "收盘价", "涨幅(%)",
                    "主力资金流入XQ(万元)", "主力资金流入DC(万元)",
                    "主力资金流入THS(万元)"]
    FLOW_DAYS = 40

    COL_CODE, COL_NAME = 1, 2

    def __init__(self, view: QTableView, view_flow: QTableView,
                 db: QSqlDatabase, owner: "Widget" = None):
        super().__init__(view)
        self.view = view
        self.view_flow = view_flow
        self.db = db
        self.owner = owner
        self.anchor = ""
        self.weeks = WEEK_RISE_DEFAULT
        self.months = MONTH_RISE_DEFAULT
        self.net_min = NET_INFLOW_DEFAULT
        self.flow_cutoff = None

        self.model = QStandardItemModel(0, 0, self)
        self.model_flow = QStandardItemModel(0, len(self.FLOW_HEADERS), self)
        self.model_flow.setHorizontalHeaderLabels(self.FLOW_HEADERS)

        # 与 FocusStock / WeekRiseFocusStock 共享同一集合（Widget 内部就地更新），用于整行标记
        self.focused_codes: set[str] = (
            owner.focused_codes
            if owner is not None and hasattr(owner, "focused_codes")
            else set()
        )
        self.week_rise_focus_codes: set[str] = (
            owner.week_rise_focus_codes
            if owner is not None and hasattr(owner, "week_rise_focus_codes")
            else set()
        )

        apply_table_style(view)
        apply_table_style(view_flow)
        view.setModel(self.model)
        view_flow.setModel(self.model_flow)
        view.setItemDelegate(
            WeekRiseFocusDelegate(view, self.focused_codes,
                                  self.week_rise_focus_codes))

        view.selectionModel().currentRowChanged.connect(self._on_current_changed)

        view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        view.customContextMenuRequested.connect(self._show_context_menu)

        self._fit_timer = QTimer(self)
        self._fit_timer.setSingleShot(True)
        self._fit_timer.setInterval(60)
        self._fit_timer.timeout.connect(self._refit)
        view.installEventFilter(self)
        view_flow.installEventFilter(self)

        self.refresh()

    # ---------- 设置读取 ----------
    def _read_int(self, key: str, default: int) -> int:
        raw = _read_setting(self.db, key)
        try:
            value = int(round(float(raw))) if raw is not None else int(default)
        except (TypeError, ValueError):
            value = int(default)
        return max(1, value)

    def _read_float(self, key: str, default: float) -> float:
        raw = _read_setting(self.db, key)
        try:
            return float(raw) if raw is not None else float(default)
        except (TypeError, ValueError):
            return float(default)

    # ---------- 基准日 ----------
    def _resolve_anchor(self) -> str:
        today = QDate.currentDate().toString(Qt.DateFormat.ISODate)
        try:
            rows = _query_bound(
                self.db,
                'SELECT MAX("TradeDate") FROM "IndividualFundFlow_DC" '
                'WHERE "TradeDate" < ?', [today])
            value = rows[0][0] if rows and rows[0] else None
            if value is None:
                rows = _query_rows(
                    self.db,
                    'SELECT MAX("TradeDate") FROM "IndividualFundFlow_DC"')
                value = rows[0][0] if rows and rows[0] else None
        except Exception:
            return ""
        return "" if value is None else str(value)[:10]

    # ---------- 周期分组 ----------
    @staticmethod
    def _week_key(iso: str):
        try:
            d = _date.fromisoformat(iso)
        except ValueError:
            return None
        year, week, _weekday = d.isocalendar()
        return year, week

    @staticmethod
    def _month_key(iso: str):
        try:
            d = _date.fromisoformat(iso)
        except ValueError:
            return None
        return d.year, d.month

    @staticmethod
    def _last_changes(series: list[tuple[str, float]], count: int):
        """series 为 [(日期, 收盘价)] 升序；返回最近 count 期的环比涨幅（最近在前）。"""
        if count <= 0 or len(series) < count + 1:
            return None

        changes = []
        for i in range(len(series) - 1, len(series) - 1 - count, -1):
            prev_price = series[i - 1][1]
            cur_price = series[i][1]
            if prev_price is None or cur_price is None or prev_price <= 0:
                return None
            changes.append((cur_price - prev_price) * 100.0 / prev_price)
        return changes

    # ---------- 筛选 ----------
    def refresh(self):
        self.weeks = min(self._read_int(WEEK_RISE_KEY, WEEK_RISE_DEFAULT),
                         WEEK_RISE_MAX_WEEKS)
        self.months = min(self._read_int(MONTH_RISE_KEY, MONTH_RISE_DEFAULT),
                          WEEK_RISE_MAX_MONTHS)
        self.net_min = self._read_float(NET_INFLOW_KEY, NET_INFLOW_DEFAULT)

        anchor = self._resolve_anchor()
        self.anchor = anchor
        if not anchor:
            self._render([], [])
            self._render_flow([])
            self.view.setToolTip("IndividualFundFlow_DC 表为空")
            return

        anchor_q = QDate.fromString(anchor, Qt.DateFormat.ISODate)
        cutoff = anchor_q.addDays(
            -(self.weeks * 7 + self.months * 31 + 45)).toString(
                Qt.DateFormat.ISODate)

        # 最近 NET_INFLOW_DAYS 个交易日（含基准日）
        try:
            day_rows = _query_bound(
                self.db,
                'SELECT DISTINCT "TradeDate" FROM "IndividualFundFlow_DC" '
                'WHERE "TradeDate" <= ? ORDER BY "TradeDate" DESC LIMIT ?',
                [anchor, int(NET_INFLOW_DAYS)])
        except Exception as exc:
            self._render([], [])
            self._render_flow([])
            self.view.setToolTip(f"读取交易日失败：{exc}")
            return

        recent_days = [str(r[0])[:10] for r in day_rows if r and r[0] is not None]
        if not recent_days:
            self._render([], [])
            self._render_flow([])
            self.view.setToolTip(f"{anchor} 之前没有交易日数据")
            return

        # 右侧资金流：截至基准日的最近 FLOW_DAYS 个交易日
        try:
            flow_rows = _query_bound(
                self.db,
                'SELECT DISTINCT "TradeDate" FROM "IndividualFundFlow_DC" '
                'WHERE "TradeDate" <= ? ORDER BY "TradeDate" DESC LIMIT ?',
                [anchor, int(self.FLOW_DAYS)])
            self.flow_cutoff = (str(flow_rows[-1][0])[:10]
                                if flow_rows else anchor)
        except Exception:
            self.flow_cutoff = anchor

        sql = (
            'SELECT "TradeDate", "StockCode", "StockName", "Price", '
            '"FundFlow_MainForce", "MV" FROM "IndividualFundFlow_DC" '
            'WHERE "TradeDate" >= ? AND "TradeDate" <= ? '
            'ORDER BY "StockCode", "TradeDate"'
        )
        try:
            rows = _query_bound(self.db, sql, [cutoff, anchor])
        except Exception as exc:
            self._render([], [])
            self._render_flow([])
            self.view.setToolTip(f"查询失败：{exc}")
            return

        recent_set = set(recent_days)

        by_code: dict[str, list[tuple]] = {}
        for r in rows:
            date_text = str(r[0])[:10] if r[0] is not None else ""
            if not date_text:
                continue
            core = _code_core(r[1])
            if not core:
                continue
            by_code.setdefault(core, []).append(
                (date_text, str(r[1]), r[2] or "", r[3], r[4],
                 r[5] if len(r) > 5 else None))

        results = []
        for core, points in by_code.items():
            points.sort(key=lambda p: p[0])

            if points[-1][0] != anchor:
                continue          # 基准日没有交易（停牌等），跳过

            price_anchor = points[-1][3]
            try:
                price_anchor = float(price_anchor)
            except (TypeError, ValueError):
                continue
            if price_anchor <= 0:
                continue

            weekly: dict[tuple, tuple] = {}
            monthly: dict[tuple, tuple] = {}
            flow_by_date: dict[str, float] = {}

            for day, _raw, _name, price, flow, _mv in points:
                try:
                    price_value = float(price)
                except (TypeError, ValueError):
                    price_value = None

                wk = self._week_key(day)
                if wk is not None and price_value is not None:
                    weekly[wk] = (day, price_value)

                mk = self._month_key(day)
                if mk is not None and price_value is not None:
                    monthly[mk] = (day, price_value)

                try:
                    flow_by_date[day] = float(flow or 0.0)
                except (TypeError, ValueError):
                    flow_by_date[day] = 0.0

            week_series = [weekly[k] for k in sorted(weekly)]
            month_series = [monthly[k] for k in sorted(monthly)]

            week_changes = self._last_changes(week_series, self.weeks)
            if week_changes is None or any(c <= 0 for c in week_changes):
                continue

            month_changes = self._last_changes(month_series, self.months)
            if month_changes is None or any(c <= 0 for c in month_changes):
                continue

            net_sum = sum(flow_by_date.get(d, 0.0) for d in recent_days)
            if net_sum < self.net_min:
                continue

            results.append((
                points[-1][1], points[-1][2], points[-1][5] if len(points[-1]) > 5 else None,
                price_anchor, net_sum,
                week_changes, month_changes,
            ))

        results.sort(key=lambda item: item[4], reverse=True)

        headers = list(self.BASE_HEADERS) + [
            "周涨幅%d" % i for i in range(1, self.weeks + 1)]

        data = []
        for seq, (code, name, mv, price, net_sum, week_changes, _m) in enumerate(
                results, start=1):
            values = [seq, code, name, _clean_mv(mv),
                      round(price, 2), round(net_sum, 2)]
            values += [round(c, 2) for c in week_changes]
            data.append(tuple(values))

        self._render(headers, data)
        self.view.setToolTip(
            f"基准日 {anchor}（上一交易日）；条件：连续 {self.weeks} 周上涨、"
            f"连续 {self.months} 月上涨、近 {NET_INFLOW_DAYS} 日主力净流入 ≥ "
            f"{self.net_min:g} 万元；命中 {len(data)} 只；"
            f"周涨幅1 = 最近一周（截至 {anchor}）的环比涨幅")

        if self.model.rowCount() > 0:
            self.view.selectRow(0)
        else:
            self._render_flow([])

    # ---------- 右侧资金流 ----------
    def _current_code(self) -> str:
        index = self.view.currentIndex()
        if not index.isValid():
            return ""
        code = self.model.index(index.row(), self.COL_CODE).data()
        return "" if code is None else str(code)

    def _on_current_changed(self, current, previous):
        if not current.isValid():
            self._render_flow([])
            return
        code = self.model.index(current.row(), self.COL_CODE).data()
        self._load_flow("" if code is None else str(code))

    def _load_flow(self, code: str):
        if not code or not self.flow_cutoff:
            self._render_flow([])
            return

        cutoff = str(self.flow_cutoff)[:10]
        try:
            sources = _load_flow_sources(self.db, code)
        except Exception as exc:
            self._render_flow([])
            self.view_flow.setToolTip(f"查询资金流失败：{exc}")
            return

        for table in sources:
            sources[table] = [r for r in sources[table]
                              if str(r[0])[:10] >= cutoff]

        merged, counts, _matched = _merge_flows(sources, code)
        rows = [(m[0], m[3], m[4], m[5], m[6], m[7]) for m in merged]
        self._render_flow(rows)
        self.view_flow.setToolTip(
            f"{code} 最近 {self.FLOW_DAYS} 个交易日（{cutoff} 起）资金流："
            f"{len(rows)} 行（XQ {counts['XQ']} / DC {counts['DC']} / THS {counts['THS']}）")

    def _render_flow(self, rows: list[tuple]):
        self.model_flow.removeRows(0, self.model_flow.rowCount())
        for values in rows:
            items = []
            for value in values:
                item = QStandardItem()
                if value is not None:
                    item.setData(value, Qt.ItemDataRole.DisplayRole)
                item.setEditable(False)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                items.append(item)
            self.model_flow.appendRow(items)

        self.view_flow.viewport().update()
        self._refit()

    # ---------- 渲染 ----------
    def _render(self, headers: list[str], rows: list[tuple]):
        self.model.clear()
        if headers:
            self.model.setColumnCount(len(headers))
            self.model.setHorizontalHeaderLabels(headers)
        else:
            self.model.setColumnCount(0)

        for row in rows:
            items = []
            for value in row:
                item = QStandardItem()
                if value is not None:
                    item.setData(value, Qt.ItemDataRole.DisplayRole)
                item.setEditable(False)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                items.append(item)
            if items:
                self.model.appendRow(items)

        self._refit()

    def _refit(self):
        if self.model.columnCount() > 0:
            fit_view_to_width(self.view, min_col=64, max_col=180)
        if self.model_flow.columnCount() > 0:
            fit_view_to_width(self.view_flow, min_col=84, max_col=230)

    def eventFilter(self, obj, event):
        if obj in (self.view, self.view_flow) and event.type() == QEvent.Type.Resize:
            self._fit_timer.start()
        return super().eventFilter(obj, event)

    # ---------- 右键菜单 ----------
    def _row_code_name(self, row: int):
        model = self.model
        if row < 0 or model.columnCount() == 0:
            return "", ""
        code = model.index(row, 1).data()
        name = model.index(row, 2).data() or ""
        return ("" if code is None else str(code)), ("" if name is None else str(name))

    def _show_context_menu(self, pos):
        index = self.view.indexAt(pos)
        if not index.isValid():
            return

        code, name = self._row_code_name(index.row())
        if not code:
            return

        self.view.selectRow(index.row())
        owner = self.owner

        menu = QMenu(self.view)

        act_flow = menu.addAction("查看资金流向（XQ / DC / THS）")
        act_flow.setData("flow")
        act_flow.setEnabled(owner is not None)

        act_copy = menu.addAction("复制股票代码")
        act_copy.setData("copy")

        menu.addSeparator()

        already_wr = owner is not None and owner.is_week_rise_focused(code)
        act_wr_focus = menu.addAction(
            "已在 WeekRiseFocusStock 中" if already_wr else "Add WeekRise Focus")
        act_wr_focus.setData("week_rise_focus")
        act_wr_focus.setEnabled(not already_wr and owner is not None)

        chosen = menu.exec(self.view.viewport().mapToGlobal(pos))
        if chosen is None:
            return

        action = chosen.data()
        if action == "flow" and owner is not None:
            owner.show_stock_flow(code, name)
        elif action == "copy":
            QApplication.clipboard().setText(code)
        elif action == "week_rise_focus" and owner is not None:
            if owner.add_week_rise_focus(code, name):
                self.view.viewport().update()


# ------------------------- 涨停 / 跌停明细面板 -------------------------
class LimitStocksPanel(QObject):
    HEADERS = [
        "行号", "交易日期", "股票代码", "股票名称", MV_TITLE,
        "价格", "涨幅(%)",
        "主力资金流入XQ(万元)", "主力资金流入DC(万元)", "主力资金流入THS(万元)",
    ]
    HEADERS_COMPACT = [
        "行号", "交易日期", "股票代码", "股票名称", MV_TITLE, "价格", "涨幅(%)",
    ]
    FLOW_HEADERS = ["交易日", "收盘价", "涨幅(%)",
                    "主力资金流入XQ(万元)", "主力资金流入DC(万元)",
                    "主力资金流入THS(万元)"]
    FLOW_DAYS = 40

    COL_NO, COL_DATE, COL_CODE, COL_NAME, COL_MV = 0, 1, 2, 3, 4
    COL_PRICE, COL_RISE, COL_XQ, COL_DC, COL_THS = 5, 6, 7, 8, 9

    def __init__(self, view: QTableView, db: QSqlDatabase, direction: str,
                 owner: "Widget" = None, view_flow: QTableView | None = None):
        super().__init__(view)
        self.view = view
        self.view_flow = view_flow
        self.db = db
        self.direction = direction
        self.owner = owner
        self.show_days = int(LIMIT_SHOW_DAYS)
        self.flow_cutoff = None
        self.compact = view_flow is not None

        headers = self.HEADERS_COMPACT if self.compact else self.HEADERS
        self.model = QStandardItemModel(0, len(headers), self)
        self.model.setHorizontalHeaderLabels(headers)

        apply_table_style(view)
        view.setModel(self.model)

        self.model_flow = None
        if self.compact:
            self.model_flow = QStandardItemModel(0, len(self.FLOW_HEADERS), self)
            self.model_flow.setHorizontalHeaderLabels(self.FLOW_HEADERS)
            apply_table_style(view_flow)
            view_flow.setModel(self.model_flow)
            view.selectionModel().currentRowChanged.connect(self._on_current_changed)
            view_flow.installEventFilter(self)

        self.rise_focus_codes: set[str] = (
            owner.rise_focus_codes
            if owner is not None and hasattr(owner, "rise_focus_codes")
            else set()
        )
        self.drop_focus_codes: set[str] = (
            owner.drop_focus_codes
            if owner is not None and hasattr(owner, "drop_focus_codes")
            else set()
        )

        if direction == "up":
            view.setItemDelegate(
                RiseFocusRowDelegate(view, self.rise_focus_codes))
        else:
            view.setItemDelegate(
                DropFocusRowDelegate(view, self.drop_focus_codes))

        view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        view.customContextMenuRequested.connect(self._show_context_menu)

        self._fit_timer = QTimer(self)
        self._fit_timer.setSingleShot(True)
        self._fit_timer.setInterval(60)
        self._fit_timer.timeout.connect(self._refit)
        view.installEventFilter(self)

        self.load()

    def _resolve_days(self) -> int:
        if self.direction == "down":
            return load_limit_days(self.db)
        return int(LIMIT_SHOW_DAYS)

    def load(self):
        self.show_days = self._resolve_days()

        try:
            dates = _query_bound(
                self.db,
                'SELECT DISTINCT "TradeDate" FROM "IndividualFundFlow_DC" '
                'ORDER BY "TradeDate" DESC LIMIT %d' % int(self.show_days),
                [])
        except Exception as exc:
            self.view.setToolTip(f"读取交易日失败：{exc}")
            self._render([])
            return

        if not dates:
            self.view.setToolTip("IndividualFundFlow_DC 表为空")
            self._render([])
            return

        cutoff = str(dates[-1][0])[:10]
        recent_dates = {str(d[0])[:10] for d in dates}

        if self.compact:
            try:
                flow_rows = _query_bound(
                    self.db,
                    'SELECT DISTINCT "TradeDate" FROM "IndividualFundFlow_DC" '
                    'ORDER BY "TradeDate" DESC LIMIT %d' % int(self.FLOW_DAYS),
                    [])
                self.flow_cutoff = (str(flow_rows[-1][0])[:10]
                                    if flow_rows else cutoff)
            except Exception:
                self.flow_cutoff = cutoff

        if self.direction == "up":
            cond, order = '>= 9.8', '"Rise" DESC'
        else:
            cond, order = '<= -9.8', '"Rise" ASC'

        dc_sql = (
            'SELECT "TradeDate", "StockCode", "StockName", "Price", "Rise", '
            '"FundFlow_MainForce", "MV" '
            'FROM "IndividualFundFlow_DC" '
            'WHERE "TradeDate" >= ? AND "Rise" ' + cond +
            ' AND "Price" <= ? '
            ' ORDER BY "TradeDate" DESC, ' + order
        )

        try:
            dc_rows = _query_bound(self.db, dc_sql, [cutoff, LIMIT_PRICE_MAX])
        except Exception as exc:
            self.view.setToolTip(f"查询 DC 失败：{exc}")
            self._render([])
            return

        if not dc_rows:
            fallback_sql = (
                'SELECT "TradeDate", "StockCode", "StockName", "Price", "Rise", '
                '"FundFlow_MainForce", "MV" '
                'FROM "IndividualFundFlow_DC" WHERE "Rise" ' + cond +
                ' AND "Price" <= ? '
                ' ORDER BY "TradeDate" DESC, ' + order + ' LIMIT 2000'
            )
            try:
                raw = _query_bound(self.db, fallback_sql, [LIMIT_PRICE_MAX])
                dc_rows = [r for r in raw if str(r[0])[:10] in recent_dates]
            except Exception as exc:
                self.view.setToolTip(f"查询 DC 失败：{exc}")
                self._render([])
                return

        rows = []
        if self.compact:
            for seq, r in enumerate(dc_rows, start=1):
                date = str(r[0])[:10]
                code, name, price, rise = r[1], r[2], r[3], r[4]
                mv = r[6] if len(r) > 6 else None
                rows.append((seq, date, code, name, _clean_mv(mv), price, rise))
        else:
            xq_map = self._flow_map(XQ_TABLE, cutoff)
            ths_map = self._flow_map(THS_TABLE, cutoff)

            for seq, r in enumerate(dc_rows, start=1):
                date = str(r[0])[:10]
                code, name, price, rise, dc_flow = r[1], r[2], r[3], r[4], r[5]
                mv = r[6] if len(r) > 6 else None
                key = (date, _code_core(code))
                rows.append((seq, date, code, name, _clean_mv(mv), price, rise,
                             xq_map.get(key), dc_flow, ths_map.get(key)))

        self._render(rows)

        if self.compact:
            if self.model.rowCount() > 0:
                self.view.selectRow(0)
            else:
                self._render_flow([])
        label = "涨停" if self.direction == "up" else "跌停"
        focus_note = ("浅绿底 = 已在 Rise2LimitFocusStock"
                      if self.direction == "up"
                      else "浅紫底 = 已在 Drop2LimitFocusStock")
        extra = ""
        if self.direction == "down":
            extra = f"，天数来自 Settings.{LIMIT_DAYS_KEY}"
        flow_note = "" if self.compact else "（XQ / DC / THS 三列资金流）"
        self.view.setToolTip(
            f"最近 {len(recent_dates)} 个交易日（{cutoff} 起）{label}、"
            f"价格 ≤ {LIMIT_PRICE_MAX:g}：{len(rows)} 行"
            f"{flow_note}{extra}（{focus_note}）")

    def _flow_map(self, table: str, cutoff: str) -> dict[tuple, object]:
        try:
            rows = _query_bound(
                self.db,
                'SELECT "TradeDate", "StockCode", "FundFlow_MainForce" '
                'FROM "%s" WHERE "TradeDate" >= ?' % table,
                [cutoff])
        except Exception:
            return {}
        return {(str(r[0])[:10], _code_core(r[1])): r[2] for r in rows}

    def _render(self, rows: list[tuple]):
        self.model.removeRows(0, self.model.rowCount())
        for row in rows:
            items = []
            for value in row:
                item = QStandardItem()
                if value is not None:
                    item.setData(value, Qt.ItemDataRole.DisplayRole)
                item.setEditable(False)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                items.append(item)
            self.model.appendRow(items)

        self._refit()

    # ---------- 右侧资金流（紧凑模式） ----------
    def _on_current_changed(self, current, previous):
        if not self.compact:
            return
        if not current.isValid():
            self._render_flow([])
            return
        code = self.model.index(current.row(), self.COL_CODE).data()
        self._load_flow("" if code is None else str(code))

    def _load_flow(self, code: str):
        if not self.compact:
            return
        if not code or not self.flow_cutoff:
            self._render_flow([])
            return

        cutoff = str(self.flow_cutoff)[:10]
        try:
            sources = _load_flow_sources(self.db, code)
        except Exception as exc:
            self._render_flow([])
            self.view_flow.setToolTip(f"查询资金流失败：{exc}")
            return

        for table in sources:
            sources[table] = [r for r in sources[table]
                              if str(r[0])[:10] >= cutoff]

        merged, counts, _matched = _merge_flows(sources, code)
        rows = [(m[0], m[3], m[4], m[5], m[6], m[7]) for m in merged]
        self._render_flow(rows)
        self.view_flow.setToolTip(
            f"{code} 最近 {self.FLOW_DAYS} 个交易日（{cutoff} 起）资金流："
            f"{len(rows)} 行（XQ {counts['XQ']} / DC {counts['DC']} / THS {counts['THS']}）")

    def _render_flow(self, rows: list[tuple]):
        if self.model_flow is None:
            return

        self.model_flow.removeRows(0, self.model_flow.rowCount())
        for values in rows:
            items = []
            for value in values:
                item = QStandardItem()
                if value is not None:
                    item.setData(value, Qt.ItemDataRole.DisplayRole)
                item.setEditable(False)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                items.append(item)
            self.model_flow.appendRow(items)

        self.view_flow.viewport().update()
        self._refit()

    def _show_context_menu(self, pos):
        index = self.view.indexAt(pos)
        if not index.isValid():
            return

        model = self.view.model()
        row = index.row()
        code = model.index(row, self.COL_CODE).data()
        name = model.index(row, self.COL_NAME).data() or ""
        if not code:
            return

        self.view.selectRow(row)

        code_text = str(code)
        name_text = str(name)
        owner = self.owner

        menu = QMenu(self.view)
        act_flow = menu.addAction("查看最近 30 交易日资金流向（XQ / DC / THS）")
        act_flow.setData("flow")

        if self.direction == "up":
            already = owner is not None and owner.is_rise_focused(code_text)
            act_focus = menu.addAction(
                "已在 Rise2LimitFocusStock 中" if already else "Add Rise2Limit Focus")
            act_focus.setData("rise_focus")
            act_focus.setEnabled(not already and owner is not None)

            chosen = menu.exec(self.view.viewport().mapToGlobal(pos))
            if chosen is None:
                return

            action = chosen.data()
            if action == "flow":
                owner.show_stock_flow(code_text, name_text)
            elif action == "rise_focus":
                owner.add_rise_focus(code_text, name_text)
                self.view.viewport().update()
            return

        already = owner is not None and owner.is_drop_focused(code_text)
        act_focus = menu.addAction(
            "已在 Drop2LimitFocusStock 中" if already else "Add Drop2Limit Focus")
        act_focus.setData("drop_focus")
        act_focus.setEnabled(not already and owner is not None)

        act_copy = menu.addAction("复制股票代码")
        act_copy.setData("copy")

        chosen = menu.exec(self.view.viewport().mapToGlobal(pos))
        if chosen is None:
            return

        action = chosen.data()
        if action == "flow" and owner is not None:
            owner.show_stock_flow(code_text, name_text)
        elif action == "drop_focus":
            owner.add_drop_focus(code_text, name_text)
            self.view.viewport().update()
        elif action == "copy":
            QApplication.clipboard().setText(code_text)

    def _refit(self):
        fit_view_to_width(self.view, min_col=80, max_col=230)
        if self.model_flow is not None and self.model_flow.columnCount() > 0:
            fit_view_to_width(self.view_flow, min_col=84, max_col=230)

    def eventFilter(self, obj, event):
        if obj in (self.view, self.view_flow) and event.type() == QEvent.Type.Resize:
            self._fit_timer.start()
        return super().eventFilter(obj, event)


# ------------------------- 涨停次数排名 + 个股资金流面板 -------------------------
class LimitRankingPanel(QObject):
    RANK_HEADERS = ["行号", "股票代码", "股票名称", MV_TITLE, "涨停次数", "最近涨停日"]
    FLOW_HEADERS = ["交易日", "收盘价", "涨幅(%)",
                    "主力资金流入XQ(万元)", "主力资金流入DC(万元)",
                    "主力资金流入THS(万元)"]

    COL_RANK_NO, COL_CODE, COL_NAME, COL_MV, COL_COUNT, COL_LAST = 0, 1, 2, 3, 4, 5
    COL_FLOW_DATE, COL_FLOW_PRICE, COL_FLOW_RISE = 0, 1, 2
    COL_FLOW_XQ, COL_FLOW_DC, COL_FLOW_THS = 3, 4, 5

    def __init__(self, view_rank: QTableView, view_flow: QTableView,
                 db: QSqlDatabase, owner: "Widget" = None):
        super().__init__(view_rank)
        self.view_rank = view_rank
        self.view_flow = view_flow
        self.db = db
        self.owner = owner
        self.rank_cutoff = None
        self.flow_cutoff = None

        self.rise_focus_codes: set[str] = (
            owner.rise_focus_codes
            if owner is not None and hasattr(owner, "rise_focus_codes")
            else set()
        )

        self.model_rank = QStandardItemModel(0, len(self.RANK_HEADERS), self)
        self.model_rank.setHorizontalHeaderLabels(self.RANK_HEADERS)
        self.model_flow = QStandardItemModel(0, len(self.FLOW_HEADERS), self)
        self.model_flow.setHorizontalHeaderLabels(self.FLOW_HEADERS)

        apply_table_style(view_rank)
        apply_table_style(view_flow)
        view_rank.setModel(self.model_rank)
        view_flow.setModel(self.model_flow)

        view_rank.setItemDelegate(
            RiseFocusRowDelegate(view_rank, self.rise_focus_codes))

        view_rank.selectionModel().currentRowChanged.connect(self._on_current_changed)

        view_rank.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        view_rank.customContextMenuRequested.connect(self._show_context_menu)

        self._fit_timer = QTimer(self)
        self._fit_timer.setSingleShot(True)
        self._fit_timer.setInterval(60)
        self._fit_timer.timeout.connect(self._refit)
        view_rank.installEventFilter(self)
        view_flow.installEventFilter(self)

        self.load()

    def load(self):
        window = max(int(RANK_DAYS), int(RANK_FLOW_DAYS))
        try:
            dates = _query_bound(
                self.db,
                'SELECT DISTINCT "TradeDate" FROM "IndividualFundFlow_DC" '
                'ORDER BY "TradeDate" DESC LIMIT %d' % window,
                [])
        except Exception as exc:
            self.view_rank.setToolTip(f"读取交易日失败：{exc}")
            self._render_rank([])
            return

        if not dates:
            self.view_rank.setToolTip("IndividualFundFlow_DC 表为空")
            self._render_rank([])
            return

        self.flow_cutoff = str(dates[-1][0])[:10]
        rank_idx = min(int(RANK_DAYS), len(dates)) - 1
        self.rank_cutoff = str(dates[rank_idx][0])[:10]

        try:
            rows = _query_bound(
                self.db, RANK_SQL,
                [self.rank_cutoff, RANK_PRICE_MAX, int(RANK_MIN_COUNT)])
        except Exception as exc:
            self.view_rank.setToolTip(f"查询涨停排名失败：{exc}")
            self._render_rank([])
            return

        self._render_rank(rows)
        self.view_rank.setToolTip(
            f"最近 {RANK_DAYS} 个交易日（{self.rank_cutoff} 起）"
            f"涨停且价格 ≤ {RANK_PRICE_MAX:g} 的次数 ≥ {RANK_MIN_COUNT}："
            f"{len(rows)} 只股票（浅绿底 = 已在 Rise2LimitFocusStock）")

        if rows:
            self.view_rank.selectRow(0)
        else:
            self._render_flow([])

    def _render_rank(self, rows: list[list]):
        self.model_rank.removeRows(0, self.model_rank.rowCount())
        for seq, r in enumerate(rows, start=1):
            code, name = r[0], r[1]
            mv = r[2] if len(r) > 2 else None
            count = r[3] if len(r) > 3 else None
            last_date = r[4] if len(r) > 4 else None
            values = (seq, code, name, _clean_mv(mv),
                      int(count or 0), str(last_date)[:10])
            self.model_rank.appendRow(self._make_items(values))
        self._refit()

    def _on_current_changed(self, current, previous):
        if not current.isValid():
            self._render_flow([])
            return
        code = self.model_rank.index(current.row(), self.COL_CODE).data()
        self._load_flow("" if code is None else str(code))

    def _load_flow(self, code: str):
        if not code or not self.flow_cutoff:
            self._render_flow([])
            return

        cutoff = self.flow_cutoff
        try:
            sources = _load_flow_sources(self.db, code)
        except Exception as exc:
            self.view_flow.setToolTip(f"查询资金流失败：{exc}")
            self._render_flow([])
            return

        for table in sources:
            sources[table] = [r for r in sources[table] if str(r[0])[:10] >= cutoff]

        merged, counts, _matched = _merge_flows(sources, code)
        rows = [(m[0], m[3], m[4], m[5], m[6], m[7]) for m in merged]
        self._render_flow(rows)
        self.view_flow.setToolTip(
            f"{code} 最近 {RANK_FLOW_DAYS} 个交易日（{cutoff} 起）资金流："
            f"{len(rows)} 行（XQ {counts['XQ']} / DC {counts['DC']} / THS {counts['THS']}）")

    def _render_flow(self, rows: list[tuple]):
        self.model_flow.removeRows(0, self.model_flow.rowCount())
        for values in rows:
            self.model_flow.appendRow(self._make_items(values))
        self._refit()

    def _show_context_menu(self, pos):
        index = self.view_rank.indexAt(pos)
        if not index.isValid():
            return

        self.view_rank.selectRow(index.row())

        model = self.model_rank
        row = index.row()
        code = model.index(row, self.COL_CODE).data()
        name = model.index(row, self.COL_NAME).data() or ""
        if not code:
            return

        code_text = str(code)
        name_text = str(name)
        owner = self.owner
        already = owner is not None and owner.is_rise_focused(code_text)

        menu = QMenu(self.view_rank)
        act_focus = menu.addAction(
            "已在 Rise2LimitFocusStock 中" if already else "Add Rise2Limit Focus")
        act_focus.setData("rise_focus")
        act_focus.setEnabled(not already and owner is not None)

        act_copy = menu.addAction("复制股票代码")
        act_copy.setData("copy")

        chosen = menu.exec(self.view_rank.viewport().mapToGlobal(pos))
        if chosen is None:
            return

        action = chosen.data()
        if action == "rise_focus":
            owner.add_rise_focus(code_text, name_text)
            self.view_rank.viewport().update()
        elif action == "copy":
            QApplication.clipboard().setText(code_text)

    @staticmethod
    def _make_items(values) -> list[QStandardItem]:
        items = []
        for value in values:
            item = QStandardItem()
            if value is not None:
                item.setData(value, Qt.ItemDataRole.DisplayRole)
            item.setEditable(False)
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            items.append(item)
        return items

    def _refit(self):
        fit_view_to_width(self.view_rank, min_col=72, max_col=200)
        fit_view_to_width(self.view_flow, min_col=84, max_col=230)

    def eventFilter(self, obj, event):
        if obj in (self.view_rank, self.view_flow) and event.type() == QEvent.Type.Resize:
            self._fit_timer.start()
        return super().eventFilter(obj, event)


# ------------------------- Rise2Limit 特征研究面板 -------------------------
class RiseCharacterizationPanel(QObject):
    """最近 N 个交易日内有涨停，且该涨停后第 2 / 3 / 4 个交易日再次涨停的股票。

    涨停日算第 0 天；N 取自 Settings.Rise2LimitStudyDays；
    以当前交易日为终点（节假日自动取之前的最后一个交易日）。
    """

    HEADERS = ["行号", "股票代码", "股票名称", MV_TITLE,
               "首次涨停日", "再次涨停日", "间隔(交易日)"]
    FLOW_HEADERS = ["交易日", "收盘价", "涨幅(%)",
                    "主力资金流入XQ(万元)", "主力资金流入DC(万元)",
                    "主力资金流入THS(万元)"]
    FLOW_DAYS = 40
    COL_CODE, COL_NAME = 1, 2
    COL_DATE1, COL_DATE2, COL_GAP = 4, 5, 6

    SQL = """
WITH cal AS (
    SELECT "TradeDate",
           ROW_NUMBER() OVER (ORDER BY "TradeDate") AS dno
    FROM (SELECT DISTINCT "TradeDate" FROM "IndividualFundFlow_DC"
          WHERE "TradeDate" <= ?)
),
lu AS (
    SELECT f."StockCode" AS "StockCode",
           f."StockName" AS "StockName",
           f."TradeDate" AS "TradeDate",
           f."Price"     AS "Price",
           f."MV"        AS "MV",
           c.dno         AS dno
    FROM "IndividualFundFlow_DC" f
    JOIN cal c ON c."TradeDate" = f."TradeDate"
    WHERE f."Rise" >= 9.8
      AND f."TradeDate" >= ?
)
SELECT a."StockCode" AS "StockCode",
       a."StockName" AS "StockName",
       a."MV"        AS "MV",
       a."TradeDate" AS "Date1",
       b."TradeDate" AS "Date2",
       (b.dno - a.dno) AS "Gap"
FROM lu a
JOIN lu b
  ON b."StockCode" = a."StockCode"
 AND (b.dno - a.dno) IN (2, 3, 4)
WHERE NOT EXISTS (
    SELECT 1 FROM lu c
     WHERE c."StockCode" = a."StockCode"
       AND c.dno = a.dno + 1
)
ORDER BY a."TradeDate" DESC, a."StockCode", b."TradeDate";
"""

    def __init__(self, view: QTableView, view_flow: QTableView,
                 db: QSqlDatabase, owner: "Widget" = None):
        super().__init__(view)
        self.view = view
        self.view_flow = view_flow
        self.db = db
        self.owner = owner
        self.days = RISE_STUDY_DAYS_DEFAULT
        self.current_day = ""
        self.cutoff = ""
        self.flow_cutoff = None
        self.highlight_ranges: list[tuple[str, str, object]] = []
        self.ranges_by_code: dict[str, list[tuple[str, str, object]]] = {}

        self.rise_focus_codes: set[str] = (
            owner.rise_focus_codes
            if owner is not None and hasattr(owner, "rise_focus_codes")
            else set()
        )

        self.model = QStandardItemModel(0, len(self.HEADERS), self)
        self.model.setHorizontalHeaderLabels(self.HEADERS)
        self.model_flow = QStandardItemModel(0, len(self.FLOW_HEADERS), self)
        self.model_flow.setHorizontalHeaderLabels(self.FLOW_HEADERS)

        apply_table_style(view)
        apply_table_style(view_flow)
        view.setModel(self.model)
        view_flow.setModel(self.model_flow)
        view.setItemDelegate(
            RiseFocusRowDelegate(view, self.rise_focus_codes))
        self.flow_delegate = RiseStudyFlowDelegate(view_flow)
        view_flow.setItemDelegate(self.flow_delegate)

        view.selectionModel().currentRowChanged.connect(self._on_current_changed)

        view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        view.customContextMenuRequested.connect(self._show_context_menu)

        self._fit_timer = QTimer(self)
        self._fit_timer.setSingleShot(True)
        self._fit_timer.setInterval(60)
        self._fit_timer.timeout.connect(self._refit)
        view.installEventFilter(self)
        view_flow.installEventFilter(self)

        self.load()

    def _resolve_days(self) -> int:
        raw = _read_setting(self.db, RISE_STUDY_DAYS_KEY)
        try:
            value = (int(round(float(raw))) if raw is not None
                     else RISE_STUDY_DAYS_DEFAULT)
        except (TypeError, ValueError):
            value = RISE_STUDY_DAYS_DEFAULT
        return max(RISE_STUDY_DAYS_MIN, min(value, RISE_STUDY_DAYS_MAX))

    @staticmethod
    def _num(value, digits: int = 2):
        try:
            return None if value is None else round(float(value), digits)
        except (TypeError, ValueError):
            return None

    def load(self):
        self.days = self._resolve_days()
        self.current_day = ""
        self.cutoff = ""
        self.model.removeRows(0, self.model.rowCount())

        today = QDate.currentDate().toString(Qt.DateFormat.ISODate)
        try:
            days = _query_bound(
                self.db,
                'SELECT DISTINCT "TradeDate" FROM "IndividualFundFlow_DC" '
                'WHERE "TradeDate" <= ? ORDER BY "TradeDate" DESC LIMIT ?',
                [today, int(self.days)])
        except Exception as exc:
            self.view.setToolTip(f"读取交易日失败：{exc}")
            self._refit()
            return

        if not days:
            self.view.setToolTip("IndividualFundFlow_DC 表为空")
            self._refit()
            return

        self.current_day = str(days[0][0])[:10]
        self.cutoff = str(days[-1][0])[:10]

        # 右侧资金流窗口：最近 FLOW_DAYS 个交易日（截至当前交易日）
        try:
            flow_days = _query_bound(
                self.db,
                'SELECT DISTINCT "TradeDate" FROM "IndividualFundFlow_DC" '
                'WHERE "TradeDate" <= ? ORDER BY "TradeDate" DESC LIMIT ?',
                [today, int(self.FLOW_DAYS)])
            self.flow_cutoff = (str(flow_days[-1][0])[:10]
                                if flow_days else self.cutoff)
        except Exception:
            self.flow_cutoff = self.cutoff

        try:
            rows = _query_bound(self.db, self.SQL, [today, self.cutoff])
        except Exception as exc:
            self.view.setToolTip(f"查询特征失败：{exc}")
            self._refit()
            return

        # 同一只股票可能有多段符合特征；左表每只股票只保留一条（排序中的第一条），
        # 但保留该股票的全部区间供右侧资金流同时高亮。
        ranges_by_code: dict[str, list[tuple]] = {}
        picked: dict[str, tuple] = {}
        pair_count = 0

        for r in rows:
            code = r[0]
            if _is_bj_code(code):
                continue
            core = _code_core(code)
            if not core:
                continue
            name = r[1] or ""
            mv = r[2]
            date1 = str(r[3])[:10] if r[3] is not None else ""
            date2 = str(r[4])[:10] if r[4] is not None else ""
            if not date1 or not date2:
                continue
            gap = r[5]
            try:
                gap_value = None if gap is None else int(gap)
            except (TypeError, ValueError):
                gap_value = None

            ranges_by_code.setdefault(core, []).append(
                (date1, date2, gap_value))
            pair_count += 1
            if core not in picked:
                picked[core] = (code, name, mv, date1, date2, gap_value)

        self.ranges_by_code = ranges_by_code

        for seq, (code, name, mv, date1, date2, gap_value) in enumerate(
                picked.values(), start=1):
            values = (seq,
                      "" if code is None else str(code),
                      str(name),
                      _clean_mv(mv),
                      date1,
                      date2,
                      gap_value)
            self.model.appendRow(self._make_items(values))

        self._refit()
        self.view.setToolTip(
            f"当前交易日 {self.current_day}，最近 {self.days} 个交易日"
            f"（{self.cutoff} 起）：首次涨停后第 1 个交易日不是涨停，"
            f"且其后第 2 / 3 / 4 个交易日再次涨停，"
            f"共 {len(picked)} 只股票（{pair_count} 段，"
            f"天数来自 Settings.{RISE_STUDY_DAYS_KEY}）；"
            f"右侧资金流中高亮“首次涨停日 ~ 再次涨停日”区间内的行："
            f"浅绿 = 间隔2天，浅黄 = 间隔3天，浅橙 = 间隔4天；"
            f"左表浅绿底 = 已在 Rise2LimitFocusStock；已剔除北交所股票")

        if self.model.rowCount() > 0:
            self.view.setCurrentIndex(self.model.index(0, 0))
            self.view.selectRow(0)
        else:
            self.highlight_ranges = []
            self.flow_delegate.set_ranges([])
            self._render_flow([])

    @staticmethod
    def _make_items(values) -> list[QStandardItem]:
        items = []
        for value in values:
            item = QStandardItem()
            if value is not None and value != "":
                item.setData(value, Qt.ItemDataRole.DisplayRole)
            item.setEditable(False)
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            items.append(item)
        return items

    def _refit(self):
        if self.model.columnCount() > 0:
            fit_view_to_width(self.view, min_col=64, max_col=200, reserve=18)

        for col in range(self.model.columnCount()):
            title = str(self.model.headerData(
                col, Qt.Orientation.Horizontal) or "")
            if title == ROW_NO_TITLE:
                self.view.setColumnWidth(col, 52)
                break

        if self.model_flow.columnCount() > 0:
            fit_view_to_width(self.view_flow, min_col=64, max_col=230, reserve=18)

    def eventFilter(self, obj, event):
        if obj in (self.view, self.view_flow) and event.type() == QEvent.Type.Resize:
            self._fit_timer.start()
        return super().eventFilter(obj, event)

    # ---------- 右侧资金流 ----------
    def _on_current_changed(self, current, previous):
        if not current.isValid():
            self.highlight_ranges = []
            self.flow_delegate.set_ranges([])
            self._render_flow([])
            return

        row = current.row()
        code = self.model.index(row, self.COL_CODE).data()
        core = _code_core(code)

        # 左表每只股票只显示一行；所有符合区间从 load() 时保存的全量数据中取
        ranges = list(self.ranges_by_code.get(core, []))
        if not ranges:
            # 兜底：用当前左表行自身的区间
            date1 = self.model.index(row, self.COL_DATE1).data()
            date2 = self.model.index(row, self.COL_DATE2).data()
            gap = self.model.index(row, self.COL_GAP).data()
            if date1 and date2:
                ranges = [(str(date1)[:10], str(date2)[:10], gap)]

        self.highlight_ranges = ranges
        self.flow_delegate.set_ranges(ranges)

        self._load_flow("" if code is None else str(code))

    def _load_flow(self, code: str):
        if not code or not self.flow_cutoff:
            self._render_flow([])
            return

        cutoff = str(self.flow_cutoff)[:10]
        try:
            sources = _load_flow_sources(self.db, code)
        except Exception as exc:
            self._render_flow([])
            self.view_flow.setToolTip(f"查询资金流失败：{exc}")
            return

        for table in sources:
            sources[table] = [r for r in sources[table]
                              if str(r[0])[:10] >= cutoff]

        merged, counts, _matched = _merge_flows(sources, code)
        rows = [(m[0], m[3], m[4], m[5], m[6], m[7]) for m in merged]
        self._render_flow(rows)
        self.view_flow.setToolTip(
            f"{code} 最近 {self.FLOW_DAYS} 个交易日（{cutoff} 起）资金流："
            f"{len(rows)} 行（XQ {counts['XQ']} / DC {counts['DC']} / THS {counts['THS']}）")

    def _render_flow(self, rows: list[tuple]):
        self.model_flow.removeRows(0, self.model_flow.rowCount())

        for values in rows:
            date_text = str(values[0] or "")[:10] if values else ""
            colors = self.flow_delegate.colors_for_date(date_text)
            items = []
            for value in values:
                item = QStandardItem()
                if value is not None:
                    item.setData(value, Qt.ItemDataRole.DisplayRole)
                item.setEditable(False)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if colors is not None:
                    item.setBackground(QBrush(colors[0]))
                    item.setForeground(QBrush(colors[1]))
                items.append(item)
            self.model_flow.appendRow(items)

        self.view_flow.viewport().update()
        self._refit()

    def _row_code_name(self, row: int):
        model = self.model
        if row < 0 or model.columnCount() == 0:
            return "", ""
        code = model.index(row, self.COL_CODE).data()
        name = model.index(row, self.COL_NAME).data() or ""
        return ("" if code is None else str(code)), ("" if name is None else str(name))

    def _show_context_menu(self, pos):
        index = self.view.indexAt(pos)
        if not index.isValid():
            return

        code, name = self._row_code_name(index.row())
        if not code:
            return

        self.view.selectRow(index.row())
        owner = self.owner

        menu = QMenu(self.view)

        act_flow = menu.addAction("查看资金流向（XQ / DC / THS）")
        act_flow.setData("flow")
        act_flow.setEnabled(owner is not None)

        act_history = menu.addAction("查看实时历史流向")
        act_history.setData("history")
        act_history.setEnabled(owner is not None)

        menu.addSeparator()

        already = owner is not None and owner.is_rise_focused(code)
        act_focus = menu.addAction(
            "已在 Rise2LimitFocusStock 中" if already else "Add Rise2Limit Focus")
        act_focus.setData("rise_focus")
        act_focus.setEnabled(not already and owner is not None)

        act_copy = menu.addAction("复制股票代码")
        act_copy.setData("copy")

        chosen = menu.exec(self.view.viewport().mapToGlobal(pos))
        if chosen is None:
            return

        action = chosen.data()
        if action == "flow" and owner is not None:
            owner.show_stock_flow(code, name)
        elif action == "history" and owner is not None:
            owner.show_realtime_history(code, name)
        elif action == "rise_focus" and owner is not None:
            if owner.add_rise_focus(code, name):
                self.view.viewport().update()
        elif action == "copy":
            QApplication.clipboard().setText(code)


# ------------------------- Rise2Limit Inspect 面板 -------------------------
class RiseInspectPanel(QObject):
    """最近 4 个交易日内出现过 1 次涨停、且之后没有第二次涨停的股票。"""

    HEADERS = ["行号", "股票代码", "股票名称", MV_TITLE,
               "涨停日", "涨停价", "涨幅(%)", "涨停后交易日数"]
    FLOW_HEADERS = ["交易日", "收盘价", "涨幅(%)",
                    "主力资金流入XQ(万元)", "主力资金流入DC(万元)",
                    "主力资金流入THS(万元)"]
    FLOW_DAYS = 40
    COL_CODE, COL_NAME = 1, 2

    SQL = """
WITH cal AS (
    SELECT "TradeDate",
           ROW_NUMBER() OVER (ORDER BY "TradeDate") AS dno
    FROM (SELECT DISTINCT "TradeDate" FROM "IndividualFundFlow_DC"
          WHERE "TradeDate" <= ?)
),
lu AS (
    SELECT f."StockCode" AS "StockCode",
           f."StockName" AS "StockName",
           f."TradeDate" AS "TradeDate",
           f."Price"     AS "Price",
           f."Rise"      AS "Rise",
           f."MV"        AS "MV",
           f."FundFlow_MainForce" AS "FundFlow_MainForce",
           c.dno         AS dno
    FROM "IndividualFundFlow_DC" f
    JOIN cal c ON c."TradeDate" = f."TradeDate"
    WHERE f."Rise" >= 9.8
      AND f."TradeDate" >= ?
),
one AS (
    SELECT "StockCode" FROM lu
    GROUP BY "StockCode"
    HAVING COUNT(*) = 1
),
inspect AS (
    SELECT l."StockCode" AS "StockCode",
           l."StockName" AS "StockName",
           l."MV"        AS "MV",
           l."TradeDate" AS "Date1",
           l."Price"     AS "Price",
           l."Rise"      AS "Rise",
           l.dno         AS dno,
           l."FundFlow_MainForce" AS "LimitFlow",
           (SELECT SUM(g."FundFlow_MainForce")
              FROM "IndividualFundFlow_DC" g
             WHERE g."StockCode" = l."StockCode"
               AND g."TradeDate" >= l."TradeDate"
               AND g."TradeDate" <= (SELECT MAX("TradeDate") FROM cal)
           ) AS "SumFlow"
    FROM lu l
    JOIN one o ON o."StockCode" = l."StockCode"
    WHERE l."TradeDate" < (SELECT MAX("TradeDate") FROM cal)
      AND l."FundFlow_MainForce" > 0
)
SELECT "StockCode" AS "StockCode",
       "StockName" AS "StockName",
       "MV"        AS "MV",
       "Date1"     AS "Date1",
       "Price"     AS "Price",
       "Rise"      AS "Rise",
       (SELECT MAX(dno) FROM cal) - dno AS "DaysAfter"
FROM inspect
WHERE "SumFlow" > "LimitFlow" * ? / 100.0
ORDER BY "Date1" DESC, "StockCode";
"""

    def __init__(self, view: QTableView, view_flow: QTableView,
                 db: QSqlDatabase, owner: "Widget" = None):
        super().__init__(view)
        self.view = view
        self.view_flow = view_flow
        self.db = db
        self.owner = owner
        self.current_day = ""
        self.cutoff = ""
        self.flow_cutoff = None

        self.vip_codes: set[str] = (
            owner.vip_codes
            if owner is not None and hasattr(owner, "vip_codes")
            else set()
        )

        self.model = QStandardItemModel(0, len(self.HEADERS), self)
        self.model.setHorizontalHeaderLabels(self.HEADERS)
        self.model_flow = QStandardItemModel(0, len(self.FLOW_HEADERS), self)
        self.model_flow.setHorizontalHeaderLabels(self.FLOW_HEADERS)

        apply_table_style(view)
        apply_table_style(view_flow)
        view.setModel(self.model)
        view_flow.setModel(self.model_flow)
        view.setItemDelegate(VipRowDelegate(view, self.vip_codes))

        view.selectionModel().currentRowChanged.connect(self._on_current_changed)

        view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        view.customContextMenuRequested.connect(self._show_context_menu)

        self._fit_timer = QTimer(self)
        self._fit_timer.setSingleShot(True)
        self._fit_timer.setInterval(60)
        self._fit_timer.timeout.connect(self._refit)
        view.installEventFilter(self)
        view_flow.installEventFilter(self)

        self.load()

    @staticmethod
    def _num(value, digits: int = 2):
        try:
            return None if value is None else round(float(value), digits)
        except (TypeError, ValueError):
            return None

    def _resolve_flow_percent(self) -> float:
        raw = _read_setting(self.db, RISE_INSPECT_FLOW_PERCENT_KEY)
        try:
            value = (float(raw) if raw is not None
                     else float(RISE_INSPECT_FLOW_PERCENT_DEFAULT))
        except (TypeError, ValueError):
            value = float(RISE_INSPECT_FLOW_PERCENT_DEFAULT)
        return value

    def load(self):
        self.current_day = ""
        self.cutoff = ""
        self.model.removeRows(0, self.model.rowCount())
        self.model_flow.removeRows(0, self.model_flow.rowCount())

        today = QDate.currentDate().toString(Qt.DateFormat.ISODate)
        try:
            days = _query_bound(
                self.db,
                'SELECT DISTINCT "TradeDate" FROM "IndividualFundFlow_DC" '
                'WHERE "TradeDate" <= ? ORDER BY "TradeDate" DESC LIMIT ?',
                [today, int(RISE_INSPECT_DAYS)])
        except Exception as exc:
            self.view.setToolTip(f"读取交易日失败：{exc}")
            self._refit()
            return

        if not days:
            self.view.setToolTip("IndividualFundFlow_DC 表为空")
            self._refit()
            return

        self.current_day = str(days[0][0])[:10]
        self.cutoff = str(days[-1][0])[:10]

        # 右侧资金流：最近 FLOW_DAYS 个交易日（截至当前交易日）
        try:
            flow_days = _query_bound(
                self.db,
                'SELECT DISTINCT "TradeDate" FROM "IndividualFundFlow_DC" '
                'WHERE "TradeDate" <= ? ORDER BY "TradeDate" DESC LIMIT ?',
                [today, int(self.FLOW_DAYS)])
            self.flow_cutoff = (str(flow_days[-1][0])[:10]
                                if flow_days else self.cutoff)
        except Exception:
            self.flow_cutoff = self.cutoff

        flow_percent = self._resolve_flow_percent()
        try:
            rows = _query_bound(
                self.db, self.SQL,
                [today, self.cutoff, float(flow_percent)])
        except Exception as exc:
            self.view.setToolTip(f"查询失败：{exc}")
            self._refit()
            return

        shown = 0
        for r in rows:
            code = r[0]
            if _is_bj_code(code):
                continue
            shown += 1
            name = r[1] or ""
            mv = r[2]
            date1 = str(r[3])[:10] if r[3] is not None else ""
            try:
                days_after = None if r[6] is None else int(r[6])
            except (TypeError, ValueError):
                days_after = None

            values = (shown,
                      "" if code is None else str(code),
                      str(name),
                      _clean_mv(mv),
                      date1,
                      self._num(r[4]),
                      self._num(r[5]),
                      days_after)
            self.model.appendRow(self._make_items(values))

        self._refit()
        self.view.setToolTip(
            f"当前交易日 {self.current_day}，最近 {len(days)} 个交易日"
            f"（{self.cutoff} 起）：仅出现 1 次涨停、其后没有第二次涨停，"
            f"且当前交易日不是涨停，共 {shown} 只（已剔除北交所）；"
            f"涨停日资金流 > 0，且涨停日至当前交易日资金流合计 > "
            f"涨停日资金流 × {flow_percent:g}%"
            f"（Settings.{RISE_INSPECT_FLOW_PERCENT_KEY}）；"
            f"右侧显示选中股票最近 {self.FLOW_DAYS} 个交易日"
            f"资金流（XQ / DC / THS）；左表浅蓝底 = 已在 VIP 表")

        if self.model.rowCount() > 0:
            self.view.setCurrentIndex(self.model.index(0, 0))
            self.view.selectRow(0)
        else:
            self._render_flow([])

    @staticmethod
    def _make_items(values) -> list[QStandardItem]:
        items = []
        for value in values:
            item = QStandardItem()
            if value is not None and value != "":
                item.setData(value, Qt.ItemDataRole.DisplayRole)
            item.setEditable(False)
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            items.append(item)
        return items

    def _refit(self):
        if self.model.columnCount() > 0:
            fit_view_to_width(self.view, min_col=64, max_col=200, reserve=18)

        for col in range(self.model.columnCount()):
            title = str(self.model.headerData(
                col, Qt.Orientation.Horizontal) or "")
            if title == ROW_NO_TITLE:
                self.view.setColumnWidth(col, 52)
                break

        if self.model_flow.columnCount() > 0:
            fit_view_to_width(self.view_flow, min_col=64, max_col=230,
                              reserve=18)

    def eventFilter(self, obj, event):
        if obj in (self.view, self.view_flow) and event.type() == QEvent.Type.Resize:
            self._fit_timer.start()
        return super().eventFilter(obj, event)

    # ---------- 右侧资金流 ----------
    def _on_current_changed(self, current, previous):
        if not current.isValid():
            self._render_flow([])
            return
        code = self.model.index(current.row(), self.COL_CODE).data()
        self._load_flow("" if code is None else str(code))

    def _load_flow(self, code: str):
        if not code or not self.flow_cutoff:
            self._render_flow([])
            return

        cutoff = str(self.flow_cutoff)[:10]
        try:
            sources = _load_flow_sources(self.db, code)
        except Exception as exc:
            self._render_flow([])
            self.view_flow.setToolTip(f"查询资金流失败：{exc}")
            return

        for table in sources:
            sources[table] = [r for r in sources[table]
                              if str(r[0])[:10] >= cutoff]

        merged, counts, _matched = _merge_flows(sources, code)
        rows = [(m[0], m[3], m[4], m[5], m[6], m[7]) for m in merged]
        self._render_flow(rows)
        self.view_flow.setToolTip(
            f"{code} 最近 {self.FLOW_DAYS} 个交易日（{cutoff} 起）资金流："
            f"{len(rows)} 行（XQ {counts['XQ']} / DC {counts['DC']} / THS {counts['THS']}）")

    def _render_flow(self, rows: list[tuple]):
        self.model_flow.removeRows(0, self.model_flow.rowCount())
        for values in rows:
            items = []
            for value in values:
                item = QStandardItem()
                if value is not None:
                    item.setData(value, Qt.ItemDataRole.DisplayRole)
                item.setEditable(False)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                items.append(item)
            self.model_flow.appendRow(items)

        self.view_flow.viewport().update()
        self._refit()

    def _row_code_name(self, row: int):
        model = self.model
        if row < 0 or model.columnCount() == 0:
            return "", ""
        code = model.index(row, self.COL_CODE).data()
        name = model.index(row, self.COL_NAME).data() or ""
        return ("" if code is None else str(code)), ("" if name is None else str(name))

    def _show_context_menu(self, pos):
        index = self.view.indexAt(pos)
        if not index.isValid():
            return

        code, name = self._row_code_name(index.row())
        if not code:
            return

        self.view.selectRow(index.row())
        owner = self.owner

        menu = QMenu(self.view)

        act_flow = menu.addAction("查看资金流向（XQ / DC / THS）")
        act_flow.setData("flow")
        act_flow.setEnabled(owner is not None)

        act_history = menu.addAction("查看实时历史流向")
        act_history.setData("history")
        act_history.setEnabled(owner is not None)

        menu.addSeparator()

        in_vip = (owner is not None
                  and _code_core(code) in getattr(owner, "vip_codes", set()))
        act_vip = menu.addAction("已在 VIP 中" if in_vip else "Add to VIP")
        act_vip.setData("add_vip")
        act_vip.setEnabled(not in_vip and owner is not None)

        act_copy = menu.addAction("复制股票代码")
        act_copy.setData("copy")

        chosen = menu.exec(self.view.viewport().mapToGlobal(pos))
        if chosen is None:
            return

        action = chosen.data()
        if action == "flow" and owner is not None:
            owner.show_stock_flow(code, name)
        elif action == "history" and owner is not None:
            owner.show_realtime_history(code, name)
        elif action == "add_vip" and owner is not None:
            owner.add_to_vip(code, name)
        elif action == "copy":
            QApplication.clipboard().setText(code)


# ------------------------- 通用「关注名单 + 资金流」面板 -------------------------
class SimpleFocusPanel(QObject):
    """左表：<TABLE> 内容；右表：选中股票最近 DAYS 个交易日资金流（XQ/DC/THS）。"""

    TABLE = ""
    DAYS = 40
    REMOVE_LABEL = "Remove Focus"
    REMOVE_METHOD = ""
    TIP_NAME = ""

    HEADERS = ["行号", "_rowid", "关注日期", "股票代码", "股票名称",
               MV_TITLE, "_focus_type"]
    FLOW_HEADERS = ["交易日", "收盘价", "涨幅(%)",
                    "主力资金流入XQ(万元)", "主力资金流入DC(万元)",
                    "主力资金流入THS(万元)"]

    COL_NO = 0
    COL_ROWID, COL_DATE, COL_CODE, COL_NAME = 1, 2, 3, 4
    COL_TYPE = 6

    def __init__(self, view_focus: QTableView, view_flow: QTableView,
                 db: QSqlDatabase, owner: "Widget" = None):
        super().__init__(view_focus)
        self.view_focus = view_focus
        self.view_flow = view_flow
        self.db = db
        self.owner = owner
        self.flow_cutoff = None

        self.model_focus = QStandardItemModel(0, len(self.HEADERS), self)
        self.model_focus.setHorizontalHeaderLabels(self.HEADERS)
        self.model_flow = QStandardItemModel(0, len(self.FLOW_HEADERS), self)
        self.model_flow.setHorizontalHeaderLabels(self.FLOW_HEADERS)

        apply_table_style(view_focus)
        apply_table_style(view_flow)
        view_focus.setModel(self.model_focus)
        view_flow.setModel(self.model_flow)
        view_focus.setColumnHidden(self.COL_ROWID, True)
        view_focus.setColumnHidden(self.COL_TYPE, True)
        view_focus.setItemDelegate(
            FocusTypeRowDelegate(view_focus, self.COL_TYPE))

        view_focus.selectionModel().currentRowChanged.connect(self._on_current_changed)
        view_focus.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        view_focus.customContextMenuRequested.connect(self._show_context_menu)

        self._fit_timer = QTimer(self)
        self._fit_timer.setSingleShot(True)
        self._fit_timer.setInterval(60)
        self._fit_timer.timeout.connect(self._refit)
        view_focus.installEventFilter(self)
        view_flow.installEventFilter(self)

        self.refresh()

    def focus_sql(self, with_type: bool = True) -> str:
        type_expr = ('COALESCE("FocusType", 0) AS "_focus_type"'
                     if with_type else '0 AS "_focus_type"')
        return """
            SELECT ROW_NUMBER() OVER (
                       ORDER BY "FocusDate" DESC, "StockCode"
                   ) AS "行号",
                   rowid AS "_rowid",
                   "FocusDate" AS "关注日期",
                   "StockCode" AS "股票代码",
                   "StockName" AS "股票名称",
                   %s
            FROM "%s"
            ORDER BY "FocusDate" DESC, "StockCode";
        """ % (type_expr, self.TABLE)

    def refresh(self):
        try:
            dates = _query_bound(
                self.db,
                'SELECT DISTINCT "TradeDate" FROM "IndividualFundFlow_DC" '
                'ORDER BY "TradeDate" DESC LIMIT %d' % int(self.DAYS),
                [])
            self.flow_cutoff = (str(dates[-1][0])[:10] if dates else None)
        except Exception:
            self.flow_cutoff = None

        try:
            rows = _query_rows(self.db, self.focus_sql())
        except Exception:
            try:
                rows = _query_rows(self.db, self.focus_sql(with_type=False))
            except Exception as exc:
                self.view_focus.setToolTip(f"读取 {self.TABLE} 失败：{exc}")
                rows = []

        current_code = self._current_code()
        previous_row = self.view_focus.currentIndex().row()
        mv_map = _latest_mv_map(self.db)

        self.model_focus.removeRows(0, self.model_focus.rowCount())
        for seq, r in enumerate(rows, start=1):
            rowid = r[1] if len(r) > 1 else None
            date = r[2] if len(r) > 2 else None
            code = r[3] if len(r) > 3 else None
            name = r[4] if len(r) > 4 else None
            try:
                ftype = int(float(r[5])) if len(r) > 5 and r[5] is not None else 0
            except (TypeError, ValueError):
                ftype = 0
            values = (seq,
                      rowid if rowid is not None else "",
                      str(date)[:10] if date is not None else "",
                      "" if code is None else str(code),
                      "" if name is None else str(name),
                      _clean_mv(mv_map.get(_code_core(code))),
                      ftype)
            self.model_focus.appendRow(self._make_items(values))

        self._refit()
        self.view_focus.setToolTip(
            f"{self.TABLE} 共 {len(rows)} 条；右键可 {self.REMOVE_LABEL}")

        if self.model_focus.rowCount() == 0:
            self._render_flow([])
            return

        # 优先保持原来选中的股票；该股票已被删除时，保持原来的行号位置
        target = None
        if current_code:
            for r in range(self.model_focus.rowCount()):
                if (_code_core(self.model_focus.index(r, self.COL_CODE).data())
                        == _code_core(current_code)):
                    if (target is None
                            or abs(r - previous_row) < abs(target - previous_row)):
                        target = r

        if target is None:
            if previous_row is not None and previous_row >= 0:
                target = min(previous_row, self.model_focus.rowCount() - 1)
            else:
                target = 0

        self.view_focus.selectRow(target)

    def _current_code(self) -> str:
        index = self.view_focus.currentIndex()
        if not index.isValid():
            return ""
        code = self.model_focus.index(index.row(), self.COL_CODE).data()
        return "" if code is None else str(code)

    def _on_current_changed(self, current, previous):
        if not current.isValid():
            self._render_flow([])
            return
        code = self.model_focus.index(current.row(), self.COL_CODE).data()
        self._load_flow("" if code is None else str(code))

    def _load_flow(self, code: str):
        if not code or not self.flow_cutoff:
            self._render_flow([])
            return

        cutoff = self.flow_cutoff
        try:
            sources = _load_flow_sources(self.db, code)
        except Exception as exc:
            self._render_flow([])
            self.view_flow.setToolTip(f"查询资金流失败：{exc}")
            return

        for table in sources:
            sources[table] = [r for r in sources[table] if str(r[0])[:10] >= cutoff]

        merged, counts, _matched = _merge_flows(sources, code)
        rows = [(m[0], m[3], m[4], m[5], m[6], m[7]) for m in merged]
        self._render_flow(rows)
        self.view_flow.setToolTip(
            f"{code} 最近 {self.DAYS} 个交易日（{cutoff} 起）资金流：{len(rows)} 行"
            f"（XQ {counts['XQ']} / DC {counts['DC']} / THS {counts['THS']}）")

    def _render_flow(self, rows: list[tuple]):
        self.model_flow.removeRows(0, self.model_flow.rowCount())
        for values in rows:
            self.model_flow.appendRow(self._make_items(values))
        self.view_flow.viewport().update()
        self._refit()

    def _show_context_menu(self, pos):
        index = self.view_focus.indexAt(pos)
        if not index.isValid():
            return

        view_focus = self.view_focus
        view_focus.selectRow(index.row())
        model = self.model_focus
        row = index.row()
        rowid = model.index(row, self.COL_ROWID).data()
        code = model.index(row, self.COL_CODE).data()
        name = model.index(row, self.COL_NAME).data() or ""
        if not code:
            return

        try:
            ftype = int(float(model.index(row, self.COL_TYPE).data() or 0))
        except (TypeError, ValueError):
            ftype = 0

        menu = QMenu(self.view_focus)

        act_history = menu.addAction("查看实时历史流向")
        act_history.setData("realtime_history")
        act_history.setEnabled(self.owner is not None)

        act_type = menu.addAction("普通关注" if ftype == 1 else "重点关注")
        act_type.setData("toggle_type")
        act_type.setEnabled(self.owner is not None)

        menu.addSeparator()

        act_remove = menu.addAction(self.REMOVE_LABEL)
        act_remove.setData("remove")

        act_copy = menu.addAction("复制股票代码")
        act_copy.setData("copy")

        chosen = menu.exec(self.view_focus.viewport().mapToGlobal(pos))
        if chosen is None:
            return

        action = chosen.data()
        if action == "realtime_history" and self.owner is not None:
            self.owner.show_realtime_history(str(code), str(name))
        elif action == "toggle_type" and self.owner is not None and rowid is not None:
            if self.owner.set_focus_type_in_table(
                    self.TABLE, int(rowid), 0 if ftype == 1 else 1):
                self.refresh()
        elif action == "remove" and self.owner is not None and self.REMOVE_METHOD:
            getattr(self.owner, self.REMOVE_METHOD)(rowid, str(code), str(name))
        elif action == "copy":
            QApplication.clipboard().setText(str(code))

    @staticmethod
    def _make_items(values) -> list[QStandardItem]:
        items = []
        for value in values:
            item = QStandardItem()
            if value is not None and value != "":
                item.setData(value, Qt.ItemDataRole.DisplayRole)
            item.setEditable(False)
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            items.append(item)
        return items

    def _refit(self):
        fit_view_to_width(self.view_focus, min_col=52, max_col=220)
        fit_view_to_width(self.view_flow, min_col=84, max_col=230)

        for col in range(self.model_focus.columnCount()):
            title = str(self.model_focus.headerData(
                col, Qt.Orientation.Horizontal) or "")
            if title == ROW_NO_TITLE:
                self.view_focus.setColumnWidth(col, 52)
                break

    def eventFilter(self, obj, event):
        if obj in (self.view_focus, self.view_flow) and event.type() == QEvent.Type.Resize:
            self._fit_timer.start()
        return super().eventFilter(obj, event)


class RiseLimitFocusPanel(SimpleFocusPanel):
    TABLE = RISE_FOCUS_TABLE
    DAYS = RISE_FOCUS_DAYS
    REMOVE_LABEL = "Remove Rise2Limit Focus"
    REMOVE_METHOD = "remove_rise_focus"
    TIP_NAME = RISE_FOCUS_TABLE


class DropLimitFocusPanel(SimpleFocusPanel):
    TABLE = DROP_FOCUS_TABLE
    DAYS = DROP_FOCUS_DAYS
    REMOVE_LABEL = "Remove Drop2Limit Focus"
    REMOVE_METHOD = "remove_drop_focus"
    TIP_NAME = DROP_FOCUS_TABLE


class DeltaFocusPanel(SimpleFocusPanel):
    TABLE = DELTA_FOCUS_TABLE
    DAYS = DELTA_FOCUS_DAYS
    REMOVE_LABEL = "Remove Delta Focus"
    REMOVE_METHOD = "remove_delta_focus"
    TIP_NAME = DELTA_FOCUS_TABLE


class WeekRiseFocusPanel(SimpleFocusPanel):
    TABLE = WEEK_RISE_FOCUS_TABLE
    DAYS = 40
    REMOVE_LABEL = "Remove WeekRise Focus"
    REMOVE_METHOD = "remove_week_rise_focus"
    TIP_NAME = WEEK_RISE_FOCUS_TABLE


# ------------------------- Delta 策略面板（第一个子页签） -------------------------
class DeltaStrategyPanel(QObject):
    """左表：Delta 命中的股票；右表：该股最近 40 日资金流（XQ/DC/THS），命中日标黄。"""

    HEADERS = ["行号", "交易日期", "股票代码", "股票名称", MV_TITLE,
               "价格", "净流入(万元)", "占比(%)"]
    FLOW_HEADERS = ["交易日", "收盘价", "涨幅(%)",
                    "主力资金流入XQ(万元)", "主力资金流入DC(万元)",
                    "主力资金流入THS(万元)"]

    COL_NO, COL_DATE, COL_CODE, COL_NAME, COL_MV = 0, 1, 2, 3, 4
    COL_PRICE, COL_FLOW, COL_RATIO = 5, 6, 7

    def __init__(self, view_delta: QTableView, view_flow: QTableView,
                 db: QSqlDatabase, owner: "Widget" = None):
        super().__init__(view_delta)
        self.view_delta = view_delta
        self.view_flow = view_flow
        self.db = db
        self.owner = owner
        self.flow_cutoff = None
        self.highlight_dates: set[str] = set()
        self.percent = float(DELTA_PERCENT_DEFAULT)
        self.ratio = self.percent / 100.0

        self.delta_focus_codes: set[str] = (
            owner.delta_focus_codes
            if owner is not None and hasattr(owner, "delta_focus_codes")
            else set()
        )

        self.model_delta = QStandardItemModel(0, len(self.HEADERS), self)
        self.model_delta.setHorizontalHeaderLabels(self.HEADERS)
        self.model_flow = QStandardItemModel(0, len(self.FLOW_HEADERS), self)
        self.model_flow.setHorizontalHeaderLabels(self.FLOW_HEADERS)

        apply_table_style(view_delta)
        apply_table_style(view_flow)
        view_delta.setModel(self.model_delta)
        view_flow.setModel(self.model_flow)

        view_delta.setItemDelegate(
            DeltaRowDelegate(view_delta, self.delta_focus_codes))
        view_flow.setItemDelegate(
            DeltaFlowDelegate(view_flow, self._is_highlight_row))

        view_delta.selectionModel().currentRowChanged.connect(self._on_current_changed)

        view_delta.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        view_delta.customContextMenuRequested.connect(self._show_context_menu)

        self._fit_timer = QTimer(self)
        self._fit_timer.setSingleShot(True)
        self._fit_timer.setInterval(60)
        self._fit_timer.timeout.connect(self._refit)
        view_delta.installEventFilter(self)
        view_flow.installEventFilter(self)

        self.load()

    def load(self):
        self.percent = load_delta_percent(self.db)
        self.ratio = self.percent / 100.0

        need = max(int(DELTA_WINDOW_DAYS) + int(DELTA_AVG_DAYS),
                   int(DELTA_LIMIT_DAYS), int(DELTA_FLOW_DAYS))
        try:
            dates = _query_bound(
                self.db,
                'SELECT DISTINCT "TradeDate" FROM "IndividualFundFlow_DC" '
                'ORDER BY "TradeDate" DESC LIMIT %d' % need,
                [])
        except Exception as exc:
            self.view_delta.setToolTip(f"读取交易日失败：{exc}")
            self._render_delta([])
            return

        if len(dates) < int(DELTA_AVG_DAYS) + 2:
            self.view_delta.setToolTip("交易日不足，无法计算前 20 日均值")
            self._render_delta([])
            return

        scan_cutoff = str(dates[-1][0])[:10]
        disp_idx = min(int(DELTA_WINDOW_DAYS), len(dates)) - 1
        display_cutoff = str(dates[disp_idx][0])[:10]
        limit_idx = min(int(DELTA_LIMIT_DAYS), len(dates)) - 1
        limit_cutoff = str(dates[limit_idx][0])[:10]
        flow_idx = min(int(DELTA_FLOW_DAYS), len(dates)) - 1
        self.flow_cutoff = str(dates[flow_idx][0])[:10]

        try:
            rows = _query_bound(
                self.db, DELTA_SQL,
                [scan_cutoff,
                 int(DELTA_AVG_DAYS),
                 int(DELTA_AVG_DAYS),
                 float(DELTA_SMALL_FLOW),
                 int(DELTA_AVG_DAYS),
                 limit_cutoff,
                 int(DELTA_AVG_DAYS),
                 float(self.ratio),
                 float(DELTA_PRICE_MAX),
                 int(DELTA_SMALL_MAX_DAYS),
                 display_cutoff])
        except Exception as exc:
            self.view_delta.setToolTip(f"查询 Delta 策略失败：{exc}")
            self._render_delta([])
            return

        self._render_delta(rows)
        self.view_delta.setToolTip(
            f"最近 {DELTA_WINDOW_DAYS} 个交易日（{display_cutoff} 起）："
            f"净流入非 0、|净流入| < 前 {DELTA_AVG_DAYS} 日均值 × "
            f"{self.percent:g}%（Settings.{DELTA_PERCENT_KEY}）、"
            f"当日价格 < {DELTA_PRICE_MAX:g}、"
            f"前 {DELTA_AVG_DAYS} 日内 |净流入| < {DELTA_SMALL_FLOW:g} 的天数 "
            f"≤ {DELTA_SMALL_MAX_DAYS}、"
            f"最近 {DELTA_LIMIT_DAYS} 个交易日内有涨停 / 跌停：{len(rows)} 条"
            f"（浅蓝底 = 已在 DeltaFocusStock）")

        if rows:
            self.view_delta.selectRow(0)
        else:
            self._render_flow([])

    def _render_delta(self, rows: list[list]):
        self.model_delta.removeRows(0, self.model_delta.rowCount())
        for seq, r in enumerate(rows, start=1):
            date, code, name, price, flow, avg_prev = (
                r[0], r[1], r[2], r[3], r[4], r[5])
            mv = r[6] if len(r) > 6 else None
            try:
                price_v = None if price is None else round(float(price), 2)
            except (TypeError, ValueError):
                price_v = None
            try:
                flow_v = float(flow or 0.0)
                avg_v = float(avg_prev or 0.0)
                ratio = (abs(flow_v) / avg_v * 100.0) if avg_v > 0 else None
            except (TypeError, ValueError):
                flow_v, ratio = None, None

            values = (seq, str(date)[:10], code, name, _clean_mv(mv), price_v,
                      None if flow_v is None else round(flow_v, 2),
                      None if ratio is None else round(ratio, 1))
            self.model_delta.appendRow(self._make_items(values))
        self._refit()

    def _show_context_menu(self, pos):
        index = self.view_delta.indexAt(pos)
        if not index.isValid():
            return

        self.view_delta.selectRow(index.row())

        model = self.model_delta
        row = index.row()
        code = model.index(row, self.COL_CODE).data()
        name = model.index(row, self.COL_NAME).data() or ""
        if not code:
            return

        code_text = str(code)
        name_text = str(name)
        owner = self.owner
        already = owner is not None and owner.is_delta_focused(code_text)

        menu = QMenu(self.view_delta)
        act_delta = menu.addAction(
            "已在 DeltaFocusStock 中" if already else "Add Delta Focus")
        act_delta.setData("delta_focus")
        act_delta.setEnabled(not already and owner is not None)

        act_copy = menu.addAction("复制股票代码")
        act_copy.setData("copy")

        chosen = menu.exec(self.view_delta.viewport().mapToGlobal(pos))
        if chosen is None:
            return

        action = chosen.data()
        if action == "delta_focus":
            owner.add_delta_focus(code_text, name_text)
            self.view_delta.viewport().update()
        elif action == "copy":
            QApplication.clipboard().setText(code_text)

    def _on_current_changed(self, current, previous):
        if not current.isValid():
            self._render_flow([])
            return
        code = self.model_delta.index(current.row(), self.COL_CODE).data()
        self._load_flow("" if code is None else str(code))

    def _load_flow(self, code: str):
        if not code or not self.flow_cutoff:
            self._render_flow([])
            return

        cutoff = self.flow_cutoff
        try:
            sources = _load_flow_sources(self.db, code)
        except Exception as exc:
            self.highlight_dates = set()
            self._render_flow([])
            self.view_flow.setToolTip(f"查询资金流失败：{exc}")
            return

        self.highlight_dates = self._compute_delta_dates(sources.get(DC_TABLE, []))

        for table in sources:
            sources[table] = [r for r in sources[table] if str(r[0])[:10] >= cutoff]

        merged, counts, _matched = _merge_flows(sources, code)
        rows = [(m[0], m[3], m[4], m[5], m[6], m[7]) for m in merged]
        self._render_flow(rows)

        marks = len(self.highlight_dates)
        self.view_flow.setToolTip(
            f"{code} 最近 {DELTA_FLOW_DAYS} 个交易日（{cutoff} 起）资金流："
            f"{len(rows)} 行（XQ {counts['XQ']} / DC {counts['DC']} / THS {counts['THS']}）；"
            f"黄色行 = 该日同时满足 |净流入| < 前 {DELTA_AVG_DAYS} 日均值 × "
            f"{self.percent:g}%、价格 < {DELTA_PRICE_MAX:g}、"
            f"前 {DELTA_AVG_DAYS} 日内小额(< {DELTA_SMALL_FLOW:g})天数 ≤ "
            f"{DELTA_SMALL_MAX_DAYS}（共 {marks} 天）")

    def _compute_delta_dates(self, rows: list[list]) -> set[str]:
        dates: set[str] = set()
        history: list[float] = []
        ratio = self.ratio
        avg_days = int(DELTA_AVG_DAYS)
        small_max = int(DELTA_SMALL_MAX_DAYS)

        for r in rows:
            try:
                flow = float(r[5])
            except (TypeError, ValueError):
                continue
            if flow == 0:
                continue

            if len(history) >= avg_days:
                window = history[-avg_days:]
                avg = sum(abs(x) for x in window) / len(window)
                small = sum(1 for x in window if abs(x) < DELTA_SMALL_FLOW)
                try:
                    price = float(r[3])
                except (TypeError, ValueError):
                    price = None

                if (avg > 0
                        and abs(flow) < ratio * avg
                        and price is not None
                        and price < DELTA_PRICE_MAX
                        and small <= small_max):
                    dates.add(str(r[0])[:10])

            history.append(flow)

        return dates

    def _is_highlight_row(self, index) -> bool:
        if not self.highlight_dates:
            return False
        model = index.model()
        if model is not self.model_flow:
            return False
        value = model.index(index.row(), 0).data()
        return str(value or "")[:10] in self.highlight_dates

    def _render_flow(self, rows: list[tuple]):
        self.model_flow.removeRows(0, self.model_flow.rowCount())
        for values in rows:
            self.model_flow.appendRow(self._make_items(values))
        self.view_flow.viewport().update()
        self._refit()

    @staticmethod
    def _make_items(values) -> list[QStandardItem]:
        items = []
        for value in values:
            item = QStandardItem()
            if value is not None:
                item.setData(value, Qt.ItemDataRole.DisplayRole)
            item.setEditable(False)
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            items.append(item)
        return items

    def _refit(self):
        fit_view_to_width(self.view_delta, min_col=50, max_col=220)
        fit_view_to_width(self.view_flow, min_col=84, max_col=230)

    def eventFilter(self, obj, event):
        if obj in (self.view_delta, self.view_flow) and event.type() == QEvent.Type.Resize:
            self._fit_timer.start()
        return super().eventFilter(obj, event)


# ------------------------- 明细窗口 -------------------------
class StockDetailDialog(QDialog):
    def __init__(self, code: str, name: str, table: str, db: QSqlDatabase, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.table = table
        self.setWindowTitle(f"{code} {name} · {table} · 最近 {DETAIL_DAYS} 个交易日")
        self.resize(1240, 560)
        self._fitted = False

        self.model = QSqlQueryModel(self)
        self.view = QTableView(self)
        apply_table_style(self.view)
        self.view.setModel(self.model)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.addWidget(self.view)

        self._load(code, db)

    def _load(self, code: str, db: QSqlDatabase):
        sql = DETAIL_SQL[self.table].format(
            code=_sql_quote(_code_core(code)),
            code_norm=_norm('"StockCode"'),
            limit=int(DETAIL_DAYS),
        )
        self.model.setQuery(sql, db)
        err = self.model.lastError()
        if err.isValid():
            QMessageBox.warning(self, "明细查询失败", err.text())
            return

        while self.model.canFetchMore():
            self.model.fetchMore()

    def showEvent(self, event):
        super().showEvent(event)
        if not self._fitted:
            self._fitted = True
            QTimer.singleShot(0, self._fit_columns)

    def _fit_columns(self):
        fit_columns(self.view, min_col=88, max_col=200)


# ------------------------- 资金流向窗口（XQ / DC / THS） -------------------------
class StockFlowDialog(QDialog):
    HEADERS = [
        "交易日", "股票代码", "股票名称", MV_TITLE, "收盘价", "涨幅(%)",
        "主力净流入XQ(万元)", "主力净流入DC(万元)", "主力净流入THS(万元)",
    ]

    def __init__(self, code: str, name: str, db: QSqlDatabase,
                 parent=None, cache: dict | None = None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.code = code
        self.name = name
        self.db = db
        self._cache = cache
        self._fitted = False

        self.setWindowTitle(f"{code} {name} · 资金流向（XQ / DC / THS）")
        self.resize(1280, 620)

        self.model = QStandardItemModel(0, len(self.HEADERS), self)
        self.model.setHorizontalHeaderLabels(self.HEADERS)

        self.view = QTableView(self)
        apply_table_style(self.view)
        self.view.setModel(self.model)

        self.status = QLabel("正在加载…", self)
        self.status.setWordWrap(True)
        self.status.setStyleSheet("color:#555; padding:2px 4px;")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.addWidget(self.view)
        layout.addWidget(self.status)

    def start(self):
        QTimer.singleShot(0, self.load)

    def load(self):
        key = _code_core(self.code)

        if self._cache is not None and key in self._cache:
            merged, counts, matched = self._cache[key]
            self._render(merged)
            self._set_status(counts, matched)
            return

        try:
            sources = _load_flow_sources(self.db, self.code)
        except Exception as exc:
            self.status.setText(f"查询失败：{exc}")
            return

        merged, counts, matched = _merge_flows(sources, self.code)
        if self._cache is not None:
            self._cache[key] = (merged, counts, matched)

        self._render(merged)
        self._set_status(counts, matched)

    def _render(self, rows: list[tuple]):
        self.model.removeRows(0, self.model.rowCount())
        for row in rows:
            mv = row[8] if len(row) > 8 else None
            values = [row[0], row[1], row[2], _clean_mv(mv),
                      row[3], row[4], row[5], row[6], row[7]]
            items = []
            for value in values:
                item = QStandardItem()
                if value is not None:
                    item.setData(value, Qt.ItemDataRole.DisplayRole)
                item.setEditable(False)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                items.append(item)
            self.model.appendRow(items)

        if not self._fitted:
            self._fitted = True
            QTimer.singleShot(0, self._fit_columns)
        else:
            self._fit_columns()

    def _set_status(self, counts: dict, matched: int):
        core = _code_core(self.code)
        head = (f"归一化代码：{core}　DC 行数：{counts['DC']}　"
                f"XQ 行数：{counts['XQ']}　THS 行数：{counts['THS']}　"
                f"XQ/DC 匹配：{matched}")
        if matched == 0:
            if counts["XQ"] == 0:
                reason = "XQ 表中没有该代码"
            elif counts["DC"] == 0:
                reason = "DC 表中没有该代码"
            else:
                reason = "XQ / DC 都有数据，但交易日对不上"
            self.status.setText(f"{head}　→ {reason}")
        else:
            self.status.setText(f"{head}　（按交易日配对成功）")

    def showEvent(self, event):
        super().showEvent(event)
        if not self._fitted and self.model.rowCount() > 0:
            self._fitted = True
            QTimer.singleShot(0, self._fit_columns)

    def _fit_columns(self):
        fit_columns(self.view, min_col=80, max_col=210)


# ------------------------- 评论对话框 -------------------------
class CommentDialog(QDialog):
    def __init__(self, title: str, code: str, name: str, text: str = "", parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"{title} · {code} {name}")
        self.resize(560, 320)

        self.edit = QTextEdit(self)
        self.edit.setPlaceholderText("输入对该股票的评论…")
        self.edit.setPlainText(text)
        self.edit.moveCursor(self.edit.textCursor().MoveOperation.End)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel,
            self,
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.addWidget(self.edit)
        layout.addWidget(buttons)

    def text(self) -> str:
        return self.edit.toPlainText().strip()


# ------------------------- 主关注名单面板 -------------------------
class FocusStockPanel(QObject):
    """左表：FocusStock 关注名单；右表：选中股票最近的资金流（XQ / DC / THS）。"""

    FOCUS_SQL = """
        SELECT ROW_NUMBER() OVER (
                   ORDER BY "FocusType" DESC, "FocusDate" DESC, "StockCode"
               ) AS "行号",
               rowid AS "_rowid",
               "FocusDate" AS "关注日期",
               "StockCode" AS "股票代码",
               "StockName" AS "名称",
               (SELECT m."MV"
                  FROM "IndividualFundFlow_DC" m
                 WHERE {mv_code} = {mv_focus}
                   AND m."MV" IS NOT NULL
                 ORDER BY m."TradeDate" DESC
                 LIMIT 1) AS "MV(亿元)",
               CASE "FocusType" WHEN 1 THEN '重点关注' ELSE '普通关注' END AS "关注类型",
               "FocusType" AS "_focus_type"
        FROM "FocusStock"
        ORDER BY "FocusType" DESC, "FocusDate" DESC, "StockCode";
    """

    FLOW_HEADERS = ["交易日", "收盘价", "涨幅(%)",
                    "主力资金流入XQ(万元)", "主力资金流入DC(万元)",
                    "主力资金流入THS(万元)"]
    FLOW_DAYS = 40

    def __init__(self, view_focus: QTableView, view_flow: QTableView,
                 db: QSqlDatabase, owner: "Widget"):
        super().__init__(view_focus)
        self.db = db
        self.owner = owner
        self.view_focus = view_focus
        self.view_flow = view_flow
        self.flow_cutoff = None

        self.model_focus = QSqlQueryModel(self)
        self.model_flow = QStandardItemModel(0, len(self.FLOW_HEADERS), self)
        self.model_flow.setHorizontalHeaderLabels(self.FLOW_HEADERS)
        self._col_code = 3
        self._col_name = 4
        self._col_type = 7
        self._col_rowid = 1

        for view in (view_focus, view_flow):
            apply_table_style(view)
            view.installEventFilter(self)

        self.view_focus.setItemDelegate(
            FocusTypeDelegate(self.view_focus, self._focus_type_of))

        view_focus.setModel(self.model_focus)
        view_flow.setModel(self.model_flow)

        view_focus.selectionModel().currentRowChanged.connect(self._on_current_changed)
        view_focus.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        view_focus.customContextMenuRequested.connect(self._show_context_menu)

        self._fit_timer = QTimer(self)
        self._fit_timer.setSingleShot(True)
        self._fit_timer.setInterval(60)
        self._fit_timer.timeout.connect(self._refit)

        self.refresh()

    def _refit(self):
        fit_view_to_width(self.view_focus, min_col=90, max_col=260)

        for col in range(self.model_focus.columnCount()):
            title = str(self.model_focus.headerData(
                col, Qt.Orientation.Horizontal) or "")
            if title == ROW_NO_TITLE:
                self.view_focus.setColumnWidth(col, 56)
                break

        if self.model_flow.columnCount() > 0:
            fit_view_to_width(self.view_flow, min_col=84, max_col=230)

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.Resize and obj in (self.view_focus,
                                                          self.view_flow):
            self._fit_timer.start()
        return super().eventFilter(obj, event)

    def refresh(self):
        previous_row = self.view_focus.currentIndex().row()
        previous_code = ""
        index = self.view_focus.currentIndex()
        if index.isValid() and self._col_code >= 0:
            value = self.model_focus.index(index.row(), self._col_code).data()
            previous_code = "" if value is None else str(value)

        self.model_focus.setQuery(
            self.FOCUS_SQL.format(
                mv_code=_norm('m."StockCode"'),
                mv_focus=_norm('"FocusStock"."StockCode"')),
            self.db)
        err = self.model_focus.lastError()
        if err.isValid():
            QMessageBox.warning(self.view_focus, "关注名单查询失败", err.text())
            return

        while self.model_focus.canFetchMore():
            self.model_focus.fetchMore()

        self._col_code = self._column_index(self.model_focus, CODE_COL_TITLE)
        self._col_name = self._column_index(self.model_focus, NAME_COL_TITLE)
        self._col_type = self._column_index(self.model_focus, "_focus_type")
        self._col_rowid = self._column_index(self.model_focus, "_rowid")

        if self._col_rowid >= 0:
            self.view_focus.setColumnHidden(self._col_rowid, True)
        if self._col_type >= 0:
            self.view_focus.setColumnHidden(self._col_type, True)

        # 资金流窗口：最近 FLOW_DAYS 个交易日
        try:
            dates = _query_bound(
                self.db,
                'SELECT DISTINCT "TradeDate" FROM "IndividualFundFlow_DC" '
                'ORDER BY "TradeDate" DESC LIMIT %d' % int(self.FLOW_DAYS),
                [])
            self.flow_cutoff = (str(dates[-1][0])[:10] if dates else None)
        except Exception:
            self.flow_cutoff = None

        self._refit()

        if self.model_focus.rowCount() == 0:
            self._render_flow([])
            return

        # 优先保持原来选中的股票；该股票已被删除时，保持原来的行号位置
        target = None
        if previous_code and self._col_code >= 0:
            for row in range(self.model_focus.rowCount()):
                value = self.model_focus.index(row, self._col_code).data()
                if value is not None and _code_core(value) == _code_core(previous_code):
                    if (target is None
                            or abs(row - previous_row) < abs(target - previous_row)):
                        target = row

        if target is None:
            if previous_row is not None and previous_row >= 0:
                target = min(previous_row, self.model_focus.rowCount() - 1)
            else:
                target = 0

        self.view_focus.selectRow(target)

    def reload_flow(self):
        """外部数据变化后刷新右侧资金流。"""
        index = self.view_focus.currentIndex()
        if index.isValid():
            self._on_current_changed(index, None)
        else:
            self._render_flow([])

    def _on_current_changed(self, current, previous):
        if not current.isValid():
            self._render_flow([])
            return
        model = current.model()
        code = model.index(current.row(), self._col_code).data()
        self._load_flow("" if code is None else str(code))

    # ---------- 右侧资金流 ----------
    def _load_flow(self, code: str):
        if not code or not self.flow_cutoff:
            self._render_flow([])
            return

        cutoff = str(self.flow_cutoff)[:10]
        try:
            sources = _load_flow_sources(self.db, code)
        except Exception as exc:
            self._render_flow([])
            self.view_flow.setToolTip(f"查询资金流失败：{exc}")
            return

        for table in sources:
            sources[table] = [r for r in sources[table]
                              if str(r[0])[:10] >= cutoff]

        merged, counts, _matched = _merge_flows(sources, code)
        rows = [(m[0], m[3], m[4], m[5], m[6], m[7]) for m in merged]
        self._render_flow(rows)
        self.view_flow.setToolTip(
            f"{code} 最近 {self.FLOW_DAYS} 个交易日（{cutoff} 起）资金流："
            f"{len(rows)} 行（XQ {counts['XQ']} / DC {counts['DC']} / THS {counts['THS']}）")

    def _render_flow(self, rows: list[tuple]):
        self.model_flow.removeRows(0, self.model_flow.rowCount())
        for values in rows:
            items = []
            for value in values:
                item = QStandardItem()
                if value is not None:
                    item.setData(value, Qt.ItemDataRole.DisplayRole)
                item.setEditable(False)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                items.append(item)
            self.model_flow.appendRow(items)

        self.view_flow.viewport().update()
        self._refit()

    def _focus_type_of(self, index) -> int:
        if self._col_type < 0:
            return 0
        model = index.model()
        value = model.index(index.row(), self._col_type).data()
        try:
            return int(value or 0)
        except (TypeError, ValueError):
            return 0

    def current_code_name(self):
        index = self.view_focus.currentIndex()
        if not index.isValid():
            return "", ""
        model = index.model()
        row = index.row()
        code = model.index(row, self._col_code).data()
        name = ""
        if self._col_name >= 0:
            name = model.index(row, self._col_name).data() or ""
        return ("" if code is None else str(code)), ("" if name is None else str(name))

    def _show_context_menu(self, pos):
        index = self.view_focus.indexAt(pos)
        if not index.isValid():
            return

        self.view_focus.selectRow(index.row())
        code, name = self.current_code_name()
        if not code:
            return

        row = index.row()
        rowid = (self.model_focus.index(row, self._col_rowid).data()
                 if self._col_rowid >= 0 else None)
        ftype = self._focus_type_of(index)

        menu = QMenu(self.view_focus)
        act_flow = menu.addAction("显示资金流向（XQ / DC / THS）")
        act_flow.setData("flow")

        act_history = menu.addAction("查看实时历史流向")
        act_history.setData("realtime_history")

        act_toggle = menu.addAction("普通关注" if ftype == 1 else "重点关注")
        act_toggle.setData("toggle")

        menu.addSeparator()

        act_remove = menu.addAction("Remove Focus")
        act_remove.setData("remove")

        chosen = menu.exec(self.view_focus.viewport().mapToGlobal(pos))
        if chosen is None:
            return

        action = chosen.data()
        if action == "flow":
            self.owner.show_stock_flow(code, name)
        elif action == "realtime_history":
            self.owner.show_realtime_history(code, name)
        elif action == "toggle":
            if rowid is not None:
                self.owner.set_focus_type(int(rowid), 0 if ftype == 1 else 1)
        elif action == "remove":
            self.owner.remove_focus(int(rowid) if rowid is not None else None,
                                    code, name)

    @staticmethod
    def _column_index(model, title: str) -> int:
        for col in range(model.columnCount()):
            if str(model.headerData(col, Qt.Orientation.Horizontal) or "") == title:
                return col
        return -1


# ------------------------- 单个页签的表格控制器 -------------------------
class FundFlowTable(QObject):
    COL_PADDING = 28
    COL_MIN = 72
    COL_MAX = 260
    COL_ROW_NO_MIN = 56
    SAMPLE_ROWS = 50

    def __init__(self, view: QTableView, table: str, db: QSqlDatabase,
                 owner: "Widget", focused_codes: set[str]):
        super().__init__(view)
        if table not in ALLOWED_TABLES:
            raise ValueError(f"不允许的表名：{table}")

        self.view = view
        self.table = table
        self.db = db
        self.owner = owner
        self.focused_codes = focused_codes

        self.model = FundFlowQueryModel(self)
        self.inspect_col = self._find_column_name(
            ("Inpsect", "Inspect", "IsInspect", "NeedInspect"))
        self.has_inspect = bool(self.inspect_col)
        self.sql = FUND_FLOW_SQL_TEMPLATE.format(
            table=table,
            inspect_col=('\n        f."%s",' % self.inspect_col
                         if self.has_inspect else ""),
            inspect_filter=('\n  AND COALESCE("%s", 1) = 1' % self.inspect_col
                            if self.has_inspect else ""),
        )
        self._col_code = -1
        self._col_name = -1

        if not self.has_inspect:
            try:
                print(f"[StockTip] {table}: 未找到 Inpsect 列，当前列 = "
                      f"{_table_columns(self.db, table)}")
            except Exception:
                pass

        self._fit_timer = QTimer(self)
        self._fit_timer.setSingleShot(True)
        self._fit_timer.setInterval(60)
        self._fit_timer.timeout.connect(self.fit_columns)

        view.setModel(self.model)
        apply_table_style(view, focused_codes=focused_codes)

        header = view.horizontalHeader()
        header.setSectionsClickable(True)
        header.setSortIndicatorShown(True)
        header.setSortIndicator(-1, Qt.SortOrder.AscendingOrder)
        header.sectionClicked.connect(self._on_header_clicked)

        view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        view.customContextMenuRequested.connect(self._show_context_menu)
        view.doubleClicked.connect(self._open_detail)
        view.installEventFilter(self)

        self.load()

    def _on_header_clicked(self, column: int):
        """点击列名：升序 → 再点降序，SQL 层排序（可排 背离日 / 主力净流入 等任意列）。"""
        if column < 0:
            return

        header = self.view.horizontalHeader()
        current = header.sortIndicatorSection()
        order = header.sortIndicatorOrder()

        if column == current and current >= 0:
            order = (Qt.SortOrder.DescendingOrder
                     if order == Qt.SortOrder.AscendingOrder
                     else Qt.SortOrder.AscendingOrder)
        else:
            order = Qt.SortOrder.AscendingOrder

        header.setSortIndicator(column, order)
        self.model.sort(column, order)
        self.model.fetch_all()

        self._col_code = self._find_column(CODE_COL_TITLE)
        self._col_name = self._find_column(NAME_COL_TITLE)
        QTimer.singleShot(0, self.fit_columns)

    def load(self) -> bool:
        ok = False
        err = ""
        for _ in range(3):
            ok = self.model.refresh(self.sql, self.db)
            if ok:
                break
            err = self.model.error_text
            if not _is_locked_error(err):
                break
            time.sleep(0.5)

        if not ok:
            QMessageBox.warning(
                self.view, "SQL 执行失败",
                f"表：{self.table}\n\n{err}\n\n"
                "若提示 database is locked，通常是抓取程序正在写库，或数据库位于网络盘上。",
            )
            return False

        self.model.fetch_all()
        self._col_code = self._find_column(CODE_COL_TITLE)
        self._col_name = self._find_column(NAME_COL_TITLE)

        QTimer.singleShot(0, self.fit_columns)
        return True

    def _find_column(self, title: str) -> int:
        for col in range(self.model.columnCount()):
            if str(self.model.headerData(col, Qt.Orientation.Horizontal) or "") == title:
                return col
        return -1

    def _find_column_name(self, candidates) -> str:
        """按候选名（不区分大小写）返回表里真实存在的列名，找不到返回空串。"""
        try:
            cols = _table_columns(self.db, self.table)
        except Exception:
            return ""

        by_lower = {str(c).lower(): str(c) for c in cols}
        for name in candidates:
            real = by_lower.get(str(name).lower())
            if real:
                return real
        return ""

    def row_code_name(self, row: int):
        if self._col_code < 0 or row < 0:
            return "", ""
        code = self.model.index(row, self._col_code).data()
        name = ""
        if self._col_name >= 0:
            name = self.model.index(row, self._col_name).data() or ""
        return ("" if code is None else str(code)), ("" if name is None else str(name))

    def _show_context_menu(self, pos):
        index = self.view.indexAt(pos)
        if not index.isValid():
            return

        code, name = self.row_code_name(index.row())
        if not code:
            return

        self.view.selectRow(index.row())

        menu = QMenu(self.view)
        act_detail = menu.addAction(f"查看 {code} 最近 {DETAIL_DAYS} 个交易日")
        act_detail.setData("detail")

        act_flow = menu.addAction("查看资金流向（XQ / DC / THS）")
        act_flow.setData("flow")

        act_copy = menu.addAction("复制股票代码")
        act_copy.setData("copy")

        menu.addSeparator()

        act_skip_row = menu.addAction("不考察（仅该背离日）")
        act_skip_row.setData("inspect_row")

        act_skip_all = menu.addAction("不考察（该股票全部背离）")
        act_skip_all.setData("inspect_all")

        if not self.has_inspect:
            tip = f"{self.table} 中没有 Inpsect / Inspect 列，无法设置"
            for act in (act_skip_row, act_skip_all):
                act.setEnabled(False)
                act.setToolTip(tip)

        already = self.owner.is_focused(code)
        act_focus = menu.addAction("已在今日关注名单中" if already else "Add Focus")
        act_focus.setData("focus")
        act_focus.setEnabled(not already)

        chosen = menu.exec(self.view.viewport().mapToGlobal(pos))
        if chosen is None:
            return

        action = chosen.data()
        if action == "detail":
            self.owner.show_stock_detail(code, name, self.table)
        elif action == "flow":
            self.owner.show_stock_flow(code, name)
        elif action == "copy":
            QApplication.clipboard().setText(code)
        elif action == "focus":
            self.owner.add_focus(code, name)
        elif action == "inspect_row":
            self._mark_not_inspected(
                code, name, self._row_divergence_date(index.row()), False)
        elif action == "inspect_all":
            self._mark_not_inspected(code, name, "", True)

    # ---------- 不考察（Inpsect = 0） ----------
    def _column_index(self, title: str) -> int:
        model = self.view.model()
        if model is None:
            return -1
        for col in range(model.columnCount()):
            if str(model.headerData(col, Qt.Orientation.Horizontal) or "") == title:
                return col
        return -1

    def _row_divergence_date(self, row: int) -> str:
        col = self._column_index("背离日")
        if col < 0:
            col = self._column_index("TradeDate")
        if col < 0:
            return ""
        value = self.model.index(row, col).data()
        return "" if value is None else str(value)[:10]

    def _set_inspect_off(self, code: str, date: str, whole_stock: bool) -> int:
        """把 Inpsect 置 0；whole_stock=True 时作用于该股票全部背离日。"""
        owner = self.owner
        ensure = getattr(owner, "_ensure_write_db", None) if owner is not None else None
        if not callable(ensure):
            return -1
        try:
            db = ensure()
        except Exception:
            db = None
        if db is None:
            return -1

        core = _code_core(code)
        code_norm = CODE_NORM.format(col='"StockCode"')
        column = self.inspect_col or "Inpsect"

        if whole_stock:
            sql = 'UPDATE "%s" SET "%s" = 0 WHERE %s = ?' % (
                self.table, column, code_norm)
            params = [core]
        else:
            sql = ('UPDATE "%s" SET "%s" = 0 '
                   'WHERE "TradeDate" = ? AND %s = ?' % (
                       self.table, column, code_norm))
            params = [date, core]

        query = QSqlQuery(db)
        query.prepare(sql)
        for value in params:
            query.addBindValue(value)
        ok = query.exec()
        affected = query.numRowsAffected() if ok else -1
        err = query.lastError().text()
        query.finish()

        if not ok:
            QMessageBox.critical(self.view, "不考察失败", err)
            return -1
        return max(int(affected or 0), 0)

    def _mark_not_inspected(self, code: str, name: str, date: str,
                            whole_stock: bool):
        if not self.has_inspect:
            return

        if not whole_stock and not date:
            QMessageBox.warning(
                self.view, "不考察", "无法确定该行的背离日，操作已取消。")
            return

        scope = ("该股票的全部背离记录" if whole_stock
                 else f"{date} 这一条背离记录")

        answer = QMessageBox.question(
            self.view, "不考察",
            f"确定把 {code} {name} 的{scope}设为“不需要考察”吗？\n\n"
            f"设置后 {self.table} 页面将不再显示这些记录；"
            f"如需恢复，可在数据库里把 Inpsect 改回 1。",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return

        affected = self._set_inspect_off(code, date, whole_stock)
        if affected < 0:
            return

        self.load()
        QMessageBox.information(
            self.view, "不考察",
            f"已把 {code} {name} 的 {affected} 条记录设为“不需要考察”，页面已刷新。")

    def _open_detail(self, index):
        if not index.isValid():
            return
        code, name = self.row_code_name(index.row())
        if code:
            self.owner.show_stock_detail(code, name, self.table)

    def eventFilter(self, obj, event):
        if obj is self.view and event.type() == QEvent.Type.Resize:
            self._fit_timer.start()
        return super().eventFilter(obj, event)

    def _measure_widths(self) -> list[int]:
        model = self.view.model()
        if model is None or model.columnCount() == 0:
            return []

        body_fm = self.view.fontMetrics()
        head_fm = self.view.horizontalHeader().fontMetrics()
        rows = min(max(model.rowCount(), 0), self.SAMPLE_ROWS)

        widths = []
        for col in range(model.columnCount()):
            title = str(model.headerData(
                col, Qt.Orientation.Horizontal, Qt.ItemDataRole.DisplayRole) or "")
            min_w = self.COL_ROW_NO_MIN if title == ROW_NO_TITLE else self.COL_MIN

            w = head_fm.horizontalAdvance(title) + self.COL_PADDING
            for row in range(rows):
                txt = model.index(row, col).data(Qt.ItemDataRole.DisplayRole)
                if txt is None or txt == "":
                    continue
                w = max(w, body_fm.horizontalAdvance(str(txt)) + 20)

            widths.append(int(max(min_w, min(w, self.COL_MAX))))
        return widths

    def fit_columns(self):
        widths = self._measure_widths()
        if not widths:
            return

        avail = self.view.viewport().width()
        if avail <= 0:
            return

        n = len(widths)
        avail = max(avail, n * self.COL_MIN)
        total = sum(widths)

        if total < avail:
            extra = avail - total
            widths = [w + int(extra * w / total) for w in widths]
            widths[-1] += avail - sum(widths)
        elif total > avail:
            scale = avail / total
            widths = [max(self.COL_MIN, int(w * scale)) for w in widths]
            overflow = sum(widths) - avail
            for i in sorted(range(n), key=lambda k: widths[k], reverse=True):
                if overflow <= 0:
                    break
                cut = min(overflow, widths[i] - self.COL_MIN)
                widths[i] -= cut
                overflow -= cut

        for col, w in enumerate(widths):
            self.view.setColumnWidth(col, w)


# ------------------------- 主窗口 -------------------------
class Widget(QWidget):
    LIMIT_TAB_SPECS = (
        (LIMIT_TAB_UP, "m_tabRise2Limit", "m_tableViewRise2Limit", "up"),
        (LIMIT_TAB_DOWN, "m_tabDrop2Limit", "m_tableViewDrop2Limit", "down"),
    )

    FLOW_PAGE_SPECS = (
        (FLOW_DC_PAGE, FLOW_DC_TITLE, FLOW_DC_VIEW, DC_TABLE),
        (FLOW_XQ_PAGE, FLOW_XQ_TITLE, FLOW_XQ_VIEW, XQ_TABLE),
        (FLOW_THS_PAGE, FLOW_THS_TITLE, FLOW_THS_VIEW, THS_TABLE),
    )

    def __init__(self, parent=None):
        super().__init__(parent)
        self.ui = Ui_m_MainUI()
        self.ui.setupUi(self)
        # 默认窗口稍大一些，避免新增的左右分栏表格默认就出现横向滚动条
        self.resize(1360, 800)
        self.setMinimumSize(1000, 640)

        self.db = None
        self.write_db = None
        self.tables: list[FundFlowTable] = []
        self.limit_panels: list[LimitStocksPanel] = []
        self.ranking_panel: LimitRankingPanel | None = None
        self.rise_focus_panel: RiseLimitFocusPanel | None = None
        self.rise_study_panel: RiseCharacterizationPanel | None = None
        self.rise_inspect_panel: RiseInspectPanel | None = None
        self.drop_focus_panel: DropLimitFocusPanel | None = None
        self.delta_panel: DeltaStrategyPanel | None = None
        self.delta_focus_panel: DeltaFocusPanel | None = None
        self.focus_panel: FocusStockPanel | None = None
        self.realtime_panel: RealTimeFlowPanel | None = None
        self.realtime_vip_panel: RealTimeFlowPanel | None = None
        self.week_rise_panel: WeekRisePanel | None = None
        self.week_rise_focus_panel: WeekRiseFocusPanel | None = None
        self._detail_dialogs = []
        self.chart_ratio: QChartView | None = None
        self.chart_limit: QChartView | None = None
        self.finders: list[TableFinder] = []
        self.focused_codes: set[str] = set()
        self.rise_focus_codes: set[str] = set()
        self.drop_focus_codes: set[str] = set()
        self.delta_focus_codes: set[str] = set()
        self.week_rise_focus_codes: set[str] = set()
        self.important_codes: set[str] = set()   # 四个关注表中 FocusType = 1 的股票
        self.vip_codes: set[str] = set()         # VIP 表中的股票
        self._flow_cache: dict[str, tuple] = {}

        self._init_db()
        self._ensure_find_history_table()

        if self.db is not None and self.db.isOpen():
            self._reload_focused_codes()
            self._reload_rise_focus_codes()
            self._reload_drop_focus_codes()
            self._reload_delta_focus_codes()
            self._reload_week_rise_focus_codes()
            self._reload_important_codes()
            self._reload_vip_codes()

            self._setup_individual_fund_flow()
            self.tables = [
                FundFlowTable(view, table, self.db, self, self.focused_codes)
                for view, table in self._flow_views
            ]
            self._setup_market_temperature()
            self.refresh_charts()
            self._setup_limit_tabs()
            self._setup_ranking_panel()
            self._setup_rise_study_tab()
            self._setup_rise_inspect_tab()
            self._setup_rise_focus_tab()
            self._setup_drop_focus_tab()
            self._setup_delta_tab()
            self._setup_delta_focus_tab()
            self._setup_focus_tab()
            self._setup_realtime_tab()
            self._setup_week_rise_tab()
            self._setup_finders()

        self._apply_responsive_layout()

        QShortcut(QKeySequence("F5"), self, activated=self.reload_all)

    def _apply_responsive_layout(self):
        """补全布局：原 UI 使用绝对定位，窗口放大时控件不会跟着伸展。

        1) 主窗口根布局承载 m_tabWidgetMain，占满窗口；
        2) 所有 QTabWidget（含子页签）设为 Expanding 并纳入所在页面的布局；
        3) 页面中未进入布局的直接子控件补充进页面布局。
        """
        main = self.ui.m_tabWidgetMain

        root_layout = self.layout()
        if root_layout is None:
            root_layout = QVBoxLayout(self)
            root_layout.setContentsMargins(6, 6, 6, 6)
            root_layout.setSpacing(4)
        if root_layout.indexOf(main) < 0:
            root_layout.addWidget(main, 1)

        for tab in [main] + self.findChildren(QTabWidget):
            if tab is None:
                continue
            tab.setSizePolicy(QSizePolicy.Policy.Expanding,
                              QSizePolicy.Policy.Expanding)

            parent = tab.parentWidget()
            if parent is None or parent is self:
                continue
            parent_layout = parent.layout()
            if parent_layout is None:
                parent_layout = QVBoxLayout(parent)
                parent_layout.setContentsMargins(2, 2, 2, 2)
            if not self._layout_contains(parent_layout, tab):
                parent_layout.addWidget(tab)

        # 页面内仍停留在“绝对定位”状态的直接子控件，全部纳入页面布局
        pages = [self]
        for tab in [main] + self.findChildren(QTabWidget):
            if tab is None:
                continue
            for i in range(tab.count()):
                page = tab.widget(i)
                if page is not None:
                    pages.append(page)

        for page in pages:
            children = [w for w in page.children()
                        if isinstance(w, QWidget) and w.parentWidget() is page
                        and w.isWindow() is False]
            if not children:
                continue
            layout = page.layout()
            # 页面有多个直接子控件却没有布局时，才补布局；已有布局则补漏
            if layout is None:
                layout = QVBoxLayout(page)
                layout.setContentsMargins(2, 2, 2, 2)
            for child in children:
                if not self._layout_contains(layout, child):
                    layout.addWidget(child)

    @staticmethod
    def _layout_contains(layout, widget) -> bool:
        """递归判断 widget 是否已在 layout（或其子布局）中。"""
        if layout is None:
            return False
        for i in range(layout.count()):
            item = layout.itemAt(i)
            if item is None:
                continue
            if item.widget() is widget:
                return True
            if isinstance(item, QLayout) and Widget._layout_contains(item, widget):
                return True
        return False

    def _init_db(self):
        if not DB_PATH.exists():
            QMessageBox.critical(self, "数据库不存在", f"找不到数据库文件：\n{DB_PATH}")
            return

        self.db = QSqlDatabase.addDatabase("QSQLITE")
        self.db.setDatabaseName(str(DB_PATH))
        self.db.setConnectOptions(READ_OPTIONS)
        if not self.db.open():
            QMessageBox.critical(
                self, "数据库打不开",
                f"{DB_PATH}\n\n{self.db.lastError().text()}",
            )

    def _ensure_find_history_table(self):
        """FindHistory 表已由用户创建；这里只做兜底，保证缺失时也能正常工作。"""
        if self.db is None or not self.db.isOpen():
            return
        try:
            db = self._ensure_write_db()
            if db is not None:
                FindHistoryDB.ensure_table(db)
        except Exception:
            pass

    def _ensure_write_db(self):
        if self.write_db is not None and self.write_db.isOpen():
            return self.write_db

        if not DB_PATH.exists():
            QMessageBox.critical(self, "数据库不存在", f"找不到数据库文件：\n{DB_PATH}")
            return None

        if QSqlDatabase.contains(WRITE_CONNECTION):
            QSqlDatabase.removeDatabase(WRITE_CONNECTION)

        db = QSqlDatabase.addDatabase("QSQLITE", WRITE_CONNECTION)
        db.setDatabaseName(str(DB_PATH))
        db.setConnectOptions(WRITE_OPTIONS)
        if not db.open():
            QMessageBox.critical(self, "无法打开可写连接", db.lastError().text())
            QSqlDatabase.removeDatabase(WRITE_CONNECTION)
            return None

        self.write_db = db
        return db

    # ------------------------- 已关注集合 -------------------------
    def _reload_focused_codes(self):
        codes: set[str] = set()
        if self.db and self.db.isOpen():
            query = QSqlQuery(self.db)
            query.setForwardOnly(True)
            if query.exec('SELECT DISTINCT "StockCode" FROM "FocusStock"'):
                while query.next():
                    value = query.value(0)
                    if value is not None:
                        codes.add(_code_core(value))
            query.finish()

        self.focused_codes.clear()
        self.focused_codes.update(codes)
        self._repaint_tables()

    def _reload_rise_focus_codes(self):
        codes: set[str] = set()
        if self.db and self.db.isOpen():
            query = QSqlQuery(self.db)
            query.setForwardOnly(True)
            if query.exec('SELECT DISTINCT "StockCode" FROM "Rise2LimitFocusStock"'):
                while query.next():
                    value = query.value(0)
                    if value is not None:
                        codes.add(_code_core(value))
            query.finish()

        self.rise_focus_codes.clear()
        self.rise_focus_codes.update(codes)
        self._repaint_tables()

    def _reload_drop_focus_codes(self):
        codes: set[str] = set()
        if self.db and self.db.isOpen():
            query = QSqlQuery(self.db)
            query.setForwardOnly(True)
            if query.exec('SELECT DISTINCT "StockCode" FROM "Drop2LimitFocusStock"'):
                while query.next():
                    value = query.value(0)
                    if value is not None:
                        codes.add(_code_core(value))
            query.finish()

        self.drop_focus_codes.clear()
        self.drop_focus_codes.update(codes)
        self._repaint_tables()

    def _reload_delta_focus_codes(self):
        codes: set[str] = set()
        if self.db and self.db.isOpen():
            query = QSqlQuery(self.db)
            query.setForwardOnly(True)
            if query.exec('SELECT DISTINCT "StockCode" FROM "DeltaFocusStock"'):
                while query.next():
                    value = query.value(0)
                    if value is not None:
                        codes.add(_code_core(value))
            query.finish()

        self.delta_focus_codes.clear()
        self.delta_focus_codes.update(codes)
        self._repaint_tables()

    def _reload_week_rise_focus_codes(self):
        codes: set[str] = set()
        if self.db and self.db.isOpen():
            query = QSqlQuery(self.db)
            query.setForwardOnly(True)
            if query.exec('SELECT DISTINCT "StockCode" FROM "%s"'
                          % WEEK_RISE_FOCUS_TABLE):
                while query.next():
                    value = query.value(0)
                    if value is not None:
                        codes.add(_code_core(value))
            query.finish()

        self.week_rise_focus_codes.clear()
        self.week_rise_focus_codes.update(codes)
        self._repaint_tables()

    def _reload_important_codes(self):
        """重新加载四个关注表中 FocusType = 1 的股票，用于实时表浅橙标记。"""
        codes: set[str] = set()

        if self.db and self.db.isOpen():
            for table, _reload, _refresh in self.FOCUS_TABLE_SPECS:
                try:
                    rows = _query_rows(
                        self.db,
                        'SELECT DISTINCT "StockCode" FROM "%s" '
                        'WHERE COALESCE("FocusType", 0) = 1' % table)
                except Exception:
                    continue

                for r in rows:
                    if r and r[0] is not None:
                        codes.add(_code_core(r[0]))

        self.important_codes.clear()
        self.important_codes.update(codes)
        self._repaint_tables()

    def _reload_vip_codes(self):
        """重新加载 VIP 表中的股票代码集合。"""
        codes: set[str] = set()

        if self.db and self.db.isOpen():
            try:
                rows = _query_rows(
                    self.db, 'SELECT DISTINCT "StockCode" FROM "%s"' % VIP_TABLE)
            except Exception:
                rows = []

            for r in rows:
                if r and r[0] is not None:
                    codes.add(_code_core(r[0]))

        self.vip_codes.clear()
        self.vip_codes.update(codes)
        self._repaint_tables()

    def _repaint_tables(self):
        for table in self.tables:
            table.view.viewport().update()
        for panel in self.limit_panels:
            panel.view.viewport().update()
        if self.ranking_panel is not None:
            self.ranking_panel.view_rank.viewport().update()
        if self.delta_panel is not None:
            self.delta_panel.view_delta.viewport().update()
        if self.realtime_panel is not None:
            self.realtime_panel.view.viewport().update()
        if self.realtime_vip_panel is not None:
            self.realtime_vip_panel.view.viewport().update()
        if self.week_rise_panel is not None:
            self.week_rise_panel.view.viewport().update()
        if self.week_rise_focus_panel is not None:
            self.week_rise_focus_panel.view_focus.viewport().update()
        if self.rise_study_panel is not None:
            self.rise_study_panel.view.viewport().update()
        if self.rise_inspect_panel is not None:
            self.rise_inspect_panel.view.viewport().update()

    def _setup_finders(self):
        for table in self.tables:
            self.finders.append(TableFinder(table.view, self))

        for panel in self.limit_panels:
            self.finders.append(TableFinder(panel.view, self))

        if self.ranking_panel is not None:
            self.finders.append(TableFinder(self.ranking_panel.view_rank, self))

        if self.rise_focus_panel is not None:
            self.finders.append(TableFinder(self.rise_focus_panel.view_focus, self))

        if self.drop_focus_panel is not None:
            self.finders.append(TableFinder(self.drop_focus_panel.view_focus, self))

        if self.delta_panel is not None:
            self.finders.append(TableFinder(self.delta_panel.view_delta, self))

        if self.delta_focus_panel is not None:
            self.finders.append(TableFinder(self.delta_focus_panel.view_focus, self))

        if self.focus_panel is not None:
            self.finders.append(TableFinder(self.focus_panel.view_focus, self))

        if self.realtime_panel is not None:
            self.finders.append(TableFinder(self.realtime_panel.view, self))

        if self.realtime_vip_panel is not None:
            self.finders.append(TableFinder(self.realtime_vip_panel.view, self))

        if self.week_rise_panel is not None:
            self.finders.append(TableFinder(self.week_rise_panel.view, self))

        if self.week_rise_focus_panel is not None:
            self.finders.append(TableFinder(self.week_rise_focus_panel.view_focus, self))

        if self.rise_study_panel is not None:
            self.finders.append(TableFinder(self.rise_study_panel.view, self))

        if self.rise_inspect_panel is not None:
            self.finders.append(TableFinder(self.rise_inspect_panel.view, self))

        shortcut = QShortcut(QKeySequence(QKeySequence.StandardKey.Find), self)
        shortcut.activated.connect(self._on_find_shortcut)

    def _active_finder(self):
        widget = QApplication.focusWidget()
        while widget is not None:
            for finder in self.finders:
                if widget is finder.view:
                    return finder
            widget = widget.parentWidget()

        for finder in self.finders:
            if finder.view.isVisible():
                return finder
        return None

    def _on_find_shortcut(self):
        finder = self._active_finder()
        if finder is None:
            return
        finder.run(self)

    # ------------------------- IndividualFundFlow：DC / XQ / THS -------------------------
    def _ensure_flow_page(self, inner: QTabWidget, page_name: str,
                          page_title: str, view_name: str) -> QTableView:
        sub = inner.findChild(QWidget, page_name)
        if sub is None:
            sub = QWidget()
            sub.setObjectName(page_name)
            inner.addTab(sub, page_title)
        else:
            for i in range(inner.count()):
                if inner.widget(i) is sub:
                    inner.setTabText(i, page_title)
                    break

        view = sub.findChild(QTableView, view_name)
        if view is None:
            view = QTableView(sub)
            view.setObjectName(view_name)

        layout = self._layout_of(sub)
        if layout.indexOf(view) < 0:
            layout.addWidget(view)
        return view

    def _setup_individual_fund_flow(self):
        main = self.ui.m_tabWidgetMain
        page = self._find_tab_page(main, FLOW_TAB_TITLE, FLOW_TAB_OBJECT)
        if page is None:
            page = QWidget()
            page.setObjectName(FLOW_TAB_OBJECT)
            main.addTab(page, FLOW_TAB_TITLE)

        inner = page.findChild(QTabWidget)
        if inner is None:
            inner = QTabWidget(page)
            inner.setObjectName(FLOW_INNER_OBJECT)

        outer_layout = self._layout_of(page)
        if outer_layout.indexOf(inner) < 0:
            outer_layout.addWidget(inner)

        self._flow_views: list[tuple[QTableView, str]] = []
        for page_name, page_title, view_name, table in self.FLOW_PAGE_SPECS:
            view = self._ensure_flow_page(inner, page_name, page_title, view_name)
            self._flow_views.append((view, table))
        return self._flow_views

    # ------------------------- RealTime 页签 -------------------------
    def _setup_realtime_tab(self):
        main = self.ui.m_tabWidgetMain
        page = self._find_tab_page(main, REALTIME_TAB_TITLE, REALTIME_TAB_OBJECT)
        if page is None:
            page = QWidget()
            page.setObjectName(REALTIME_TAB_OBJECT)
            main.addTab(page, REALTIME_TAB_TITLE)

        # FocusStock 实时表：优先用新控件名，兼容旧控件名
        view = page.findChild(QTableView, REALTIME_FOCUS_VIEW_NAME)
        if view is None:
            view = page.findChild(QTableView, REALTIME_VIEW_NAME)
            if view is not None:
                view.setObjectName(REALTIME_FOCUS_VIEW_NAME)
        if view is None:
            view = QTableView(page)
            view.setObjectName(REALTIME_FOCUS_VIEW_NAME)

        view_vip = page.findChild(QTableView, REALTIME_VIP_VIEW_NAME)
        if view_vip is None:
            view_vip = QTableView(page)
            view_vip.setObjectName(REALTIME_VIP_VIEW_NAME)

        button = page.findChild(QPushButton, REALTIME_BTN_NAME)
        if button is None:
            button = QPushButton("Refresh", page)
            button.setObjectName(REALTIME_BTN_NAME)

        date_label = page.findChild(QLabel, REALTIME_DATE_LABEL_NAME)
        if date_label is None:
            date_label = QLabel("交易日：-", page)
            date_label.setObjectName(REALTIME_DATE_LABEL_NAME)
        date_label.setStyleSheet(
            "color:#333; font-weight:bold; padding:2px 6px;")
        date_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse)

        layout = page.layout()
        if layout is None:
            layout = QVBoxLayout(page)
            layout.setContentsMargins(4, 4, 4, 4)

        if layout.indexOf(button) < 0:
            row = QHBoxLayout()
            row.setContentsMargins(0, 0, 0, 0)
            row.addWidget(button)
            row.addStretch(1)
            layout.insertLayout(0, row)

        if layout.indexOf(date_label) < 0:
            layout.insertWidget(1, date_label)

        # 子页签：FocusStock / VIP
        inner = page.findChild(QTabWidget)
        if inner is None:
            inner = QTabWidget(page)
            inner.setObjectName(REALTIME_TAB_OBJECT + "Inner")

        if inner.count() < 2:
            while inner.count() < 2:
                sub = QWidget()
                sub.setObjectName(
                    "m_tabRealTimeFocusStock" if inner.count() == 0
                    else "m_tabRealTimeVIP")
                inner.addTab(sub, "FocusStock" if inner.count() == 0 else "VIP")
            inner.setCurrentIndex(0)

        if layout.indexOf(inner) < 0:
            layout.addWidget(inner, 1)

        for sub, widget in ((inner.widget(0), view), (inner.widget(1), view_vip)):
            sub_layout = sub.layout()
            if sub_layout is None:
                sub_layout = QVBoxLayout(sub)
                sub_layout.setContentsMargins(2, 2, 2, 2)
            if sub_layout.indexOf(widget) < 0:
                sub_layout.addWidget(widget)

        self.realtime_panel = RealTimeFlowPanel(
            view, button, self.db, self, date_label, mode="focus")
        self.realtime_vip_panel = RealTimeFlowPanel(
            view_vip, None, self.db, self, None, mode="vip")

        # Refresh 按钮同时刷新 VIP 表
        button.clicked.connect(self._refresh_realtime_vip_only)

    def _refresh_realtime_vip_only(self):
        if self.realtime_vip_panel is not None:
            self.realtime_vip_panel.load()

    def refresh_realtime_panel(self):
        if self.realtime_panel is not None:
            self.realtime_panel.load()
        self._refresh_realtime_vip_only()

    # ------------------------- Week Rise 页签 -------------------------
    def _setup_week_rise_tab(self):
        main = self.ui.m_tabWidgetMain
        page = self._find_tab_page(main, WEEK_RISE_TAB_TITLE,
                                   WEEK_RISE_TAB_OBJECT)
        if page is None:
            page = QWidget()
            page.setObjectName(WEEK_RISE_TAB_OBJECT)
            main.addTab(page, WEEK_RISE_TAB_TITLE)

        # 子页签：0=最近 X 周上涨股票，1=WeekRiseFocusStock 关注列表
        inner = page.findChild(QTabWidget)
        if inner is None:
            inner = QTabWidget(page)
            inner.setObjectName(WEEK_RISE_TAB_OBJECT + "Inner")
            self._layout_of(page).addWidget(inner)

        while inner.count() < 2:
            index = inner.count()
            sub = QWidget()
            sub.setObjectName("m_tabWeekRiseList" if index == 0
                              else "m_tabWeekRiseFocusStock")
            inner.addTab(sub, "Week Rise" if index == 0 else "WeekRise Focus")
        inner.setCurrentIndex(0)

        sub0 = inner.widget(0)
        sub1 = inner.widget(1)

        view = page.findChild(QTableView, WEEK_RISE_VIEW_NAME)
        if view is None:
            view = QTableView(sub0)
            view.setObjectName(WEEK_RISE_VIEW_NAME)

        view_flow = page.findChild(QTableView, WEEK_RISE_FLOW_VIEW_NAME)
        if view_flow is None:
            view_flow = QTableView(sub0)
            view_flow.setObjectName(WEEK_RISE_FLOW_VIEW_NAME)

        self._place_week_rise_split(sub0, view, view_flow)

        # 第二子页签：关注列表 + 选中行资金流
        view_focus = page.findChild(QTableView, WEEK_RISE_FOCUS_VIEW_NAME)
        view_focus_flow = page.findChild(QTableView,
                                         WEEK_RISE_FOCUS_FLOW_VIEW_NAME)

        if view_focus is None:
            # UI 中第二页的左表可能沿用了其它名字，退而取该页第一张非资金流表
            for candidate in sub1.findChildren(QTableView):
                if candidate.objectName() in (WEEK_RISE_FOCUS_FLOW_VIEW_NAME,
                                              WEEK_RISE_FLOW_VIEW_NAME):
                    continue
                view_focus = candidate
                break
        if view_focus is None:
            view_focus = QTableView(sub1)
            view_focus.setObjectName(WEEK_RISE_FOCUS_VIEW_NAME)

        if view_focus_flow is None:
            view_focus_flow = QTableView(sub1)
            view_focus_flow.setObjectName(WEEK_RISE_FOCUS_FLOW_VIEW_NAME)

        self._place_week_rise_split(sub1, view_focus, view_focus_flow)

        self.week_rise_panel = WeekRisePanel(view, view_flow, self.db, self)
        self.week_rise_focus_panel = WeekRiseFocusPanel(
            view_focus, view_focus_flow, self.db, self)

    @staticmethod
    def _place_week_rise_split(sub: QWidget, view_left: QTableView,
                               view_right: QTableView):
        layout = sub.layout()
        if layout is None:
            layout = QVBoxLayout(sub)
            layout.setContentsMargins(2, 2, 2, 2)

        splitter = sub.findChild(QSplitter)
        if splitter is None:
            splitter = QSplitter(Qt.Orientation.Horizontal, sub)
            layout.addWidget(splitter)

        for item in (view_left, view_right):
            if splitter.indexOf(item) < 0:
                splitter.addWidget(item)

        splitter.setChildrenCollapsible(False)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 4)
        splitter.setSizes([520, 660])

        view_left.setMinimumWidth(360)
        view_right.setMinimumWidth(440)

    def refresh_week_rise_panel(self):
        if self.week_rise_panel is not None:
            self.week_rise_panel.refresh()

    def refresh_week_rise_focus_panel(self):
        if self.week_rise_focus_panel is not None:
            self.week_rise_focus_panel.refresh()

    def show_realtime_history(self, code: str, name: str):
        meta = self.realtime_panel.meta if self.realtime_panel is not None else None
        dlg = RealTimeHistoryDialog(code, name, self.db, meta, self)
        dlg.destroyed.connect(lambda _=None, d=dlg: self._forget_dialog(d))
        self._detail_dialogs.append(dlg)
        dlg.show()

    # ------------------------- Focus Stock（IndividualFundFlow 第四子页签） -------------------------
    def _setup_focus_tab(self):
        main = self.ui.m_tabWidgetMain
        page = self._find_tab_page(main, FLOW_TAB_TITLE, FLOW_TAB_OBJECT)
        if page is None:
            page = QWidget()
            page.setObjectName(FLOW_TAB_OBJECT)
            main.addTab(page, FLOW_TAB_TITLE)

        inner = page.findChild(QTabWidget)
        if inner is None:
            inner = QTabWidget(page)
            inner.setObjectName(FLOW_INNER_OBJECT)
            self._layout_of(page).addWidget(inner)
        else:
            layout = self._layout_of(page)
            if layout.indexOf(inner) < 0:
                layout.addWidget(inner)

        sub = inner.findChild(QWidget, FOCUS_SUB_PAGE)
        if sub is None:
            sub = QWidget()
            sub.setObjectName(FOCUS_SUB_PAGE)
            inner.addTab(sub, FOCUS_TAB_TITLE)

        view_focus = page.findChild(QTableView, FOCUS_VIEW_NAME)
        if view_focus is None:
            view_focus = QTableView(sub)
            view_focus.setObjectName(FOCUS_VIEW_NAME)

        view_flow = page.findChild(QTableView, FOCUS_FLOW_VIEW_NAME)
        if view_flow is None:
            # 兼容旧 UI：控件仍叫 m_tableViewFocusStockDeviateComment
            view_flow = page.findChild(QTableView, FOCUS_COMMENT_VIEW_NAME)
            if view_flow is not None:
                view_flow.setObjectName(FOCUS_FLOW_VIEW_NAME)
        if view_flow is None:
            view_flow = QTableView(sub)
            view_flow.setObjectName(FOCUS_FLOW_VIEW_NAME)

        splitter = sub.findChild(QSplitter)
        if splitter is None:
            splitter = QSplitter(Qt.Orientation.Horizontal, sub)
            self._layout_of(sub).addWidget(splitter)

        for view in (view_focus, view_flow):
            if splitter.indexOf(view) < 0:
                splitter.addWidget(view)

        splitter.setChildrenCollapsible(False)
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 3)
        splitter.setSizes([400, 660])

        view_focus.setMinimumWidth(300)
        view_flow.setMinimumWidth(450)

        self.focus_panel = FocusStockPanel(view_focus, view_flow, self.db, self)
        self._drop_legacy_focus_tab()

    def _drop_legacy_focus_tab(self):
        if not REMOVE_EMPTY_FOCUS_TAB:
            return

        main = self.ui.m_tabWidgetMain
        for i in range(main.count() - 1, -1, -1):
            widget = main.widget(i)
            if widget.objectName() != LEGACY_FOCUS_TAB_OBJECT:
                continue
            if widget.findChild(QTableView) is not None:
                continue
            main.removeTab(i)

    # ------------------------- 市场温度 -------------------------
    def _setup_market_temperature(self):
        main = self.ui.m_tabWidgetMain

        page = None
        for i in range(main.count()):
            if main.tabText(i).strip().lower() == MARKET_TAB_TITLE.lower():
                page = main.widget(i)
                break

        if page is None:
            page = QWidget()
            page.setObjectName("m_tabMarketTemperature")
            main.addTab(page, MARKET_TAB_TITLE)

        inner = page.findChild(QTabWidget)
        if inner is None:
            inner = QTabWidget(page)
            inner.setObjectName("m_tabWidgetMarketTeperature")
            layout = page.layout()
            if layout is None:
                layout = QVBoxLayout(page)
                layout.setContentsMargins(0, 0, 0, 0)
            layout.addWidget(inner)

        page_ratio = self._ensure_chart_page(inner, "m_tabRisePercent", "Rise Percent")
        page_limit = self._ensure_chart_page(
            inner, "m_tabRise2LimitStatistics", "Rise2Limit Statistics",
            aliases=("m_tabRise2Limit", "Rise2Limit"))

        self.chart_ratio = self._ensure_chart_view(page_ratio)
        self.chart_limit = self._ensure_chart_view(page_limit)

    @staticmethod
    def _ensure_chart_page(inner: QTabWidget, name: str, title: str,
                           aliases: tuple = ()) -> QWidget:
        for i in range(inner.count()):
            widget = inner.widget(i)
            if widget.objectName() == name:
                inner.setTabText(i, title)
                return widget

        for i in range(inner.count()):
            widget = inner.widget(i)
            if widget.objectName() in aliases or inner.tabText(i).strip() in aliases:
                widget.setObjectName(name)
                inner.setTabText(i, title)
                return widget

        page = QWidget()
        page.setObjectName(name)
        inner.addTab(page, title)
        return page

    @staticmethod
    def _ensure_chart_view(page: QWidget) -> QChartView:
        view = page.findChild(QChartView)
        if view is not None:
            return view

        view = QChartView(QChart(), page)
        view.setRenderHint(QPainter.RenderHint.Antialiasing)

        layout = page.layout()
        if layout is None:
            layout = QVBoxLayout(page)
            layout.setContentsMargins(6, 6, 6, 6)
        layout.addWidget(view)
        return view

    def refresh_charts(self):
        if not self.db or not self.db.isOpen() or self.chart_ratio is None:
            return

        try:
            self.chart_ratio.setChart(build_ratio_chart(self.db))
        except Exception as exc:
            self._show_chart_error(self.chart_ratio, f"上涨占比统计失败：{exc}")

        try:
            self.chart_limit.setChart(build_limit_chart(self.db))
        except Exception as exc:
            self._show_chart_error(self.chart_limit, f"涨跌停统计失败：{exc}")

    @staticmethod
    def _show_chart_error(view: QChartView, message: str):
        chart = QChart()
        chart.setTitle(message)
        view.setChart(chart)

    # ------------------------- 通用页签定位 -------------------------
    @staticmethod
    def _norm_title(text: str) -> str:
        return "".join(ch for ch in str(text) if not ch.isspace()).lower()

    def _find_tab_page(self, main: QTabWidget, title: str, object_name: str):
        for i in range(main.count()):
            if main.widget(i).objectName() == object_name:
                return main.widget(i)

        wanted = self._norm_title(title)
        for i in range(main.count()):
            if self._norm_title(main.tabText(i)) == wanted:
                return main.widget(i)
        return None

    @staticmethod
    def _layout_of(widget: QWidget) -> QVBoxLayout:
        layout = widget.layout()
        if layout is None:
            layout = QVBoxLayout(widget)
            layout.setContentsMargins(2, 2, 2, 2)
        return layout

    # ------------------------- 涨停 / 跌停页签（支持内层子页签） -------------------------
    @staticmethod
    def _first_sub_page(inner: QTabWidget) -> QWidget:
        return inner.widget(0)

    def _ensure_inner_tab(self, page: QWidget, fallback_object: str) -> QTabWidget | None:
        inner = page.findChild(QTabWidget)
        if inner is None:
            return None

        layout = self._layout_of(page)
        if layout.indexOf(inner) < 0:
            layout.addWidget(inner)

        if inner.count() == 0:
            sub = QWidget()
            sub.setObjectName(fallback_object + "RecentDays")
            inner.addTab(sub, LIMIT_RECENT_SUB_TITLE)
        return inner

    def _place_limit_view(self, page: QWidget, inner: QTabWidget | None,
                          view_name: str) -> QTableView:
        view = page.findChild(QTableView, view_name)

        if inner is None:
            if view is None:
                view = QTableView(page)
                view.setObjectName(view_name)
            layout = self._layout_of(page)
            if layout.indexOf(view) < 0:
                layout.addWidget(view)
            return view

        target = None
        if view is not None:
            parent = view.parentWidget()
            for i in range(inner.count()):
                if inner.widget(i) is parent:
                    target = parent
                    break

        if target is None:
            target = self._first_sub_page(inner)

        if view is None:
            view = QTableView(target)
            view.setObjectName(view_name)
        elif view.parentWidget() is not target:
            view.setParent(target)

        layout = self._layout_of(target)
        if layout.indexOf(view) < 0:
            layout.addWidget(view)
        return view

    def _setup_limit_tabs(self):
        main = self.ui.m_tabWidgetMain

        for title, page_name, view_name, direction in self.LIMIT_TAB_SPECS:
            page = self._find_tab_page(main, title, page_name)
            if page is None:
                page = QWidget()
                page.setObjectName(page_name)
                main.addTab(page, title)

            inner = self._ensure_inner_tab(page, page_name)

            if direction == "up":
                # UI 里可能把左表改名为 m_tableViewRise2LimitRecentDays
                if page.findChild(QTableView, RISE_RECENT_VIEW_NAME) is not None:
                    view_name = RISE_RECENT_VIEW_NAME

            view = self._place_limit_view(page, inner, view_name)

            view_flow = None
            if direction == "up":
                view_flow = self._setup_rise_recent_flow(page, inner, view)

            self.limit_panels.append(
                LimitStocksPanel(view, self.db, direction, self, view_flow))

    def _setup_rise_recent_flow(self, page: QWidget, inner: QTabWidget | None,
                                view: QTableView) -> QTableView:
        """为 Rise2Limit Recent Days 在左表右侧挂一个资金流表。"""
        target = view.parentWidget()
        if target is None or target is page:
            target = self._first_sub_page(inner) if inner is not None else page

        view_flow = target.findChild(QTableView, RISE_RECENT_FLOW_VIEW_NAME)
        if view_flow is None:
            view_flow = page.findChild(QTableView, RISE_RECENT_FLOW_VIEW_NAME)
        if view_flow is None:
            view_flow = QTableView(target)
            view_flow.setObjectName(RISE_RECENT_FLOW_VIEW_NAME)

        layout = self._layout_of(target)

        splitter = target.findChild(QSplitter)
        if splitter is None:
            splitter = QSplitter(Qt.Orientation.Horizontal, target)
            layout.addWidget(splitter)

        for item in (view, view_flow):
            if splitter.indexOf(item) < 0:
                splitter.addWidget(item)

        splitter.setChildrenCollapsible(False)
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 3)
        splitter.setSizes([420, 660])

        view.setMinimumWidth(360)
        view_flow.setMinimumWidth(440)
        return view_flow

    def refresh_limit_panels(self):
        for panel in self.limit_panels:
            panel.load()

    def _setup_rise_study_tab(self):
        main = self.ui.m_tabWidgetMain
        page = self._find_tab_page(main, LIMIT_TAB_UP, "m_tabRise2Limit")
        if page is None:
            return

        inner = page.findChild(QTabWidget)
        if inner is None:
            inner = QTabWidget(page)
            inner.setObjectName(RISE_LIMIT_INNER_OBJECT)
            self._layout_of(page).addWidget(inner)

        sub = inner.findChild(QWidget, RISE_STUDY_PAGE_NAME)
        if sub is None:
            sub = QWidget()
            sub.setObjectName(RISE_STUDY_PAGE_NAME)
            inner.addTab(sub, RISE_STUDY_TITLE)

        view = page.findChild(QTableView, RISE_STUDY_VIEW_NAME)
        if view is None:
            # 控件若沿用了其它名字，则取该子页中第一张非资金流表格
            for candidate in sub.findChildren(QTableView):
                if candidate.objectName() == RISE_STUDY_FLOW_VIEW_NAME:
                    continue
                view = candidate
                break
        if view is None:
            view = QTableView(sub)
            view.setObjectName(RISE_STUDY_VIEW_NAME)

        view_flow = page.findChild(QTableView, RISE_STUDY_FLOW_VIEW_NAME)
        if view_flow is None:
            view_flow = QTableView(sub)
            view_flow.setObjectName(RISE_STUDY_FLOW_VIEW_NAME)

        layout = self._layout_of(sub)
        splitter = sub.findChild(QSplitter)
        if splitter is None:
            splitter = QSplitter(Qt.Orientation.Horizontal, sub)
            layout.addWidget(splitter)

        for item in (view, view_flow):
            if splitter.indexOf(item) < 0:
                splitter.addWidget(item)

        splitter.setChildrenCollapsible(False)
        splitter.setStretchFactor(0, 9)
        splitter.setStretchFactor(1, 11)
        splitter.setSizes([590, 720])

        view.setMinimumWidth(320)
        view_flow.setMinimumWidth(520)

        self.rise_study_panel = RiseCharacterizationPanel(
            view, view_flow, self.db, self)

    def refresh_rise_study_panel(self):
        if self.rise_study_panel is not None:
            self.rise_study_panel.load()

    def _setup_rise_inspect_tab(self):
        main = self.ui.m_tabWidgetMain
        page = self._find_tab_page(main, LIMIT_TAB_UP, "m_tabRise2Limit")
        if page is None:
            return

        inner = page.findChild(QTabWidget)
        if inner is None:
            inner = QTabWidget(page)
            inner.setObjectName(RISE_LIMIT_INNER_OBJECT)
            self._layout_of(page).addWidget(inner)

        sub = inner.findChild(QWidget, RISE_INSPECT_PAGE_NAME)
        if sub is None:
            sub = QWidget()
            sub.setObjectName(RISE_INSPECT_PAGE_NAME)
            inner.addTab(sub, RISE_INSPECT_TITLE)

        view = page.findChild(QTableView, RISE_INSPECT_VIEW_NAME)
        if view is None:
            for candidate in sub.findChildren(QTableView):
                if candidate.objectName() == RISE_INSPECT_FLOW_VIEW_NAME:
                    continue
                view = candidate
                break
        if view is None:
            view = QTableView(sub)
            view.setObjectName(RISE_INSPECT_VIEW_NAME)

        view_flow = page.findChild(QTableView, RISE_INSPECT_FLOW_VIEW_NAME)
        if view_flow is None:
            view_flow = QTableView(sub)
            view_flow.setObjectName(RISE_INSPECT_FLOW_VIEW_NAME)

        layout = self._layout_of(sub)
        splitter = sub.findChild(QSplitter)
        if splitter is None:
            splitter = QSplitter(Qt.Orientation.Horizontal, sub)
            layout.addWidget(splitter)

        for item in (view, view_flow):
            if splitter.indexOf(item) < 0:
                splitter.addWidget(item)

        splitter.setChildrenCollapsible(False)
        splitter.setStretchFactor(0, 9)
        splitter.setStretchFactor(1, 11)
        splitter.setSizes([590, 720])

        view.setMinimumWidth(320)
        view_flow.setMinimumWidth(520)

        self.rise_inspect_panel = RiseInspectPanel(
            view, view_flow, self.db, self)

    def refresh_rise_inspect_panel(self):
        if self.rise_inspect_panel is not None:
            self.rise_inspect_panel.load()

    def _setup_ranking_panel(self):
        main = self.ui.m_tabWidgetMain
        page = self._find_tab_page(main, LIMIT_TAB_UP, "m_tabRise2Limit")
        if page is None:
            return

        inner = page.findChild(QTabWidget)
        sub = inner.widget(1) if inner is not None and inner.count() > 1 else page

        view_rank = page.findChild(QTableView, RANK_VIEW_NAME)
        if view_rank is None:
            view_rank = QTableView(sub)
            view_rank.setObjectName(RANK_VIEW_NAME)

        view_flow = page.findChild(QTableView, RANK_FLOW_VIEW_NAME)
        if view_flow is None:
            view_flow = QTableView(sub)
            view_flow.setObjectName(RANK_FLOW_VIEW_NAME)

        splitter = sub.findChild(QSplitter)
        if splitter is None:
            splitter = QSplitter(Qt.Orientation.Horizontal, sub)
            self._layout_of(sub).addWidget(splitter)

        for view in (view_rank, view_flow):
            if splitter.indexOf(view) < 0:
                splitter.addWidget(view)

        splitter.setChildrenCollapsible(False)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 4)
        splitter.setSizes([430, 650])

        view_rank.setMinimumWidth(360)
        view_flow.setMinimumWidth(440)

        self.ranking_panel = LimitRankingPanel(view_rank, view_flow, self.db, self)

    def refresh_ranking_panel(self):
        if self.ranking_panel is not None:
            self.ranking_panel.load()

    # ------------------------- Rise2Limit 关注页签（第三个子页签） -------------------------
    def _setup_rise_focus_tab(self):
        main = self.ui.m_tabWidgetMain
        page = self._find_tab_page(main, LIMIT_TAB_UP, "m_tabRise2Limit")
        if page is None:
            return

        inner = page.findChild(QTabWidget)
        if inner is None:
            inner = QTabWidget(page)
            inner.setObjectName(RISE_LIMIT_INNER_OBJECT)
            self._layout_of(page).addWidget(inner)

        sub = inner.findChild(QWidget, RISE_FOCUS_PAGE_NAME)
        if sub is None:
            if inner.count() > 2:
                sub = inner.widget(2)
                sub.setObjectName(RISE_FOCUS_PAGE_NAME)
            else:
                sub = QWidget()
                sub.setObjectName(RISE_FOCUS_PAGE_NAME)
                inner.addTab(sub, RISE_FOCUS_SUB_TITLE)

        view_focus = page.findChild(QTableView, RISE_FOCUS_VIEW_NAME)
        if view_focus is None:
            view_focus = QTableView(sub)
            view_focus.setObjectName(RISE_FOCUS_VIEW_NAME)

        view_flow = page.findChild(QTableView, RISE_FOCUS_FLOW_VIEW_NAME)
        if view_flow is None:
            view_flow = QTableView(sub)
            view_flow.setObjectName(RISE_FOCUS_FLOW_VIEW_NAME)

        splitter = sub.findChild(QSplitter)
        if splitter is None:
            splitter = QSplitter(Qt.Orientation.Horizontal, sub)
            self._layout_of(sub).addWidget(splitter)

        for view in (view_focus, view_flow):
            if splitter.indexOf(view) < 0:
                splitter.addWidget(view)

        splitter.setChildrenCollapsible(False)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 2)
        splitter.setSizes([360, 720])

        view_focus.setMinimumWidth(300)
        view_flow.setMinimumWidth(500)

        self.rise_focus_panel = RiseLimitFocusPanel(
            view_focus, view_flow, self.db, self)

    def refresh_rise_focus_panel(self):
        if self.rise_focus_panel is not None:
            self.rise_focus_panel.refresh()

    # ------------------------- Drop2Limit 关注页签（第二个子页签） -------------------------
    def _setup_drop_focus_tab(self):
        main = self.ui.m_tabWidgetMain
        page = self._find_tab_page(main, LIMIT_TAB_DOWN, "m_tabDrop2Limit")
        if page is None:
            return

        inner = self._ensure_inner_tab(page, "m_tabDrop2Limit")
        if inner is None:
            inner = QTabWidget(page)
            inner.setObjectName("m_tabWidgetDrop2Limit")
            self._layout_of(page).addWidget(inner)
            if inner.count() == 0:
                recent = QWidget()
                recent.setObjectName("m_tabDrop2LimitRecentDays")
                inner.addTab(recent, LIMIT_RECENT_SUB_TITLE)
                self._place_limit_view(page, inner, "m_tableViewDrop2Limit")

        sub = inner.findChild(QWidget, DROP_FOCUS_PAGE_NAME)
        if sub is None:
            if inner.count() > 1:
                sub = inner.widget(1)
                sub.setObjectName(DROP_FOCUS_PAGE_NAME)
                inner.setTabText(1, DROP_FOCUS_SUB_TITLE)
            else:
                sub = QWidget()
                sub.setObjectName(DROP_FOCUS_PAGE_NAME)
                inner.addTab(sub, DROP_FOCUS_SUB_TITLE)

        view_focus = page.findChild(QTableView, DROP_FOCUS_VIEW_NAME)
        if view_focus is None:
            view_focus = QTableView(sub)
            view_focus.setObjectName(DROP_FOCUS_VIEW_NAME)

        view_flow = page.findChild(QTableView, DROP_FOCUS_FLOW_VIEW_NAME)
        if view_flow is None:
            view_flow = QTableView(sub)
            view_flow.setObjectName(DROP_FOCUS_FLOW_VIEW_NAME)

        splitter = sub.findChild(QSplitter)
        if splitter is None:
            splitter = QSplitter(Qt.Orientation.Horizontal, sub)
            self._layout_of(sub).addWidget(splitter)

        for view in (view_focus, view_flow):
            if splitter.indexOf(view) < 0:
                splitter.addWidget(view)

        splitter.setChildrenCollapsible(False)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 2)
        splitter.setSizes([360, 720])

        view_focus.setMinimumWidth(300)
        view_flow.setMinimumWidth(500)

        self.drop_focus_panel = DropLimitFocusPanel(
            view_focus, view_flow, self.db, self)

    def refresh_drop_focus_panel(self):
        if self.drop_focus_panel is not None:
            self.drop_focus_panel.refresh()

    # ------------------------- Delta Strategy 页签 -------------------------
    def _setup_delta_tab(self):
        main = self.ui.m_tabWidgetMain
        page = self._find_tab_page(main, DELTA_TAB_TITLE, DELTA_TAB_OBJECT)
        if page is None:
            page = QWidget()
            page.setObjectName(DELTA_TAB_OBJECT)
            main.addTab(page, DELTA_TAB_TITLE)

        inner = page.findChild(QTabWidget)
        if inner is None:
            inner = QTabWidget(page)
            inner.setObjectName(DELTA_INNER_OBJECT)
            self._layout_of(page).addWidget(inner)
        else:
            layout = self._layout_of(page)
            if layout.indexOf(inner) < 0:
                layout.addWidget(inner)

        sub = inner.widget(0) if inner.count() > 0 else None
        if sub is None:
            sub = QWidget()
            sub.setObjectName("m_tabDeltaStrategy")
            inner.addTab(sub, DELTA_SUB_TITLE)

        view_delta = page.findChild(QTableView, DELTA_VIEW_NAME)
        if view_delta is None:
            view_delta = QTableView(sub)
            view_delta.setObjectName(DELTA_VIEW_NAME)

        view_flow = page.findChild(QTableView, DELTA_FLOW_VIEW_NAME)
        if view_flow is None:
            view_flow = QTableView(sub)
            view_flow.setObjectName(DELTA_FLOW_VIEW_NAME)

        splitter = sub.findChild(QSplitter)
        if splitter is None:
            splitter = QSplitter(Qt.Orientation.Horizontal, sub)
            self._layout_of(sub).addWidget(splitter)

        for view in (view_delta, view_flow):
            if splitter.indexOf(view) < 0:
                splitter.addWidget(view)

        splitter.setChildrenCollapsible(False)
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 3)
        splitter.setSizes([430, 650])

        view_delta.setMinimumWidth(400)
        view_flow.setMinimumWidth(470)

        self.delta_panel = DeltaStrategyPanel(view_delta, view_flow, self.db, self)

    def refresh_delta_panel(self):
        if self.delta_panel is not None:
            self.delta_panel.load()

    # ------------------------- Delta 关注页签（第二个子页签） -------------------------
    def _setup_delta_focus_tab(self):
        main = self.ui.m_tabWidgetMain
        page = self._find_tab_page(main, DELTA_TAB_TITLE, DELTA_TAB_OBJECT)
        if page is None:
            return

        inner = page.findChild(QTabWidget)
        if inner is None:
            inner = QTabWidget(page)
            inner.setObjectName(DELTA_INNER_OBJECT)
            self._layout_of(page).addWidget(inner)

        if inner.count() > 1:
            sub = inner.widget(1)
        else:
            sub = QWidget()
            sub.setObjectName("m_tabDeltaStockFocus")
            inner.addTab(sub, DELTA_FOCUS_SUB_TITLE)

        view_focus = page.findChild(QTableView, DELTA_FOCUS_VIEW_NAME)
        if view_focus is None:
            view_focus = QTableView(sub)
            view_focus.setObjectName(DELTA_FOCUS_VIEW_NAME)

        view_flow = page.findChild(QTableView, DELTA_FOCUS_FLOW_VIEW_NAME)
        if view_flow is None:
            view_flow = QTableView(sub)
            view_flow.setObjectName(DELTA_FOCUS_FLOW_VIEW_NAME)

        splitter = sub.findChild(QSplitter)
        if splitter is None:
            splitter = QSplitter(Qt.Orientation.Horizontal, sub)
            self._layout_of(sub).addWidget(splitter)

        for view in (view_focus, view_flow):
            if splitter.indexOf(view) < 0:
                splitter.addWidget(view)

        splitter.setChildrenCollapsible(False)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 2)
        splitter.setSizes([360, 720])

        view_focus.setMinimumWidth(300)
        view_flow.setMinimumWidth(500)

        self.delta_focus_panel = DeltaFocusPanel(
            view_focus, view_flow, self.db, self)

    def refresh_delta_focus_panel(self):
        if self.delta_focus_panel is not None:
            self.delta_focus_panel.refresh()

    def refresh_focus(self):
        if self.focus_panel is not None:
            self.focus_panel.refresh()

    # ------------------------- 关注名单读写 -------------------------
    @staticmethod
    def _today_iso() -> str:
        return QDate.currentDate().toString(Qt.DateFormat.ISODate)

    def is_focused(self, code: str) -> bool:
        return _code_core(code) in self.focused_codes

    def is_rise_focused(self, code: str) -> bool:
        return _code_core(code) in self.rise_focus_codes

    def is_drop_focused(self, code: str) -> bool:
        return _code_core(code) in self.drop_focus_codes

    def is_delta_focused(self, code: str) -> bool:
        return _code_core(code) in self.delta_focus_codes

    def is_week_rise_focused(self, code: str) -> bool:
        return _code_core(code) in self.week_rise_focus_codes

    # ------------------------- 实时表来源（Source） -------------------------
    # 顺序即 Source 文本里的拼接顺序，分隔符见 REALTIME_SOURCE_SEP
    FOCUS_SOURCE_SPECS = (
        ("FocusStock", "focused_codes"),
        ("Rise2LimitFocusStock", "rise_focus_codes"),
        ("Drop2LimitFocusStock", "drop_focus_codes"),
        ("DeltaFocusStock", "delta_focus_codes"),
        ("WeekRiseFocusStock", "week_rise_focus_codes"),
    )

    def focus_source_for(self, code: str) -> str:
        """返回该股票所属的关注表名称，用“，”拼接（例如 FocusStock，Drop2LimitFocusStock）。"""
        core = _code_core(code)
        if not core:
            return ""

        parts = [
            table
            for table, attr in self.FOCUS_SOURCE_SPECS
            if core in getattr(self, attr, set())
        ]
        return REALTIME_SOURCE_SEP.join(parts)

    def rebuild_realtime_sources(self, trade_date: str = "") -> int:
        """按关注表重算指定交易日的 Source。

        不在任何关注表中的行（Source 无法计算）会从实时表中删除，
        完成后自动刷新实时数据显示页面。返回更新行数。
        """
        date = str(trade_date or "").strip()
        if not date:
            date = self._today_iso()

        db = self._ensure_write_db()
        if db is None:
            return -1

        # 先按数据库当前内容刷新四套关注集合，避免用过期缓存判断来源
        for _table, reload_name, _refresh in self.FOCUS_TABLE_SPECS:
            reload_fn = getattr(self, reload_name, None)
            if callable(reload_fn):
                try:
                    reload_fn()
                except Exception:
                    pass

        try:
            rows = _query_bound(
                db,
                'SELECT "StockCode" FROM "%s" WHERE "TradeDate" = ?' % REALTIME_TABLE,
                [date])
        except Exception as exc:
            QMessageBox.critical(self, "重算来源失败", str(exc))
            return -1

        if not rows:
            QMessageBox.information(
                self, "重算来源", f"{REALTIME_TABLE} 中没有 {date} 的数据。")
            return 0

        # 先分类：能算出 Source 的更新；算不出的删除
        planned: list[tuple[str, str]] = []
        orphans: list[str] = []
        for row in rows:
            code = "" if not row or row[0] is None else str(row[0])
            if not code:
                continue

            source = self.focus_source_for(code)
            if source:
                planned.append((code, source))
            else:
                orphans.append(code)

        answer = QMessageBox.question(
            self, "重算来源",
            f"将按关注表处理 {date} 的 {len(rows)} 行：\n\n"
            f"· 更新 Source：{len(planned)} 行\n"
            f"· 不在任何关注表中，将从实时表删除：{len(orphans)} 行\n\n"
            f"确定继续吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return 0

        update_sql = (
            'UPDATE "%s" SET "Source" = ? WHERE "TradeDate" = ? AND %s = ?'
            % (REALTIME_TABLE, CODE_NORM.format(col='"StockCode"'))
        )
        delete_sql = (
            'DELETE FROM "%s" WHERE "TradeDate" = ? AND %s = ?'
            % (REALTIME_TABLE, CODE_NORM.format(col='"StockCode"'))
        )

        updated = 0
        for code, source in planned:
            query = QSqlQuery(db)
            query.prepare(update_sql)
            query.addBindValue(source)
            query.addBindValue(date)
            query.addBindValue(_code_core(code))
            ok = query.exec()
            affected = query.numRowsAffected() if ok else 0
            query.finish()
            if ok and affected > 0:
                updated += affected

        deleted = 0
        for code in orphans:
            query = QSqlQuery(db)
            query.prepare(delete_sql)
            query.addBindValue(date)
            query.addBindValue(_code_core(code))
            ok = query.exec()
            affected = query.numRowsAffected() if ok else 0
            query.finish()
            if ok and affected > 0:
                deleted += affected

        # 刷新实时数据显示页面
        if self.realtime_panel is not None:
            self.realtime_panel.load()
        if self.realtime_vip_panel is not None:
            self.realtime_vip_panel.load()

        QMessageBox.information(
            self, "重算来源",
            f"{date}：已更新 {updated} 行；"
            f"已删除 {deleted} 行（不在任何关注表中）。")
        return updated

    # ------------------------- VIP（从 FocusStock 精选） -------------------------
    def add_to_vip(self, code: str, name: str) -> bool:
        """把股票加入 VIP 表（FocusDate = 当前实时交易日或今天），并刷新 VIP 页面。"""
        core = _code_core(code)
        if not core:
            return False

        db = self._ensure_write_db()
        if db is None:
            return False

        trade_date = (self.realtime_panel.trade_date
                      if self.realtime_panel is not None else "")
        focus_date = str(trade_date or self._today_iso())[:10]

        query = QSqlQuery(db)
        query.prepare(
            'INSERT OR REPLACE INTO "%s" ("FocusDate", "StockCode", "StockName") '
            'VALUES (?, ?, ?)' % VIP_TABLE)
        query.addBindValue(focus_date)
        query.addBindValue(core)
        query.addBindValue(str(name or ""))

        if not query.exec():
            err = query.lastError().text()
            query.finish()
            QMessageBox.critical(self, "加入 VIP 失败", err)
            return False
        query.finish()

        self._reload_vip_codes()
        if self.realtime_vip_panel is not None:
            self.realtime_vip_panel.load()
        return True

    def remove_from_vip(self, code: str, name: str = "") -> int:
        """把股票从 VIP 表删除（所有 FocusDate 的记录），并刷新 VIP 页面。"""
        core = _code_core(code)
        if not core:
            return 0

        answer = QMessageBox.question(
            self, "从 VIP 移除",
            f"确定把 {code} {name} 从 VIP 表中移除吗？\n\n"
            f"将删除该股票在 VIP 表中的全部记录。",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return 0

        db = self._ensure_write_db()
        if db is None:
            return 0

        query = QSqlQuery(db)
        query.prepare('DELETE FROM "%s" WHERE %s = ?'
                      % (VIP_TABLE, CODE_NORM.format(col='"StockCode"')))
        query.addBindValue(core)

        if not query.exec():
            err = query.lastError().text()
            query.finish()
            QMessageBox.critical(self, "从 VIP 移除失败", err)
            return 0

        affected = max(int(query.numRowsAffected() or 0), 0)
        query.finish()

        self._reload_vip_codes()
        if self.realtime_vip_panel is not None:
            self.realtime_vip_panel.load()
        return affected

    # ------------------------- 按来源删除关注记录 -------------------------
    # 表名 -> (重载关注代码集合的方法, 刷新对应面板的方法)
    FOCUS_TABLE_SPECS = (
        ("FocusStock", "_reload_focused_codes", "refresh_focus"),
        ("Rise2LimitFocusStock", "_reload_rise_focus_codes", "refresh_rise_focus_panel"),
        ("Drop2LimitFocusStock", "_reload_drop_focus_codes", "refresh_drop_focus_panel"),
        ("DeltaFocusStock", "_reload_delta_focus_codes", "refresh_delta_focus_panel"),
        ("WeekRiseFocusStock", "_reload_week_rise_focus_codes", "refresh_week_rise_focus_panel"),
    )

    @staticmethod
    def parse_source_tables(source_text) -> list[str]:
        """把“来源”文本拆成已知关注表名列表，未知项与重复项自动丢弃。

        兼容半角/全角逗号、顿号、分号、竖线与空格等分隔符。
        """
        raw = str(source_text or "")
        for sep in ("，", ",", "、", ";", "；", "|", "/", " ", "\t", "\n"):
            raw = raw.replace(sep, ",")

        known = {name.lower(): name for name, _reload, _refresh
                 in Widget.FOCUS_TABLE_SPECS}

        out: list[str] = []
        seen: set[str] = set()
        for part in raw.split(","):
            key = part.strip().lower()
            if not key:
                continue
            table = known.get(key)
            if table and table not in seen:
                seen.add(table)
                out.append(table)
        return out

    def remove_from_sources(self, code: str, name: str, source_text: str) -> int:
        """按“来源”列把该股票从对应关注表中删除，并同步该行 Source。"""
        code = str(code or "").strip()
        if not code:
            return 0

        tables = self.parse_source_tables(source_text)
        if not tables:
            QMessageBox.information(
                self, "删除",
                f"{code} 的“来源”为空或没有可识别的关注表，未做删除。")
            return 0

        db = self._ensure_write_db()
        if db is None:
            return -1

        answer = QMessageBox.question(
            self, "删除",
            f"将从以下 {len(tables)} 张表中删除 {code} {name}：\n\n"
            + "\n".join(f"· {t}" for t in tables)
            + "\n\n注意：会删除该股票在这些表中的全部关注日期记录。\n\n确定继续吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return 0

        sql = 'DELETE FROM "%s" WHERE %s = ?'
        core = _code_core(code)
        details: list[str] = []
        total = 0

        for table in tables:
            query = QSqlQuery(db)
            query.prepare(sql % (table, CODE_NORM.format(col='"StockCode"')))
            query.addBindValue(core)
            ok = query.exec()
            affected = query.numRowsAffected() if ok else 0
            err = query.lastError().text()
            query.finish()

            if ok:
                affected = max(int(affected or 0), 0)
                total += affected
                details.append(f"{table}：删除 {affected} 行")
            else:
                details.append(f"{table}：失败（{err}）")

        # 刷新四套关注集合与对应面板
        for _table, reload_name, refresh_name in self.FOCUS_TABLE_SPECS:
            reload_fn = getattr(self, reload_name, None)
            refresh_fn = getattr(self, refresh_name, None)
            try:
                if callable(reload_fn):
                    reload_fn()
                if callable(refresh_fn):
                    refresh_fn()
            except Exception:
                pass

        self._reload_important_codes()

        self._flow_cache.clear()

        # 同步实时表该行的 Source（删除后剩余的关注表）
        remaining = self.focus_source_for(code)
        date = self.realtime_panel.trade_date if self.realtime_panel else ""
        if date:
            update = QSqlQuery(db)
            update.prepare(
                'UPDATE "%s" SET "Source" = ? WHERE "TradeDate" = ? AND %s = ?'
                % (REALTIME_TABLE, CODE_NORM.format(col='"StockCode"')))
            update.addBindValue(remaining)
            update.addBindValue(date)
            update.addBindValue(core)
            update.exec()
            update.finish()

        if self.realtime_panel is not None:
            self.realtime_panel.load()
        if self.realtime_vip_panel is not None:
            self.realtime_vip_panel.load()

        QMessageBox.information(
            self, "删除完成",
            f"{code} {name}：共删除 {total} 行。\n\n"
            + "\n".join(details)
            + (f"\n\n该行来源已更新为：{remaining}" if remaining
               else "\n\n该股票已不在任何关注表中。"))
        return total

    # ------------------------- 关注类型（FocusType）同步 -------------------------
    def set_focus_type_in_sources(self, code: str, source_text: str,
                                  focus_type: int) -> int:
        """把该股票在“来源”列出的关注表中的 FocusType 置为 0/1，返回更新行数。"""
        code = str(code or "").strip()
        if not code:
            return 0

        tables = self.parse_source_tables(source_text)
        if not tables:
            return 0

        db = self._ensure_write_db()
        if db is None:
            return -1

        core = _code_core(code)
        sql = 'UPDATE "%s" SET "FocusType" = ? WHERE %s = ?'

        total = 0
        for table in tables:
            query = QSqlQuery(db)
            query.prepare(sql % (table, CODE_NORM.format(col='"StockCode"')))
            query.addBindValue(int(focus_type))
            query.addBindValue(core)
            ok = query.exec()
            affected = query.numRowsAffected() if ok else 0
            query.finish()
            if ok:
                total += max(int(affected or 0), 0)

        # 刷新对应关注页面（颜色随 FocusType 变化）
        refresh_map = {name: refresh for name, _reload, refresh
                       in self.FOCUS_TABLE_SPECS}
        for table in tables:
            refresh_fn = getattr(self, refresh_map.get(table, ""), None)
            if callable(refresh_fn):
                try:
                    refresh_fn()
                except Exception:
                    pass

        # 实时表的“重点关注”浅橙标记也随之更新
        self._reload_important_codes()

        return total

    def _insert_focus_row(self, db: QSqlDatabase, sql: str, code: str, name: str):
        query = QSqlQuery(db)
        query.prepare(sql)
        query.addBindValue(self._today_iso())
        query.addBindValue(code)
        query.addBindValue(name)
        ok = query.exec()
        affected = query.numRowsAffected() if ok else -1
        err = query.lastError().text()
        query.finish()
        return ok, affected, err

    def _add_focus(self, sql: str, code: str, name: str,
                   reload_cb, refresh_cb, title: str, table: str) -> bool:
        db = self._ensure_write_db()
        if db is None:
            return False

        today = self._today_iso()
        for attempt in range(3):
            ok, affected, err = self._insert_focus_row(db, sql, code, name)
            if ok:
                reload_cb()
                refresh_cb()
                if affected == 0:
                    QMessageBox.information(
                        self, "提示", f"{code} {name} 已在 {today} 的 {table} 中。")
                    return False
                QMessageBox.information(
                    self, title, f"已把 {code} {name} 加入 {today} 的 {table}。")
                return True

            if not _is_locked_error(err) or attempt == 2:
                QMessageBox.critical(self, title + "失败", err)
                return False
            time.sleep(0.5)

        return False

    def add_focus(self, code: str, name: str) -> bool:
        return self._add_focus(
            INSERT_FOCUS_SQL, code, name,
            self._reload_focused_codes, self.refresh_focus,
            "已添加关注", "FocusStock")

    def add_rise_focus(self, code: str, name: str) -> bool:
        return self._add_focus(
            INSERT_RISE_FOCUS_SQL, code, name,
            self._reload_rise_focus_codes, self.refresh_rise_focus_panel,
            "已添加 Rise2Limit 关注", RISE_FOCUS_TABLE)

    def add_drop_focus(self, code: str, name: str) -> bool:
        return self._add_focus(
            INSERT_DROP_FOCUS_SQL, code, name,
            self._reload_drop_focus_codes, self.refresh_drop_focus_panel,
            "已添加 Drop2Limit 关注", DROP_FOCUS_TABLE)

    def add_delta_focus(self, code: str, name: str) -> bool:
        return self._add_focus(
            INSERT_DELTA_FOCUS_SQL, code, name,
            self._reload_delta_focus_codes, self.refresh_delta_focus_panel,
            "已添加 Delta 关注", DELTA_FOCUS_TABLE)

    def add_week_rise_focus(self, code: str, name: str) -> bool:
        return self._add_focus(
            INSERT_WEEK_RISE_FOCUS_SQL, code, name,
            self._reload_week_rise_focus_codes,
            self.refresh_week_rise_focus_panel,
            "已添加 WeekRise 关注", WEEK_RISE_FOCUS_TABLE)

    def _delete_focus_row(self, db: QSqlDatabase, sql: str,
                          rowid, title: str, code: str, name: str,
                          table: str) -> bool:
        answer = QMessageBox.question(
            self, title,
            f"确定要从 {table} 移除 {code} {name} 吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return False

        query = QSqlQuery(db)
        query.prepare(sql)
        query.addBindValue(int(rowid) if rowid is not None else -1)

        if not query.exec():
            err = query.lastError().text()
            query.finish()
            QMessageBox.critical(self, title + "失败", err)
            return False

        affected = query.numRowsAffected()
        query.finish()

        if affected <= 0:
            QMessageBox.information(self, "提示", f"{table} 中没有找到 {code}。")
            return False

        QMessageBox.information(
            self, "已移除", f"已从 {table} 移除 {code} {name}（{affected} 条）。")
        return True

    def remove_focus(self, rowid, code: str, name: str) -> bool:
        db = self._ensure_write_db()
        if db is None:
            return False

        done = self._delete_focus_row(
            db, DELETE_FOCUS_SQL, rowid, "Remove Focus", code, name, "FocusStock")
        if done:
            self._reload_focused_codes()
            self.refresh_focus()
            self._flow_cache.clear()
            self._reload_important_codes()
        return done

    def remove_rise_focus(self, rowid, code: str, name: str) -> bool:
        db = self._ensure_write_db()
        if db is None:
            return False

        done = self._delete_focus_row(
            db, DELETE_RISE_FOCUS_SQL, rowid,
            "Remove Rise2Limit Focus", code, name, RISE_FOCUS_TABLE)
        if done:
            self._reload_rise_focus_codes()
            self.refresh_rise_focus_panel()
            self._reload_important_codes()
        return done

    def remove_drop_focus(self, rowid, code: str, name: str) -> bool:
        db = self._ensure_write_db()
        if db is None:
            return False

        done = self._delete_focus_row(
            db, DELETE_DROP_FOCUS_SQL, rowid,
            "Remove Drop2Limit Focus", code, name, DROP_FOCUS_TABLE)
        if done:
            self._reload_drop_focus_codes()
            self.refresh_drop_focus_panel()
            self._reload_important_codes()
        return done

    def remove_delta_focus(self, rowid, code: str, name: str) -> bool:
        db = self._ensure_write_db()
        if db is None:
            return False

        done = self._delete_focus_row(
            db, DELETE_DELTA_FOCUS_SQL, rowid,
            "Remove Delta Focus", code, name, DELTA_FOCUS_TABLE)
        if done:
            self._reload_delta_focus_codes()
            self.refresh_delta_focus_panel()
            self._reload_important_codes()
        return done

    def remove_week_rise_focus(self, rowid, code: str, name: str) -> bool:
        db = self._ensure_write_db()
        if db is None:
            return False

        done = self._delete_focus_row(
            db, DELETE_WEEK_RISE_FOCUS_SQL, rowid,
            "Remove WeekRise Focus", code, name, WEEK_RISE_FOCUS_TABLE)
        if done:
            self._reload_week_rise_focus_codes()
            self.refresh_week_rise_focus_panel()
            self._reload_important_codes()
        return done

    def set_focus_type_in_table(self, table: str, rowid: int,
                                focus_type: int) -> bool:
        """把指定关注表某一行的 FocusType 置 0/1（0=普通关注，1=重点关注）。"""
        allowed = {name for name, _reload, _refresh in self.FOCUS_TABLE_SPECS}
        if table not in allowed or rowid is None:
            return False

        db = self._ensure_write_db()
        if db is None:
            return False

        query = QSqlQuery(db)
        query.prepare('UPDATE "%s" SET "FocusType" = ? WHERE rowid = ?' % table)
        query.addBindValue(int(focus_type))
        query.addBindValue(int(rowid))

        if not query.exec():
            err = query.lastError().text()
            query.finish()
            QMessageBox.critical(self, "修改关注类型失败", err)
            return False

        affected = query.numRowsAffected()
        query.finish()

        self._reload_important_codes()
        if affected <= 0:
            QMessageBox.warning(self, "修改关注类型失败", "没有找到对应的记录。")
            return False
        return True

    def clear_focus_type_for_code(self, code: str) -> int:
        """把四个关注表中该股票所有行的 FocusType 置 0（取消重点关注）。

        返回受影响行数；-1 表示写库失败。
        """
        core = _code_core(code)
        if not core:
            return 0

        db = self._ensure_write_db()
        if db is None:
            return -1

        sql = 'UPDATE "%s" SET "FocusType" = 0 WHERE %s = ?'
        code_expr = CODE_NORM.format(col='"StockCode"')

        total = 0
        touched = []
        for table, _reload, _refresh in self.FOCUS_TABLE_SPECS:
            query = QSqlQuery(db)
            query.prepare(sql % (table, code_expr))
            query.addBindValue(core)
            ok = query.exec()
            affected = query.numRowsAffected() if ok else 0
            err = query.lastError().text()
            query.finish()

            if ok:
                count = max(int(affected or 0), 0)
                total += count
                if count:
                    touched.append(table)
            else:
                print(f"[StockTip] 取消重点关注失败（{table}）：{err}")

        if touched:
            refresh_map = {name: refresh for name, _reload, refresh
                           in self.FOCUS_TABLE_SPECS}
            for table in touched:
                refresh_fn = getattr(self, refresh_map.get(table, ""), None)
                if callable(refresh_fn):
                    try:
                        refresh_fn()
                    except Exception:
                        pass

        self._reload_important_codes()
        return total

    def set_focus_type(self, rowid: int, focus_type: int) -> bool:
        db = self._ensure_write_db()
        if db is None:
            return False

        query = QSqlQuery(db)
        query.prepare(UPDATE_FOCUS_TYPE_SQL)
        query.addBindValue(int(focus_type))
        query.addBindValue(int(rowid))

        if not query.exec():
            err = query.lastError().text()
            query.finish()
            QMessageBox.critical(self, "修改关注类型失败", err)
            return False

        affected = query.numRowsAffected()
        query.finish()

        self.refresh_focus()
        self._reload_important_codes()
        if affected <= 0:
            QMessageBox.warning(self, "修改关注类型失败", "没有找到对应的记录。")
            return False
        return True

    def add_comment(self, code: str, name: str) -> bool:
        dlg = CommentDialog("Add comment", code, name, "", self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return False

        text = dlg.text()
        if not text:
            QMessageBox.information(self, "提示", "评论内容为空，未保存。")
            return False

        db = self._ensure_write_db()
        if db is None:
            return False

        query = QSqlQuery(db)
        query.prepare(INSERT_COMMENT_SQL)
        query.addBindValue(self._today_iso())
        query.addBindValue(code)
        query.addBindValue(name)
        query.addBindValue(text)

        if not query.exec():
            err = query.lastError().text()
            query.finish()
            QMessageBox.critical(self, "保存评论失败", err)
            return False

        query.finish()
        if self.focus_panel is not None:
            self.focus_panel.reload_flow()
        return True

    def modify_comment(self, rowid: int, old_text: str,
                       code: str = "", name: str = "") -> bool:
        dlg = CommentDialog("Modify Comment", code, name, old_text, self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return False

        text = dlg.text()
        if not text:
            QMessageBox.information(self, "提示", "评论内容不能为空。")
            return False
        if text == old_text:
            return False

        db = self._ensure_write_db()
        if db is None:
            return False

        query = QSqlQuery(db)
        query.prepare(UPDATE_COMMENT_SQL)
        query.addBindValue(text)
        query.addBindValue(rowid)

        if not query.exec():
            err = query.lastError().text()
            query.finish()
            QMessageBox.critical(self, "修改评论失败", err)
            return False

        affected = query.numRowsAffected()
        query.finish()

        if affected <= 0:
            QMessageBox.warning(self, "修改评论失败", "没有找到对应的记录。")
            return False

        if self.focus_panel is not None:
            self.focus_panel.reload_flow()
        return True

    # ------------------------- 明细 / 资金流向窗口 -------------------------
    def show_stock_detail(self, code: str, name: str, table: str):
        dlg = StockDetailDialog(code, name, table, self.db, self)
        dlg.destroyed.connect(lambda _=None, d=dlg: self._forget_dialog(d))
        self._detail_dialogs.append(dlg)
        dlg.show()

    def show_stock_flow(self, code: str, name: str):
        dlg = StockFlowDialog(code, name, self.db, self, self._flow_cache)
        dlg.destroyed.connect(lambda _=None, d=dlg: self._forget_dialog(d))
        self._detail_dialogs.append(dlg)
        dlg.show()
        dlg.start()

    def _forget_dialog(self, dlg):
        if dlg in self._detail_dialogs:
            self._detail_dialogs.remove(dlg)

    # ------------------------- 刷新 -------------------------
    def reload_all(self):
        self._flow_cache.clear()
        self._reload_focused_codes()
        self._reload_rise_focus_codes()
        self._reload_drop_focus_codes()
        self._reload_delta_focus_codes()
        self._reload_week_rise_focus_codes()
        self._reload_important_codes()
        self._reload_vip_codes()
        for table in self.tables:
            table.load()
        self.refresh_charts()
        self.refresh_limit_panels()
        self.refresh_ranking_panel()
        self.refresh_rise_focus_panel()
        self.refresh_drop_focus_panel()
        self.refresh_delta_panel()
        self.refresh_delta_focus_panel()
        self.refresh_focus()
        self.refresh_realtime_panel()
        self.refresh_week_rise_panel()
        self.refresh_week_rise_focus_panel()
        self.refresh_rise_study_panel()
        self.refresh_rise_inspect_panel()
        for finder in self.finders:
            finder.refresh()

    def closeEvent(self, event):
        answer = QMessageBox.question(
            self, "退出确认",
            "确定要退出 StockTip 吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            event.ignore()
            return

        if self.write_db is not None:
            self.write_db.close()
            self.write_db = None
        if QSqlDatabase.contains(WRITE_CONNECTION):
            QSqlDatabase.removeDatabase(WRITE_CONNECTION)
        super().closeEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = Widget()
    w.show()
    sys.exit(app.exec())