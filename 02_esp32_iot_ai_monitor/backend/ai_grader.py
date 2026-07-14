"""
=============================================================================
AI 判级引擎
=============================================================================
功能：根据传感器数据判断当前空气质量等级。

提供两种模式：
  模式 1（默认）：规则引擎
    - 纯本地判断，根据预设阈值打分
    - 优点：离线、零费用、实时
    - 缺点：规则固定，不会"学习"

  模式 2（可选）：DeepSeek LLM 智能判级
    - 调用 DeepSeek API，让大模型分析数据
    - 优点：能给出更详细的建议
    - 缺点：需要联网 + API Key + 有费用
    - 失败时自动降级到规则引擎

等级定义：
  safe    = 🟢 安全，各项指标正常
  warning = 🟡 警告，数值偏高，需要注意
  danger  = 🔴 危险，严重超标，需立即处理
=============================================================================
"""

import os

# ==================== DeepSeek API 配置 ====================

# 从系统环境变量读取 API Key
# 用法（启动前执行）：set DEEPSEEK_API_KEY=sk-xxxxx
# 不设置也能用，只是 LLM 模式不可用，规则引擎不受影响
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")

# DeepSeek API 地址（国内直连，不会被墙）
DEEPSEEK_BASE_URL = "https://api.deepseek.com"


# ==================== 模式 1：规则引擎 ====================

def rule_based_grade(smoke_raw: int, temp: float, humidity: float) -> tuple:
    """
    根据预设阈值判断空气质量等级。

    参数：
      smoke_raw: MQ2 传感器 ADC 原始值（0-4095）
                 - 干净空气约 500-1500
                 - 轻度污染 1500-2500
                 - 严重污染 > 3000
      temp:      温度（摄氏度）
                 - 正常室温 15-35°C
                 - > 45°C 环境过热
                 - > 55°C 可能有火灾风险
      humidity:  湿度（百分比），本函数暂未使用，保留供后续扩展

    返回：
      (grade, reason) 元组
        grade:  "safe" / "warning" / "danger"
        reason: 中文说明文字
    """
    # ---- 危险级别：任一指标严重超标 ----
    if smoke_raw > 3000 or temp > 55:
        return (
            "danger",
            f"⚠️ 危险！烟雾={smoke_raw}, 温度={temp}°C 严重超标，请立即检查！"
        )

    # ---- 警告级别：指标明显偏离正常 ----
    if smoke_raw > 2000 or temp > 45:
        return (
            "warning",
            f"烟雾={smoke_raw}, 温度={temp}°C 超出正常范围，请关注"
        )

    # ---- 轻度警告：数值偏高，提醒注意 ----
    if smoke_raw > 1200 or temp > 38:
        return (
            "warning",
            f"数值偏高：烟雾={smoke_raw}, 温度={temp}°C，请注意通风"
        )

    # ---- 安全 ----
    return ("safe", "✅ 所有指标正常，空气质量良好")


# ==================== 模式 2：LLM 智能判级 ====================

def llm_grade(smoke_raw: int, temp: float, humidity: float) -> tuple:
    """
    调用 DeepSeek API，让大模型分析传感器数据。
    失败时自动降级为规则引擎。

    调用方式：OpenAI 兼容的 HTTP POST 请求
    （DeepSeek 的 API 和 OpenAI 格式完全兼容，不用额外装 SDK）
    """
    # 没有 API Key 就直接降级
    if not DEEPSEEK_API_KEY:
        return ("safe", "[LLM 未配置] 请设置环境变量 DEEPSEEK_API_KEY")

    try:
        # 用 Python 标准库发 HTTP 请求，不依赖第三方库
        from urllib import request
        import json

        # ---- 构造 Prompt（告诉模型它的角色和要做什么） ----
        prompt = f"""你是一个环境监测专家。请根据以下传感器数据判断空气质量等级，用 JSON 回复。

传感器数据：
- MQ2 烟雾传感器原始值：{smoke_raw}（ESP32-C3 12位 ADC，范围 0-4095，正常约 500-1500）
- 温度：{temp}°C
- 湿度：{humidity}%

请仅返回 JSON（不要其他内容）：
{{"grade": "safe/warning/danger", "reason": "用中文简要说明理由和建议"}}"""

        # ---- 构造 API 请求体 ----
        data = json.dumps({
            "model": "deepseek-chat",       # DeepSeek 对话模型
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.3,             # 0.3 = 输出较确定，不乱发挥
            "max_tokens": 200               # 限制回复长度，够用即可
        }).encode("utf-8")                   # 转为字节，HTTP 传输需要

        # ---- 发送 HTTP POST 请求 ----
        req = request.Request(
            f"{DEEPSEEK_BASE_URL}/v1/chat/completions",
            data=data,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {DEEPSEEK_API_KEY}"
            }
        )

        # ---- 读取并解析响应 ----
        with request.urlopen(req, timeout=10) as resp:
            result = json.loads(resp.read())
            content = result["choices"][0]["message"]["content"]

        # ---- 从 LLM 回复中提取 JSON ----
        parsed = json.loads(content)
        grade = parsed.get("grade", "safe")
        reason = parsed.get("reason", "无法解析 AI 回复")

        # 安全校验：防止模型返回不规范的等级名
        if grade not in ("safe", "warning", "danger"):
            grade = "safe"

        return (grade, f"[AI] {reason}")

    except Exception as e:
        # 任何异常（网络超时、API 报错、JSON 解析失败）都降级到规则引擎
        print(f"[LLM] 调用失败，降级为规则引擎: {e}")
        return rule_based_grade(smoke_raw, temp, humidity)


# ==================== 统一入口 ====================

def grade_data(smoke_raw: int, temp: float, humidity: float,
               use_llm: bool = False) -> tuple:
    """
    统一的 AI 判级入口函数。
    供 main.py 中 POST /api/data 调用。

    参数：
      smoke_raw: MQ2 原始值
      temp:      温度
      humidity:  湿度
      use_llm:   是否启用 LLM 模式（需提前设置 DEEPSEEK_API_KEY 环境变量）

    返回：
      (grade, reason) 元组
    """
    if use_llm and DEEPSEEK_API_KEY:
        return llm_grade(smoke_raw, temp, humidity)
    # 默认走规则引擎
    return rule_based_grade(smoke_raw, temp, humidity)
