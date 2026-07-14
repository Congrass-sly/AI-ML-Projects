"""
=============================================================================
Pydantic 数据模型
=============================================================================
作用：定义请求和响应的"数据形状"，FastAPI 用它自动做参数校验和生成 API 文档。

简单理解：就像给 JSON 数据定一个"模板"，字段名和类型不对就自动报错。
=============================================================================
"""

from pydantic import BaseModel   # 所有数据模型的基类
from typing import Optional      # 表示"可选字段" , 可以不给值
from datetime import datetime


# ==================== 请求模型（ESP32 → 服务端） ====================

class SensorData(BaseModel):
    """
    ESP32 通过 POST /api/data 上传的数据格式

    示例 JSON:
    {
        "device_id": "esp32c3_01",
        "smoke_raw": 800,
        "temperature": 28.5,
        "humidity": 55.2
    }
    """
    device_id: str              # 设备唯一编号，区分多个 ESP32
    smoke_raw: Optional[int] = 0       # MQ2 烟雾传感器原始 ADC 值（0-4095）
    temperature: Optional[float] = 0.0  # 温度，单位：摄氏度
    humidity: Optional[float] = 0.0     # 湿度，单位：百分比


# ==================== 响应模型（服务端 → ESP32 / 浏览器） ====================

class ReadingResponse(BaseModel):
    """
    返回给前端的单条传感器读数（包含 AI 判级结果）

    用于 GET /api/data/latest 接口
    """
    id: int                     # 数据库自增 ID
    device_id: str              # 设备编号
    smoke_raw: int              # MQ2 原始值
    smoke_voltage: float         # MQ2 换算电压（V）
    temperature: float           # 温度 ℃
    humidity: float              # 湿度 %
    grade: str                  # AI 判定的等级：safe / warning / danger
    grade_reason: str           # AI 判定理由（中文说明）
    alert_active: bool           # 是否触发了告警
    created_at: str             # 数据入库时间


class StatusResponse(BaseModel):
    """
    ESP32 通过 GET /api/status 轮询告警时，返回这个格式

    示例:
    {
        "has_alert": true,
        "level": "warning",
        "message": "烟雾浓度偏高，请注意通风"
    }
    """
    has_alert: bool             # True = 有未读告警，False = 一切正常
    level: str                  # 告警等级：safe / warning / danger
    message: str                # 告警详情（中文）


class AlertItem(BaseModel):
    """
    告警记录（暂时备用，后续可扩展告警列表页）
    """
    id: int
    device_id: str
    level: str
    message: str
    ack: bool                   # ESP32 是否已确认收到
    resolved: bool              # 告警是否已解除
    created_at: str
