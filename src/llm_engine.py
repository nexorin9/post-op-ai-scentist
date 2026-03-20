"""LLM Engine for Post-Op AI Scentist.

支持 Anthropic Claude 和 OpenAI GPT 两种 LLM provider，
通过环境变量 LLM_PROVIDER 选择（anthropic 或 openai）。
无 API 密钥时使用模拟响应（mock mode）。
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from datetime import datetime
from typing import Generator, Optional

from dotenv import load_dotenv

from .models import PatientMonitoringData

load_dotenv()

# Prompt 缓存，避免重复 API 调用
_PROMPT_CACHE: dict[str, str] = {}

# 风险信号关键词（用于 mock 模式识别）
RISK_SIGNALS = {
    "低氧": ["spo2", "低", "下降", "缺氧"],
    "血压升高": ["sbp", "dbp", "高", "升高", "高血压"],
    "心率加快": ["heart_rate", "快", "加快", "心动过速", "心悸"],
    "发热": ["temperature", "热", "发烧", "体温升高"],
    "少尿": ["urine_output", "少尿", "尿量减少"],
    "无尿": ["urine_output", "无尿", "尿量极少"],
    "引流量增多": ["drain_output", "引流", "增多"],
    "引流液血性": ["drain", "血性", "血液"],
}


def _compute_cache_key(patient_id: str, surgery_type: str, monitoring_hours: float) -> str:
    """计算缓存键."""
    content = f"{patient_id}:{surgery_type}:{monitoring_hours}"
    return hashlib.md5(content.encode()).hexdigest()


def build_nursing_prompt(data: PatientMonitoringData) -> str:
    """将 PatientMonitoringData 转换为结构化 prompt。

    Args:
        data: 患者监护数据

    Returns:
        格式化的 prompt 字符串
    """
    hours = data.get_monitoring_hours()

    # 构建生命体征表格
    vitals_lines = []
    for point in data.monitoring_data:
        vs = point.vital_signs
        vitals_lines.append(
            f"| {point.time.strftime('%H:%M')} | {vs.heart_rate} | "
            f"{vs.sbp}/{vs.dbp} | {vs.spo2}% | {vs.temperature}°C | "
            f"{vs.urine_output}ml/h | {vs.drain_output}ml/h |"
        )

    vitals_table = "\n".join(vitals_lines)

    # 构建护理记录文本
    nursing_notes = []
    for record in data.nursing_records:
        nursing_notes.append(f"- [{record.time.strftime('%H:%M')}] {record.content}")

    nursing_text = "\n".join(nursing_notes) if nursing_notes else "（无护理记录文本）"

    prompt = f"""你是「术后AI护士」，负责阅读术后监护数据，生成第一人称观察日志。

## 患者信息
- 患者ID: {data.patient_id}
- 手术类型: {data.surgery_type}
- 手术开始时间: {data.surgery_time.strftime('%Y-%m-%d %H:%M')}
- 监护时长: 术后约 {hours:.1f} 小时

## 生命体征数据（每30分钟一个数据点）
| 时间 | 心率(bpm) | 血压(mmHg) | 血氧(%) | 体温(°C) | 尿量(ml/h) | 引流(ml/h) |
|------|-----------|------------|---------|----------|------------|------------|
{vitals_table}

## 护理记录文本
{nursing_text}

## 你的任务
请以「术后AI护士」的第一人称视角，生成一段观察日志，包含以下三个部分：

### 一、当前状态评估
描述患者目前的整体状态，基于最新生命体征数据。

### 二、异常信号识别
识别所有值得关注的变化趋势或异常指标，说明具体数值和变化方向。

### 三、需要关注的变化趋势
预测接下来需要重点监测的指标和潜在风险。

## 输出格式要求
- 使用中文
- 第一人称「我」进行描述
- 不要虚构任何数据，只基于提供的真实数据
- 如有异常，明确指出异常指标和数值
- 日志长度控制在 300-600 字

请开始生成："""
    return prompt


def _build_mock_response(data: PatientMonitoringData) -> str:
    """生成模拟 AI 护士日志（无 API 密钥时使用）。

    基于数据中的风险信号生成合理的模拟响应。
    """
    # 分析数据中的风险信号
    last_point = data.monitoring_data[-1] if data.monitoring_data else None
    first_point = data.monitoring_data[0] if data.monitoring_data else None

    if not last_point:
        return "【AI护士日志】\n\n监护数据不足，无法生成有效观察报告。"

    vs = last_point.vital_signs
    risk_founds = []

    # 检测血氧
    if vs.spo2 < 95:
        risk_founds.append(f"血氧饱和度偏低（{vs.spo2}%），需警惕低氧血症")
    elif vs.spo2 < 92:
        risk_founds.append(f"【警告】血氧严重偏低（{vs.spo2}%），急需处理！")

    # 检测心率
    if vs.heart_rate > 100:
        risk_founds.append(f"心率偏快（{vs.heart_rate}bpm），可能存在心动过速")
    elif vs.heart_rate > 110:
        risk_founds.append(f"【警告】心率显著加快（{vs.heart_rate}bpm），需紧急关注")

    # 检测血压
    if vs.sbp > 140:
        risk_founds.append(f"收缩压偏高（{vs.sbp}mmHg），监测血压变化")
    elif vs.sbp > 160:
        risk_founds.append(f"【警告】收缩压显著升高（{vs.sbp}mmHg）")

    # 检测体温
    if vs.temperature > 37.5:
        risk_founds.append(f"体温轻度升高（{vs.temperature}°C），观察中")
    elif vs.temperature > 38.0:
        risk_founds.append(f"【警告】发热（{vs.temperature}°C），警惕感染")

    # 检测尿量
    if vs.urine_output < 30:
        risk_founds.append(f"尿量偏少（{vs.urine_output}ml/h），关注肾功能")
    elif vs.urine_output < 20:
        risk_founds.append(f"【警告】少尿（{vs.urine_output}ml/h），需警惕急性肾损伤")

    # 计算风险评分
    risk_score = 0
    for signal in risk_founds:
        if "【警告】" in signal:
            risk_score += 20
        else:
            risk_score += 10

    risk_score = min(risk_score, 100)

    # 生成变化趋势描述
    trend_notes = []
    if first_point and len(data.monitoring_data) > 1:
        delta_hr = vs.heart_rate - first_point.vital_signs.heart_rate
        delta_spo2 = vs.spo2 - first_point.vital_signs.spo2
        delta_temp = vs.temperature - first_point.vital_signs.temperature

        if abs(delta_hr) > 10:
            trend_notes.append(f"心率较术后初期{'升高' if delta_hr > 0 else '下降'} {abs(delta_hr)}bpm")
        if abs(delta_spo2) > 3:
            trend_notes.append(f"血氧较术后初期{'下降' if delta_spo2 < 0 else '上升'} {abs(delta_spo2)}%")
        if abs(delta_temp) > 0.5:
            trend_notes.append(f"体温较术后初期{'上升' if delta_temp > 0 else '下降'} {abs(delta_temp):.1f}°C")

    trend_text = "\n".join(trend_notes) if trend_notes else "各指标未见显著趋势性变化"

    # 构建完整日志
    if risk_score >= 60:
        level_desc = "中高风险"
    elif risk_score >= 40:
        level_desc = "中等风险"
    elif risk_score >= 20:
        level_desc = "低风险"
    else:
        level_desc = "基本正常"

    log = f"""## 【AI护士观察日志】

### 一、当前状态评估

我是术后AI护士，正在对患者 {data.patient_id} 进行监护。该患者于 {data.surgery_time.strftime('%Y-%m-%d %H:%M')} 接受了 {data.surgery_type} 手术，目前术后约 {data.get_monitoring_hours():.1f} 小时。

**当前状态：{level_desc}**

最新监测显示：
- 心率：{vs.heart_rate} bpm
- 血压：{vs.sbp}/{vs.dbp} mmHg
- 血氧：{vs.spo2}%
- 体温：{vs.temperature}°C
- 尿量：{vs.urine_output} ml/h
- 引流量：{vs.drain_output} ml/h

### 二、异常信号识别

{' '.join(risk_founds) if risk_founds else "当前各指标在正常范围内，未发现明显异常信号。"}

### 三、需要关注的变化趋势

{trend_text}

{'**建议：密切监测，及时汇报主管医生。**' if risk_score >= 40 else '**建议：继续常规监护，保持观察。**'}

---
*本日志由 AI 护士系统生成 | 风险评分：{risk_score}/100*
"""
    return log


def _call_anthropic(
    prompt: str,
    model: str,
    api_key: str,
    stream: bool = False,
) -> str | Generator[str, None, None]:
    """调用 Anthropic Claude API。"""
    try:
        import anthropic
    except ImportError:
        raise ImportError("anthropic package not installed. Run: pip install anthropic")

    client = anthropic.Anthropic(api_key=api_key)

    extra_kwargs = {}
    if stream:
        extra_kwargs["stream"] = True

    message = client.messages.create(
        model=model,
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}],
        **extra_kwargs,
    )

    if stream:
        return (_chunk.text for _chunk in message.content if hasattr(_, "text"))
    else:
        return "".join(_.text for _ in message.content)


def _call_openai(
    prompt: str,
    model: str,
    api_key: str,
    stream: bool = False,
) -> str | Generator[str, None, None]:
    """调用 OpenAI GPT API。"""
    try:
        from openai import OpenAI
    except ImportError:
        raise ImportError("openai package not installed. Run: pip install openai")

    client = OpenAI(api_key=api_key)

    extra_kwargs = {}
    if stream:
        extra_kwargs["stream"] = True

    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        **extra_kwargs,
    )

    if stream:
        return (_.content for _ in response.choices if hasattr(_, "content"))
    else:
        return "".join(_.content for _ in response.choices if hasattr(_, "content"))


def _call_llm_with_retry(
    prompt: str,
    provider: str,
    model: str,
    api_key: str,
    stream: bool = False,
    max_retries: int = 3,
) -> str:
    """调用 LLM API，带重试逻辑。"""
    call_func = _call_anthropic if provider == "anthropic" else _call_openai

    for attempt in range(max_retries):
        try:
            return call_func(prompt, model, api_key, stream)
        except Exception as e:
            if attempt < max_retries - 1:
                wait_time = 2 ** attempt
                print(f"[LLM] 调用失败 ({attempt + 1}/{max_retries}): {e}")
                print(f"[LLM] {wait_time}s 后重试...")
                time.sleep(wait_time)
            else:
                print(f"[LLM] 调用失败已达最大重试次数: {e}")
                raise

    return ""  # unreachable


def generate_ai_nurse_log(
    data: PatientMonitoringData,
    stream: bool = False,
    use_cache: bool = True,
    provider: Optional[str] = None,
    model: Optional[str] = None,
    api_key: Optional[str] = None,
) -> str:
    """生成 AI 护士日志。

    Args:
        data: 患者监护数据
        stream: 是否使用流式输出
        use_cache: 是否使用 prompt 缓存
        provider: LLM provider（anthropic/openai），默认从环境变量读取
        model: 模型名称，默认从环境变量读取
        api_key: API 密钥，默认从环境变量读取
        cache_key_suffix: 额外的缓存键后缀

    Returns:
        AI 护士日志文本
    """
    # 读取配置
    if provider is None:
        provider = os.getenv("LLM_PROVIDER", "anthropic")
    if model is None:
        model = os.getenv("MODEL_NAME", "claude-sonnet-4-20250514")
    if api_key is None:
        api_key = os.getenv("ANTHROPIC_API_KEY", "")

    # 构建 prompt
    prompt = build_nursing_prompt(data)

    # 检查缓存
    cache_key = _compute_cache_key(
        data.patient_id, data.surgery_type, data.get_monitoring_hours()
    )
    if use_cache and cache_key in _PROMPT_CACHE:
        print(f"[LLM] 使用缓存的响应 (key={cache_key[:8]}...)")
        return _PROMPT_CACHE[cache_key]

    # 判断是否使用 mock 模式
    is_mock = not api_key or api_key == "your_api_key_here" or api_key.startswith("sk-mock")

    if is_mock:
        print("[LLM] 未检测到有效 API 密钥，使用模拟响应（mock mode）")
        result = _build_mock_response(data)
    else:
        result = _call_llm_with_retry(prompt, provider, model, api_key, stream)

    # 写入缓存
    if use_cache:
        _PROMPT_CACHE[cache_key] = result

    return result


def clear_cache() -> None:
    """清空 prompt 缓存。"""
    _PROMPT_CACHE.clear()
    print("[LLM] 缓存已清空")


def get_cache_size() -> int:
    """获取当前缓存条目数。"""
    return len(_PROMPT_CACHE)
