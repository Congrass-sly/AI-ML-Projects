"""
=============================================================================
FastAPI 主程序 — ESP32 环境监测系统后端
=============================================================================

启动方式：
  在 backend 目录下执行：
  uvicorn main:app --reload --host 0.0.0.0 --port 8000

  参数说明：
    main:app        → main.py 里的 app 对象
    --reload        → 代码修改后自动重启（开发用）
    --host 0.0.0.0  → 允许局域网内其他设备访问（ESP32 需要）
    --port 8000     → 监听 8000 端口

访问地址：
  http://localhost:8000/docs          → 自动生成的 API 文档（可在线测试）
  http://localhost:8000/api/dashboard → 仪表盘页面
  http://localhost:8000/api/status    → ESP32 轮询告警
=============================================================================
"""

from fastapi import FastAPI, Request, Query
from fastapi.responses import HTMLResponse
from datetime import datetime
import os

# 导入项目的其他模块
from models import SensorData, ReadingResponse, StatusResponse
from database import init_db, insert_reading, get_latest, get_history
from ai_grader import grade_data
from alerts import check_and_alert, get_device_alert


# ==================== 创建 FastAPI 应用 ====================

app = FastAPI(
    title="ESP32 Environmental Monitor",     # API 文档标题
    description="ESP32-C3 多传感器环境监测系统",  # API 文档描述
    version="1.0.0"
)

# 应用启动时自动初始化数据库（建表）
init_db()

# 仪表盘 HTML 文件的路径
DASHBOARD_PATH = os.path.join(os.path.dirname(__file__), "dashboard.html")


# ==================== API 端点 ====================

@app.post("/api/data")
def receive_data(data: SensorData):
    """
    【核心接口】ESP32 上传传感器数据 → AI 判级 → 入库 → 返回告警

    请求方式：POST（ESP32 用 HTTPClient 发送）
    请求体：JSON，格式见 models.py 中的 SensorData

    处理流程：
      1. 把 MQ2 原始值换算为电压
      2. 调用 AI 判级引擎（规则引擎，离线）
      3. 根据判级结果决定是否创建告警
      4. 所有数据写入 SQLite 数据库
      5. 返回判级结果和告警信息给 ESP32

    返回示例：
      {
        "status": "ok",
        "grade": "safe",
        "grade_reason": "✅ 所有指标正常，空气质量良好",
        "alert": {"has_alert": false, "level": "safe", "message": "正常"}
      }
    """
    # ---- 1. 换算烟雾电压 ----
    # ESP32-C3 ADC 是 12 位（0-4095），参考电压 3.3V
    smoke_voltage = round(data.smoke_raw * 3.3 / 4095.0, 3) if data.smoke_raw else 0

    # ---- 2. AI 判级（双阶段） ----
    # 阶段 1：规则引擎快速判断（离线、免费、每 5 秒都跑）
    # 阶段 2：只有 warning/danger 时才唤醒 DeepSeek LLM 做深度分析
    from ai_grader import grade_data, rule_based_grade, llm_grade
    import os

    grade, reason = rule_based_grade(
        data.smoke_raw or 0,
        data.temperature or 0,
        data.humidity or 0
    )

    # 只有异常时才调 LLM（省 token）
    if grade in ("warning", "danger") and os.getenv("DEEPSEEK_API_KEY", ""):
        llm_grade_val, llm_reason = llm_grade(
            data.smoke_raw or 0,
            data.temperature or 0,
            data.humidity or 0
        )
        # LLM 成功了就用它的，失败就用规则引擎的
        if llm_reason and not llm_reason.startswith("[LLM 未配置]"):
            grade, reason = llm_grade_val, llm_reason

    # ---- 3. 生成告警 ----
    alert = check_and_alert(data.device_id, grade, reason)

    # ---- 4. 写入数据库 ----
    insert_reading({
        "device_id": data.device_id,
        "smoke_raw": data.smoke_raw or 0,
        "smoke_voltage": smoke_voltage,
        "temperature": data.temperature or 0,
        "humidity": data.humidity or 0,
        "grade": grade,
        "grade_reason": reason,
        "alert_active": alert["has_alert"],
    })

    # ---- 5. 返回给 ESP32 ----
    return {
        "status": "ok",
        "grade": grade,
        "grade_reason": reason,
        "alert": alert,
    }


@app.get("/api/data/latest")
def latest_data(device_id: str = "esp32c3_01"):
    """
    获取指定设备最新一条读数。
    仪表盘页面用这个接口每 5 秒刷新数据。

    用法：GET /api/data/latest?device_id=esp32c3_01

    示例返回：
      {
        "id": 123,
        "device_id": "esp32c3_01",
        "smoke_raw": 800,
        "temperature": 28.5,
        "humidity": 55.2,
        "grade": "safe",
        ...
      }
    """
    row = get_latest(device_id)
    if not row:
        return {"error": "no data", "message": "还没有数据，请先让 ESP32 上传"}
    return dict(row)


@app.get("/api/data/history")
def history_data(hours: int = 24, limit: int = 200):
    """
    查询最近 N 小时的历史数据。
    用于画趋势图。

    用法：GET /api/data/history?hours=24&limit=200

    参数：
      hours: 往前多少小时（默认 24）
      limit: 最多返回条数（默认 200）

    示例返回：
      {"count": 45, "data": [{...}, {...}, ...]}
    """
    rows = get_history(hours, limit)
    return {"count": len(rows), "data": rows}


@app.get("/api/status")
def check_status(device_id: str = "esp32c3_01"):
    """
    ESP32 轮询告警接口。
    ESP32 每 5 秒调用一次："有没有新的告警要我处理？"

    用法：GET /api/status?device_id=esp32c3_01

    返回格式：
      有告警 → {"has_alert": true,  "level": "danger", "message": "..."}
      无告警 → {"has_alert": false, "level": "safe",   "message": "正常"}

    每次查询后告警自动标记为"已确认"，不会重复推送。
    """
    return get_device_alert(device_id)


@app.get("/api/dashboard", response_class=HTMLResponse)
def dashboard():
    """
    返回仪表盘网页。
    浏览器直接访问 http://localhost:8000/api/dashboard 就能看到。
    页面每 5 秒自动通过 JavaScript 调用 /api/data/latest 刷新数据。
    """
    if os.path.exists(DASHBOARD_PATH):
        with open(DASHBOARD_PATH, "r", encoding="utf-8") as f:
            return f.read()
    return "<h1>Dashboard not found</h1>"


@app.get("/")
def root():
    """根路径：返回简单的 API 说明"""
    return {
        "message": "ESP32 Env Monitor API v1.0",
        "docs": "/docs",
        "dashboard": "/api/dashboard",
        "endpoints": [
            "POST /api/data        — 上传传感器数据",
            "GET  /api/data/latest  — 最新读数",
            "GET  /api/data/history — 历史数据",
            "GET  /api/status       — 告警轮询",
            "GET  /api/dashboard    — 仪表盘",
        ]
    }
