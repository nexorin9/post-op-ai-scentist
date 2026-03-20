# Post-Op AI Scentist — AI Early Warning System for Postoperative Complications

Using LLM to read postoperative monitoring data (vital signs, laboratory results, nursing records), generate "AI Nurse First-Person Observation Logs," identify complication risk signals, and output early warning reports to help hospitals detect postoperative complications in advance.

## Features

- **AI Nurse Log Generation**: Automatically generate first-person observation logs based on postoperative monitoring data
- **Risk Scoring Engine**: Dual scoring based on rules and AI, calculating a comprehensive risk score (0-100)
- **Four-Level Early Warning System**: Green (normal) → Yellow (attention) → Orange (warning) → Red (critical)
- **Warning Lead Time Estimation**: Calculate how many hours in advance the warning was issued relative to actual complication occurrence
- **Markdown Report Generation**: Generate structured readable reports with colorful console output

## Tech Stack

- Python 3.10+
- pandas (data processing)
- Pydantic (data validation)
- Anthropic API / OpenAI API (LLM integration)
- python-dotenv (environment variable management)

## Project Structure

```
post-op-ai-scentist/
├── src/                    # Source code
│   ├── __init__.py
│   ├── models.py           # Data models
│   ├── llm_engine.py        # LLM integration
│   ├── risk_scorer.py       # Risk scoring engine
│   ├── report_generator.py  # Report generator
│   └── cli.py               # CLI entry point
├── data/
│   └── samples/            # Sample data
├── tests/                  # Unit tests
├── buymeacoffee.png         # Donation image
├── requirements.txt         # Dependencies
├── .env.example             # Environment variable example
├── .gitignore
├── LICENSE
└── README.md
```

## Quick Start

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Configure Environment Variables

Copy `.env.example` to `.env` and fill in your API Key:

```bash
cp .env.example .env
```

Edit `.env`:

```
ANTHROPIC_API_KEY=your_api_key_here
MODEL_NAME=claude-sonnet-4-6
INPUT_DIR=data/samples
OUTPUT_DIR=data/output
```

### Run Demo

```bash
# Generate log using AI (requires API Key)
python -m src.cli --input data/samples/normal_recovery_case.jsonl --verbose

# Use rule-only engine (no API Key required)
python -m src.cli --input data/samples/complication_case_1.jsonl --rule-only --verbose
```

### Run Tests

```bash
pytest tests/ -v
```

## Usage

### Input Data Format

The system accepts postoperative monitoring data in JSON Lines format:

```json
{
  "patient_id": "P001",
  "surgery_type": "Laparoscopic cholecystectomy",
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
      "content": "Patient recovering well after surgery, vital signs stable"
    }
  ]
}
```

### Output Report Example

The system generates a Markdown report containing:

- Report summary (risk score, warning level, warning lead time)
- ASCII risk dashboard
- AI nurse first-person observation log
- Risk signal details
- Recommended actions

## License

MIT License
