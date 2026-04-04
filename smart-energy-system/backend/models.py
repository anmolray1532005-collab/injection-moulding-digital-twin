from datetime import datetime
from typing import List
from pydantic import BaseModel

class ProcessData(BaseModel):
    process_id: int
    power: float

class MachineData(BaseModel):
    processes: List[ProcessData] = []
    total_power: float = 0.0
    time_taken: float = 0.0
    temperature: float = 25.0
    cooling_temp: float = 20.0
    cycle_type: str = "Idle"
    clamping_force: float = 0.0
    timestamp: datetime = None

class ProcessedMachineData(BaseModel):
    total_power: float
    cooling_efficiency: float
    temperature: float
    cooling_temp: float
    cycle_type: str
    clamping_force: float
    time_taken: float
    alerts: List[str]
    status: str
    optimized_power_suggestion: float = None
    ml_anomaly_detected: bool = False
