"""
=============================================================================
告警管理模块
=============================================================================
作用：
  1. 根据 AI 判级结果决定是否创建告警
  2. 为 ESP32 提供告警轮询接口（ESP32 定期问"有没有新告警？"）

告警触发规则：
  - grade = "safe"    → 不告警
  - grade = "warning" → 创建告警，ESP32 蜂鸣器响
  - grade = "danger"  → 创建告警，ESP32 蜂鸣器响（更急）

告警流程：
  AI 判级 → check_and_alert() 创建告警 → 存入数据库
  ESP32 每 5 秒 → GET /api/status → get_device_alert() 查告警
  查到告警 → ESP32 蜂鸣器响 → 标记 ack=1（已确认）
=============================================================================
"""

from database import insert_alert, get_unacked_alert, ack_alert


def check_and_alert(device_id: str, grade: str, reason: str) -> dict:
    """
    根据 AI 判级结果，决定是否生成告警。

    参数：
      device_id: 设备编号
      grade:     AI 判级结果（safe / warning / danger）
      reason:    AI 判级理由文字

    返回：
      {has_alert, level, message}
        给 ESP32 和前端用的统一格式
    """
    if grade == "danger":
        # 危险 → 立即创建告警
        insert_alert(device_id, "danger", reason)
        return {
            "has_alert": True,
            "level": "danger",
            "message": reason
        }

    if grade == "warning":
        # 警告 → 创建告警，提示注意
        insert_alert(device_id, "warning", reason)
        return {
            "has_alert": True,
            "level": "warning",
            "message": reason
        }

    # 安全 → 不告警
    return {
        "has_alert": False,
        "level": "safe",
        "message": "正常"
    }


def get_device_alert(device_id: str) -> dict:
    """
    ESP32 轮询接口：查询是否有未读告警。
    查到告警后自动标记为"已确认"（ack=1），防止重复推送。

    参数：
      device_id: 设备编号

    返回：
      {has_alert, level, message}
        和 check_and_alert 返回的格式一致
    """
    alert = get_unacked_alert(device_id)

    if alert:
        # 有告警 → 标记为已确认，下次不再推送
        ack_alert(alert["id"])
        return {
            "has_alert": True,
            "level": alert["level"],
            "message": alert["message"]
        }

    # 没有新告警
    return {
        "has_alert": False,
        "level": "safe",
        "message": "正常"
    }
