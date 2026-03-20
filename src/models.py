"""Data models for Post-Op AI Scentist."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class AlertLevel(str, Enum):
    """Risk alert levels."""

    GREEN = "green"
    YELLOW = "yellow"
    ORANGE = "orange"
    RED = "red"


class SignalType(str, Enum):
    """Types of risk signals."""

    HYPOXIA = "低氧"
    HYPERTENSION = "血压升高"
    TACHYCARDIA = "心率加快"
    FEVER = "发热"
    OLIGURIA = "少尿"
    ANURIA = "无尿"
    DRAIN_INCREASE = "引流量增多"
    DRAIN_BLOOD = "引流液血性"
    ECG_CHANGE = "心电图异常"
    CHEST_PAIN = "胸痛"
    OTHER = "其他异常"


@dataclass
class VitalSigns:
    """Vital signs data."""

    heart_rate: int  # 心率 (bpm)
    sbp: int  # 收缩压 (mmHg)
    dbp: int  # 舒张压 (mmHg)
    spo2: int  # 血氧饱和度 (%)
    temperature: float  # 体温 (°C)
    urine_output: int  # 尿量 (ml/h)
    drain_output: int = 0  # 引流量 (ml/h)

    @classmethod
    def from_dict(cls, data: dict) -> VitalSigns:
        """Create VitalSigns from dictionary."""
        return cls(
            heart_rate=int(data["heart_rate"]),
            sbp=int(data["sbp"]),
            dbp=int(data["dbp"]),
            spo2=int(data["spo2"]),
            temperature=float(data["temperature"]),
            urine_output=int(data["urine_output"]),
            drain_output=int(data.get("drain_output", 0)),
        )

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "heart_rate": self.heart_rate,
            "sbp": self.sbp,
            "dbp": self.dbp,
            "spo2": self.spo2,
            "temperature": self.temperature,
            "urine_output": self.urine_output,
            "drain_output": self.drain_output,
        }


@dataclass
class NursingRecord:
    """Nursing record entry."""

    time: datetime
    record_type: str = "note"  # 记录类型
    content: str = ""  # 文本内容

    @classmethod
    def from_dict(cls, data: dict) -> NursingRecord:
        """Create NursingRecord from dictionary."""
        return cls(
            time=datetime.fromisoformat(data["time"]),
            record_type=data.get("record_type", "note"),
            content=data.get("content", data.get("nursing_note", "")),
        )

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "time": self.time.isoformat(),
            "record_type": self.record_type,
            "content": self.content,
        }


@dataclass
class MonitoringDataPoint:
    """Single monitoring data point with vital signs and nursing note."""

    time: datetime
    vital_signs: VitalSigns
    nursing_note: str = ""

    @classmethod
    def from_dict(cls, data: dict) -> MonitoringDataPoint:
        """Create MonitoringDataPoint from dictionary."""
        return cls(
            time=datetime.fromisoformat(data["time"]),
            vital_signs=VitalSigns.from_dict(data["vital_signs"]),
            nursing_note=data.get("nursing_note", ""),
        )

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "time": self.time.isoformat(),
            "vital_signs": self.vital_signs.to_dict(),
            "nursing_note": self.nursing_note,
        }


@dataclass
class ActualComplication:
    """Actual complication that occurred."""

    type: str  # 并发症类型
    onset_time: datetime  # 发生时间
    severity: str  # 严重程度：轻度/中度/重度
    note: str = ""  # 备注

    @classmethod
    def from_dict(cls, data: dict) -> ActualComplication:
        """Create ActualComplication from dictionary."""
        return cls(
            type=data["type"],
            onset_time=datetime.fromisoformat(data["onset_time"]),
            severity=data.get("severity", "未知"),
            note=data.get("note", ""),
        )

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "type": self.type,
            "onset_time": self.onset_time.isoformat(),
            "severity": self.severity,
            "note": self.note,
        }


@dataclass
class PatientMonitoringData:
    """Complete patient monitoring data for post-op period."""

    patient_id: str
    surgery_type: str
    surgery_time: datetime
    monitoring_data: list[MonitoringDataPoint] = field(default_factory=list)
    nursing_records: list[NursingRecord] = field(default_factory=list)
    actual_complication: Optional[ActualComplication] = None

    @classmethod
    def from_dict(cls, data: dict) -> PatientMonitoringData:
        """Create PatientMonitoringData from dictionary."""
        monitoring_points = [
            MonitoringDataPoint.from_dict(m) for m in data.get("monitoring_data", [])
        ]

        # Build nursing records from monitoring data points
        nursing_records = [
            NursingRecord(time=p.time, content=p.nursing_note)
            for p in monitoring_points
            if p.nursing_note
        ]

        actual_complication = None
        if data.get("actual_complication"):
            actual_complication = ActualComplication.from_dict(data["actual_complication"])

        return cls(
            patient_id=data["patient_id"],
            surgery_type=data["surgery_type"],
            surgery_time=datetime.fromisoformat(data["surgery_time"]),
            monitoring_data=monitoring_points,
            nursing_records=nursing_records,
            actual_complication=actual_complication,
        )

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "patient_id": self.patient_id,
            "surgery_type": self.surgery_type,
            "surgery_time": self.surgery_time.isoformat(),
            "monitoring_data": [m.to_dict() for m in self.monitoring_data],
            "nursing_records": [n.to_dict() for n in self.nursing_records],
            "actual_complication": self.actual_complication.to_dict() if self.actual_complication else None,
        }

    def get_first_monitoring_time(self) -> Optional[datetime]:
        """Get the time of first monitoring data point."""
        if self.monitoring_data:
            return self.monitoring_data[0].time
        return None

    def get_last_monitoring_time(self) -> Optional[datetime]:
        """Get the time of last monitoring data point."""
        if self.monitoring_data:
            return self.monitoring_data[-1].time
        return None

    def get_monitoring_hours(self) -> float:
        """Get total monitoring duration in hours."""
        first = self.get_first_monitoring_time()
        last = self.get_last_monitoring_time()
        if first and last:
            return (last - first).total_seconds() / 3600
        return 0.0


@dataclass
class RiskAlert:
    """Individual risk alert."""

    alert_level: AlertLevel  # 预警等级
    signal_type: SignalType  # 信号类型
    description: str  # 描述
    recommended_action: str = ""  # 建议措施
    confidence: float = 0.5  # 置信度 0-1

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "alert_level": self.alert_level.value,
            "signal_type": self.signal_type.value,
            "description": self.description,
            "recommended_action": self.recommended_action,
            "confidence": self.confidence,
        }


@dataclass
class PostOpReport:
    """Final post-operative AI nurse report."""

    patient_id: str
    ai_nurse_log: str  # AI护士第一人称观察日志
    risk_score: int = 0  # 风险评分 0-100
    alert_level: AlertLevel = AlertLevel.GREEN
    alerts: list[RiskAlert] = field(default_factory=list)
    warning_advance_hours: float = 0.0  # 预警提前小时数
    surgery_type: str = ""
    monitoring_hours: float = 0.0

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "patient_id": self.patient_id,
            "surgery_type": self.surgery_type,
            "monitoring_hours": self.monitoring_hours,
            "ai_nurse_log": self.ai_nurse_log,
            "risk_score": self.risk_score,
            "alert_level": self.alert_level.value,
            "alerts": [a.to_dict() for a in self.alerts],
            "warning_advance_hours": self.warning_advance_hours,
        }


def load_patient_data(file_path: str) -> PatientMonitoringData:
    """Load patient monitoring data from JSON or JSON Lines file.

    Args:
        file_path: Path to the data file (.json or .jsonl)

    Returns:
        PatientMonitoringData object

    Raises:
        ValueError: If file format is invalid
    """
    import json

    with open(file_path, "r", encoding="utf-8") as f:
        if file_path.endswith(".jsonl"):
            line = f.readline().strip()
            if not line:
                raise ValueError("Empty JSONL file")
            data = json.loads(line)
        else:
            data = json.load(f)

    return PatientMonitoringData.from_dict(data)
