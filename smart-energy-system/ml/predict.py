import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import LinearRegression
import warnings

# Suppress warnings from scikit-learn for clean output
warnings.filterwarnings('ignore')

class SmartEnergyMLPredictor:
    """
    Machine learning model for the industrial digital twin system.
    Provides anomaly detection (Isolation Forest) and power optimization (Linear Regression).
    """
    def __init__(self):
        # Isolation Forest for Unsupervised Anomaly Detection
        # contamination sets the expected proportion of outliers (e.g., 5%)
        self.anomaly_detector = IsolationForest(contamination=0.05, random_state=42)
        
        # Linear Regression for Optimized Power Suggestion
        self.power_optimizer = LinearRegression()
        
        self.is_trained = False

    def _extract_features(self, data):
        """
        Helper method to extract numerical features from MachineData.
        """
        # Determine total power context (support raw dict or Pydantic model)
        if hasattr(data, "total_power"):
            total_power = data.total_power
        else:
            total_power = sum(p.power for p in data.processes) if hasattr(data, "processes") else data.get("total_power", 0)
            
        temp = getattr(data, "temperature", data.get("temperature", 0)) if isinstance(data, dict) else data.temperature
        cooling_temp = getattr(data, "cooling_temp", data.get("cooling_temp", 0)) if isinstance(data, dict) else data.cooling_temp
        force = getattr(data, "clamping_force", data.get("clamping_force", 0)) if isinstance(data, dict) else data.clamping_force
        time_taken = getattr(data, "time_taken", data.get("time_taken", 0)) if isinstance(data, dict) else data.time_taken
        
        return [temp, cooling_temp, force, time_taken], total_power

    def train(self, historical_data):
        """
        Trains the models using historical MachineData.
        
        Args:
            historical_data: List of MachineData objects or dictionaries.
        """
        if not historical_data or len(historical_data) < 5:
            # Need minimum data to properly fit models
            return False
            
        X = []
        y_power = []
        
        for data in historical_data:
            features, total_power = self._extract_features(data)
            X.append(features)
            
            # Simple Mock Target: Suggest a slight optimization based on a historical heuristic 
            # In a real use case, y_power would be historically proven optimal energy values
            optimal_power_target = total_power * 0.92 
            y_power.append(optimal_power_target)
            
        X = np.array(X)
        y_power = np.array(y_power)
        
        # Fit models
        self.anomaly_detector.fit(X)
        self.power_optimizer.fit(X, y_power)
        
        self.is_trained = True
        return True

    def predict(self, current_data):
        """
        Takes current MachineData and returns optimization and anomaly predictions.
        
        Args:
            current_data: MachineData instance.
            
        Returns:
            dict containing optimized power suggestion and ML anomaly flag.
        """
        features, total_power = self._extract_features(current_data)
        X_current = np.array([features])
        
        if not self.is_trained:
            # Fallback heuristic logic before model receives training data
            optimized_power = float(total_power * 0.95)
            is_anomaly = bool(features[0] > 200 or total_power > 60) # High Temp or Power 
        else:
            # Isolation Forest anomaly prediction (-1 is anomaly, 1 is normal)
            anomaly_pred = self.anomaly_detector.predict(X_current)[0]
            is_anomaly = bool(anomaly_pred == -1)
            
            # Suggest optimized total power 
            optimized_power = float(self.power_optimizer.predict(X_current)[0])
            
        return {
            "optimized_power_suggestion": max(0.0, round(optimized_power, 2)),
            "ml_anomaly_detected": is_anomaly
        }
