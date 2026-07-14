"""
=============================================================================
SQLite 数据库模块
=============================================================================
负责所有数据存储和查询操作。使用 SQLite 是因为：
  1. 零配置：不需要安装数据库软件，一个文件搞定
  2. Python 自带 sqlite3 模块，无需额外安装
  3. 适合个人/家庭项目，数据量不大

数据库文件位置：backend/sensor.db（自动生成）

两张表：
  - sensor_readings：存储每次传感器读数
  - alerts：存储告警记录
=============================================================================
"""

import sqlite3
import os

# 数据库文件路径：放在和 database.py 同目录下
DB_PATH = os.path.join(os.path.dirname(__file__), "sensor.db")


def get_db():
    """
    获取数据库连接。
    每调用一次就新建一个连接，用完记得 conn.close()

    row_factory = sqlite3.Row 的作用：
      让查询结果可以用 dict(行) 的方式转成字典，
      否则默认返回元组，访问字段名不方便。
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """
    初始化数据库：创建表（如果不存在）。
    在 FastAPI 启动时自动调用一次。

    SQLite 语法说明：
      - IF NOT EXISTS：表已存在就跳过，不会重复创建
      - INTEGER PRIMARY KEY AUTOINCREMENT：自增主键
      - DEFAULT 0：不填时默认值
      - TIMESTAMP DEFAULT CURRENT_TIMESTAMP：自动填当前时间
    """
    conn = get_db()
    conn.executescript("""
        -- 传感器读数表：每次 ESP32 上传数据写入一行
        CREATE TABLE IF NOT EXISTS sensor_readings (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            device_id       TEXT NOT NULL,          -- 设备编号
            smoke_raw       INTEGER DEFAULT 0,      -- MQ2 原始 ADC 值（0-4095）
            smoke_voltage   REAL DEFAULT 0.0,       -- 换算电压
            temperature     REAL DEFAULT 0.0,       -- 温度 ℃
            humidity        REAL DEFAULT 0.0,       -- 湿度 %
            grade           TEXT DEFAULT 'safe',     -- AI 判级结果
            grade_reason    TEXT DEFAULT '',         -- AI 判级理由
            alert_active    INTEGER DEFAULT 0,       -- 是否触发告警（0/1）
            created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP  -- 写入时间
        );

        -- 告警记录表：AI 判为 warning 或 danger 时插入
        CREATE TABLE IF NOT EXISTS alerts (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            device_id   TEXT NOT NULL,              -- 设备编号
            level       TEXT NOT NULL,               -- 等级：info/warning/danger
            message     TEXT DEFAULT '',             -- 告警内容
            ack         INTEGER DEFAULT 0,           -- ESP32 是否已确认（0/1）
            resolved    INTEGER DEFAULT 0,           -- 告警是否已解除（0/1）
            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    conn.commit()  # 提交事务，确保写入生效
    conn.close()
    print(f"[DB] 数据库已初始化: {DB_PATH}")


# ==================== 传感器读数操作 ====================

def insert_reading(data: dict):
    """
    插入一条传感器读数到 sensor_readings 表。

    参数 data 字典需要包含的键：
      device_id, smoke_raw, smoke_voltage, temperature,
      humidity, grade, grade_reason, alert_active

    使用参数化查询（? 占位符），防止 SQL 注入。
    """
    conn = get_db()
    conn.execute("""
        INSERT INTO sensor_readings
            (device_id, smoke_raw, smoke_voltage, temperature,
             humidity, grade, grade_reason, alert_active)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data["device_id"],
        data["smoke_raw"],
        data["smoke_voltage"],
        data["temperature"],
        data["humidity"],
        data["grade"],
        data["grade_reason"],
        1 if data.get("alert_active") else 0,  # Python bool → SQLite int
    ))
    conn.commit()
    conn.close()


def get_latest(device_id: str):
    """
    获取指定设备的最新一条读数。
    用于仪表盘页面实时刷新。
    返回字典，没有数据时返回 None。
    """
    conn = get_db()
    row = conn.execute(
        "SELECT * FROM sensor_readings WHERE device_id=? ORDER BY id DESC LIMIT 1",
        (device_id,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def get_history(hours: int = 24, limit: int = 500):
    """
    获取最近 N 小时的历史数据。
    默认查 24 小时，最多 500 条。

    参数：
      hours: 往前查多少小时（=24 表示查最近 24 小时）
      limit: 最多返回多少条（防止数据太多撑爆内存）

    用于图表绘制。
    """
    conn = get_db()
    rows = conn.execute("""
        SELECT * FROM sensor_readings
        WHERE created_at >= datetime('now', ? || ' hours', 'localtime')
        ORDER BY id DESC LIMIT ?
    """, (f"-{hours}", limit)).fetchall()
    conn.close()
    return [dict(r) for r in rows]  # 每行转为字典


# ==================== 告警操作 ====================

def insert_alert(device_id: str, level: str, message: str):
    """
    创建一条告警记录。
    当 AI 判级为 warning 或 danger 时调用。
    """
    conn = get_db()
    conn.execute(
        "INSERT INTO alerts (device_id, level, message) VALUES (?, ?, ?)",
        (device_id, level, message)
    )
    conn.commit()
    conn.close()
    print(f"[ALERT] {level.upper()}: {message}")


def get_unacked_alert(device_id: str):
    """
    获取设备一条未确认的告警。
    ESP32 通过 GET /api/status 轮询时会调用。

    条件：
      - ack=0：还没有被 ESP32 读取过
      - resolved=0：告警尚未解除
    按 id 倒序取最新一条。
    """
    conn = get_db()
    row = conn.execute(
        "SELECT * FROM alerts WHERE device_id=? AND ack=0 AND resolved=0 "
        "ORDER BY id DESC LIMIT 1",
        (device_id,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def ack_alert(alert_id: int):
    """
    将告警标记为"已确认"。
    ESP32 读完告警后调用，避免重复推送同一条。
    """
    conn = get_db()
    conn.execute("UPDATE alerts SET ack=1 WHERE id=?", (alert_id,))
    conn.commit()
    conn.close()
