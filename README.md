# Post-Op AI Scentist — 术后并发症AI早期预警系统

用 LLM 阅读术后监护数据（生命体征、实验室结果、护理记录），生成「AI 护士第一人称观察日志」，识别并发症风险信号并输出预警报告，帮助医院提前发现术后并发症。

## 功能列表

- **AI 护士日志生成**：基于术后监护数据，自动生成第一人称观察日志
- **风险评分引擎**：基于规则和 AI 双重评分，计算综合风险评分（0-100）
- **四级预警系统**：绿色（正常）→ 黄色（关注）→ 橙色（警告）→ 红色（危急）
- **预警提前量估算**：计算预警比实际并发症发生提前的小时数
- **Markdown 报告生成**：生成结构化的可读报告，支持控制台彩色输出

## 技术栈

- Python 3.10+
- pandas（数据处理）
- Pydantic（数据验证）
- Anthropic API / OpenAI API（LLM 集成）
- python-dotenv（环境变量管理）

## 项目结构

```
post-op-ai-scentist/
├── src/                    # 源代码
│   ├── __init__.py
│   ├── models.py           # 数据模型
│   ├── llm_engine.py        # LLM 集成
│   ├── risk_scorer.py       # 风险评分引擎
│   ├── report_generator.py  # 报告生成器
│   └── cli.py               # 命令行入口
├── data/
│   └── samples/            # 示例数据
├── tests/                  # 单元测试
├── buymeacoffee.png         # 打赏图片
├── requirements.txt         # 依赖
├── .env.example             # 环境变量示例
├── .gitignore
├── LICENSE
└── README.md
```

## 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 配置环境变量

复制 `.env.example` 为 `.env`，填入您的 API Key：

```bash
cp .env.example .env
```

编辑 `.env`：

```
ANTHROPIC_API_KEY=your_api_key_here
MODEL_NAME=claude-sonnet-4-6
INPUT_DIR=data/samples
OUTPUT_DIR=data/output
```

### 运行 Demo

```bash
# 使用 AI 生成日志（需要 API Key）
python -m src.cli --input data/samples/normal_recovery_case.jsonl --verbose

# 使用纯规则引擎（无需 API Key）
python -m src.cli --input data/samples/complication_case_1.jsonl --rule-only --verbose
```

### 运行测试

```bash
pytest tests/ -v
```

## 使用说明

### 输入数据格式

系统接受 JSON Lines 格式的术后监护数据：

```json
{
  "patient_id": "P001",
  "surgery_type": "腹腔镜胆囊切除术",
  "surgery_time": "2024-01-15T08:00:00",
  "monitoring_data": [
    {
      "timestamp": "2024-01-15T14:00:00",
      "vital_signs": {
        "heart_rate": 72,
        "bp_sbp": 120,
        "bp_dbp": 80,
        "spo2": 98,
        "temperature": 36.8,
        "urine_output": 80
      }
    }
  ],
  "nursing_records": [
    {
      "timestamp": "2024-01-15T14:30:00",
      "record_type": "routine",
      "content": "患者术后恢复良好，生命体征平稳"
    }
  ]
}
```

### 输出报告示例

系统会生成包含以下内容的 Markdown 报告：

- 报告摘要（风险评分、预警等级、预警提前量）
- ASCII 风险仪表盘
- AI 护士第一人称观察日志
- 风险信号详解
- 建议措施

## License

MIT License

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
