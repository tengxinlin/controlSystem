# -*- coding: utf-8 -*-
"""数据库初始化支持：在数据库文件缺失时生成"结构可用"的空库。

说明
----
本项目的参考数据（Reaches / Fence / LedInfo / LoraInfo / topic / Internet 等）
来自业务服务器，无法凭空生成。因此这里的职责是：
1. 数据库文件不存在时，按线上库的实际结构建出核心表，避免程序启动即报
   "no such table"；
2. 若程序目录存在模板库（test.db 或 test.db.template），优先复制模板，
   DB 层会先执行 seed_file，此时本模块只做补充建表；
3. 检测 Reaches 是否为空，为空时给出明确的初始化提示。

表结构与当前 test.db 保持一致（字段名、类型、主键）。
"""

from typing import List

# 核心表建表语句：与线上库结构一致，统一加 IF NOT EXISTS 以便幂等执行
CORE_SCHEMA = {
    "Reaches": """
        CREATE TABLE IF NOT EXISTS "Reaches" (
          "ReachId" TEXT,
          "ReachCode" INT,
          "ReachName" TEXT,
          "CenterP" TEXT,
          "UpBordLine" TEXT,
          "DownBordLine" TEXT,
          "UpWhistle" TEXT,
          "DownWhistle" TEXT,
          "Color" TEXT,
          "UpCalculateRange" TEXT,
          "DownCalculateRange" TEXT,
          "UpNotice" TEXT,
          "DnNotice" TEXT,
          "DayTime" TEXT,
          "NightTime" TEXT,
          "LedAName" TEXT(20),
          "LedBName" TEXT(20),
          "LedCName" TEXT(20),
          "LedDName" TEXT(20),
          "LedAID" TEXT(20),
          "LedBID" TEXT(20),
          "LedCID" TEXT(20),
          "LedDID" TEXT(20)
        )
    """,
    "Internet": """
        CREATE TABLE IF NOT EXISTS "Internet" (
          "address" TEXT(20),
          "Account" TEXT(20),
          "Psw" TEXT(20),
          "ServiceUrl" TEXT(30),
          "netChoice" TEXT(20),
          "Port" TEXT(8)
        )
    """,
    "Fence": """
        CREATE TABLE IF NOT EXISTS "Fence" (
          "FenceName" TEXT(12) NOT NULL,
          "FenceType" TEXT(12) NOT NULL,
          "PointList" TEXT(1000) NOT NULL,
          "ReachName" TEXT(4) NOT NULL,
          "ReachCode" integer(4) NOT NULL
        )
    """,
    "LedInfo": """
        CREATE TABLE IF NOT EXISTS "LedInfo" (
          "reachCode" Text(20),
          "ledID" TEXT(20),
          "ledName" TEXT(20),
          "LEDPublish" TEXT(20),
          "LEDReceive" TEXT(20)
        )
    """,
    "LoraInfo": """
        CREATE TABLE IF NOT EXISTS "LoraInfo" (
          "reachCode" Text(20),
          "LoraID" TEXT(20),
          "LoRaPlace" TEXT(20),
          "LoRaPublish" TEXT(20),
          "LoRaReceive" TEXT(20),
          "InternetType" TEXT(20)
        )
    """,
    "topic": """
        CREATE TABLE IF NOT EXISTS "topic" (
          "reachCode" integer,
          "topic" TEXT,
          "type" TEXT,
          "network" TEXT
        )
    """,
    "ChannelMileageLine": """
        CREATE TABLE IF NOT EXISTS "ChannelMileageLine" (
          "KM" integer(4) NOT NULL,
          "Points" TEXT(20) NOT NULL,
          PRIMARY KEY ("KM")
        )
    """,
    "CommandRecord": """
        CREATE TABLE IF NOT EXISTS "CommandRecord" (
          "id" INTEGER PRIMARY KEY AUTOINCREMENT,
          "mmsi" TEXT NOT NULL,
          "name" TEXT NOT NULL,
          "direction" TEXT NOT NULL,
          "tug_count" INTEGER DEFAULT 0,
          "cargo" TEXT,
          "actual_load" REAL DEFAULT 0,
          "rated_load" REAL DEFAULT 0,
          "water_level" text DEFAULT 0,
          "duty_person" TEXT,
          "weather" TEXT,
          "pushing_status" TEXT,
          "remarks" TEXT,
          "forecast_time" INTEGER DEFAULT 0,
          "supplement_time" INTEGER DEFAULT 0,
          "start_hang_time" INTEGER DEFAULT 0,
          "half_pole_time" INTEGER DEFAULT 0,
          "enter_channel_time" INTEGER DEFAULT 0,
          "exit_channel_time" INTEGER DEFAULT 0,
          "create_time" INTEGER DEFAULT 0,
          "last_update" INTEGER DEFAULT 0,
          "is_active" INTEGER DEFAULT 1,
          "oracleID" INTEGER DEFAULT 0,
          "reachId" text,
          "reach_code" TEXT,
          "draught" TEXT,
          "reach_work" TEXT
        )
    """,
    "Weather": """
        CREATE TABLE IF NOT EXISTS "Weather" (
          "Weather" TEXT(4) NOT NULL
        )
    """,
    "VHFip": """
        CREATE TABLE IF NOT EXISTS "VHFip" (
          "ReachCode" Text(20),
          "VHFIP" TEXT(20),
          "vhfPort" TEXT(20),
          "sendType" TEXT(20)
        )
    """,
    "VHFphrase": """
        CREATE TABLE IF NOT EXISTS "VHFphrase" (
          "Phrase" TEXT(20) NOT NULL,
          "ReachCode" integer,
          PRIMARY KEY ("Phrase")
        )
    """,
    "ShipName": """
        CREATE TABLE IF NOT EXISTS "ShipName" (
          "MMSI" TEXT(9) NOT NULL,
          "ShipName" TEXT(20) NOT NULL,
          PRIMARY KEY ("MMSI")
        )
    """,
    "turnAroundShips": """
        CREATE TABLE IF NOT EXISTS "turnAroundShips" (
          "MMSI" TEXT(12) NOT NULL,
          "shipName" TEXT(8) NOT NULL,
          "times" text(8),
          "ReachCode" integer(4) NOT NULL
        )
    """,
    "PlaceName": """
        CREATE TABLE IF NOT EXISTS "PlaceName" (
          "PlaceName" TEXT(10) NOT NULL,
          "PlacePoints" TEXT(100) NOT NULL,
          PRIMARY KEY ("PlaceName")
        )
    """,
    "ShipPlaceTipUp": """
        CREATE TABLE IF NOT EXISTS "ShipPlaceTipUp" (
          "TipPlaceName" TEXT NOT NULL,
          "Points" TEXT,
          "ReachName" TEXT,
          "ReachCode" integer,
          PRIMARY KEY ("TipPlaceName")
        )
    """,
    "ShipPlaceTipDn": """
        CREATE TABLE IF NOT EXISTS "ShipPlaceTipDn" (
          "TipPlaceName" TEXT NOT NULL,
          "Points" TEXT,
          "ReachName" TEXT,
          "ReachCode" integer,
          PRIMARY KEY ("TipPlaceName")
        )
    """,
    "UseAisInfo": """
        CREATE TABLE IF NOT EXISTS "UseAisInfo" (
          "MMSI" TEXT,
          "ReceiveTime" datetime,
          "Lng" TEXT,
          "Lat" TEXT,
          "Cog" TEXT,
          "Head" TEXT,
          "Speed" text,
          "Topic" TEXT,
          "RealTime" datetime
        )
    """,
    "DailyInfo": """
        CREATE TABLE IF NOT EXISTS "DailyInfo" (
          "Date" datetime,
          "User" TEXT,
          "DailyInfo" TEXT
        )
    """,
    "ErrorInfo": """
        CREATE TABLE IF NOT EXISTS "ErrorInfo" (
          "Date" datetime,
          "Title" TEXT,
          "ErrorInfo" TEXT
        )
    """,
    "SimulateCommandRecord": """
        CREATE TABLE IF NOT EXISTS "SimulateCommandRecord" (
          "Id" INTEGER NOT NULL,
          "MMSI" TEXT,
          "ShipName" TEXT,
          "Tug" TEXT,
          "UpDn" TEXT,
          "NoticeTime" text,
          "SupplementTime" text,
          "SuspendTime" text,
          "HalfTime" text,
          "SlotTime" text,
          "OutTime" text,
          "PassTime" text,
          "Remarks" TEXT,
          "Goods" TEXT,
          "RealTonnage" TEXT,
          "MaxTonnage" TEXT,
          "Draught" TEXT,
          "WaterLevel" TEXT,
          "WorkPerson" TEXT,
          "ReachWork" TEXT,
          "OperatTime" datetime NOT NULL,
          "Weather" TEXT,
          "ReachId" text,
          "ReachCode" TEXT,
          "ReachName" TEXT,
          "IsComplete" TEXT,
          "TipTime" text,
          "RemoteDbID" text,
          "IsDel" TEXT,
          PRIMARY KEY ("Id")
        )
    """,
}


def _existing_tables(manager) -> List[str]:
    rows = manager.fetch_all("SELECT name FROM sqlite_master WHERE type='table'")
    return [row["name"] for row in rows]


def ensure_core_schema(manager) -> List[str]:
    """确保核心表存在，返回本次新建的表名列表"""
    existing = set(_existing_tables(manager))
    created = []
    for table_name, ddl in CORE_SCHEMA.items():
        if table_name in existing:
            continue
        manager.execute_query(ddl)
        created.append(table_name)
    if created:
        manager.connection.commit()
        print("[数据库] 已创建核心表: %s" % ", ".join(created))
    return created


def reference_data_ready(manager) -> bool:
    """参考数据（Reaches）是否已就绪"""
    try:
        row = manager.fetch_one("SELECT COUNT(1) AS cnt FROM Reaches")
        return bool(row and row.get("cnt"))
    except Exception:
        return False


def bootstrap_if_needed(manager) -> bool:
    """数据库文件为新建时调用：建表并检查参考数据。

    返回 True 表示可以正常使用（Reaches 有数据），False 表示需要初始化数据。
    """
    ensure_core_schema(manager)
    if reference_data_ready(manager):
        return True
    print("[数据库] 警告: Reaches 表为空，缺少河段等参考数据。")
    print("[数据库] 请将已有的 test.db 放到程序目录，或登录后调用 initLocalDB() 从服务器同步。")
    return False
