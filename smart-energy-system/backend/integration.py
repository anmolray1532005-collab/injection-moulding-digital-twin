from datetime import datetime
import sys
import os

from models import MachineData, ProcessedMachineData

# Ensure the ml package is accessible from the backend directory
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
try:
    from ml.predict import SmartEnergyMLPredictor
    ml_engine = SmartEnergyMLPredictor()
except ImportError:
    print("Warning: scikit-learn not installed. ML features disabled.")
    ml_engine = None

def process_machine_data(data: MachineData) -> ProcessedMachineData:
    """
    Core Business Logic layer. Converts raw physics payload (MachineData) into 
    ProcessedMachineData by calculating algorithmic thresholds and fusing it
    against the live Isolation Forest ML model logic.
    """
    alerts = []
    
    # ML PREDICTIONS
    optimized_power = None
    is_ml_anomaly = False
    if ml_engine:
        try:
            ml_results = ml_engine.predict(data)
            optimized_power = ml_results.get("optimized_power_suggestion")
            is_ml_anomaly = ml_results.get("ml_anomaly_detected")
            if is_ml_anomaly:
               alerts.append("ML Engine: Complex Anomaly Profile Detected")
        except Exception as e:
            print(f"ML Engine Error: {e}")

    # CALCULATIONS
    total_power = sum(p.power for p in data.processes)
    cooling_efficiency = data.temperature - data.cooling_temp
    
    # HARD-THRESHOLD ANOMALY DETECTION
    if data.temperature > 200:
        alerts.append("Overheating detected")
        
    if cooling_efficiency < 20:
        alerts.append("Cooling system inefficient")
        
    if total_power >= 40:
        alerts.append("Power overload detected")
        
    if data.clamping_force > 800:
        alerts.append("Excessive clamping force - mechanical stress risk")
        
    # OVERALL STATUS DETERMINATION
    if len(alerts) > 1:
        status = "Critical"
    elif len(alerts) == 1:
        status = "Warning"
    else:
        status = "Normal"
        
    # LOGGING
    if alerts:
        timestamp_str = datetime.now().isoformat()
        print(f"[{timestamp_str}] ANOMALIES DETECTED: {', '.join(alerts)}")
        
    return ProcessedMachineData(
        total_power=total_power,
        cooling_efficiency=cooling_efficiency,
        temperature=data.temperature,
        cooling_temp=data.cooling_temp,
        cycle_type=data.cycle_type,
        clamping_force=data.clamping_force,
        time_taken=data.time_taken,
        alerts=alerts,
        status=status,
        optimized_power_suggestion=optimized_power,
        ml_anomaly_detected=is_ml_anomaly
    )
