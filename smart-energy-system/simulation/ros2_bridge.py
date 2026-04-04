import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32, Float32MultiArray
import requests
from datetime import datetime

class GazeboFastAPIBridge(Node):
    """
    Subscribes to specific ROS2 Gazebo topics (Float32 variants) and bridges 
    data robustly to the FastAPI digital twin pipeline.
    """
    def __init__(self):
        super().__init__('gazebo_fastapi_bridge')
        
        self.backend_url = "http://localhost:8000/data"
        
        # 2. Store latest values from each topic securely
        self.latest_temp = 25.0
        self.latest_cooling = 20.0
        self.latest_force = 0.0
        self.latest_time = 0.0
        self.latest_power_array = []
        
        # 1. Subscribe to ROS2 topics (mapped explicitly to Float32)
        self.create_subscription(Float32, '/temperature', self.temp_cb, 10)
        self.create_subscription(Float32, '/cooling_temp', self.cooling_cb, 10)
        self.create_subscription(Float32, '/clamping_force', self.force_cb, 10)
        self.create_subscription(Float32, '/cycle_time', self.time_cb, 10)
        
        # Using Float32MultiArray to catch multiple processes
        self.create_subscription(Float32MultiArray, '/process_power', self.power_cb, 10)
        
        # 4. Stream timer to push to backend continuously at 1Hz (1 second)
        self.timer = self.create_timer(1.0, self.push_to_backend)
        
        self.get_logger().info("ROS2 to FastAPI Bridge started! Listening to topics...")

    # Individual Topic Callbacks (Safely extracting 'data' property)
    def temp_cb(self, msg):
        self.latest_temp = getattr(msg, 'data', 25.0)

    def cooling_cb(self, msg):
        self.latest_cooling = getattr(msg, 'data', 20.0)

    def force_cb(self, msg):
        self.latest_force = getattr(msg, 'data', 0.0)

    def time_cb(self, msg):
        self.latest_time = getattr(msg, 'data', 0.0)

    def power_cb(self, msg):
        if hasattr(msg, 'data'):
            self.latest_power_array = list(msg.data)

    def deduce_cycle_type(self, total_power):
        """Simplistic heuristic inference for Cycle Type based on load"""
        if total_power > 40:
            return "Injection"
        elif total_power > 10:
            return "Cooling"
        return "Idle"

    def push_to_backend(self):
        # 6. Handle missing data safely (fallback arrays if Gazebo isn't pushing yet)
        processes = []
        if self.latest_power_array:
            for idx, p_val in enumerate(self.latest_power_array):
                processes.append({"process_id": idx + 1, "power": float(p_val)})
        else:
            processes = [{"process_id": 1, "power": 0.0}]
            
        total_power = sum(p["power"] for p in processes)
        
        # 3. Combine into the strict Pydantic MachineData format
        payload = {
            "source": "simulation",  # Ensures smart conflict handling at FastAPI router
            "processes": processes,
            "total_power": total_power,
            "temperature": float(self.latest_temp),
            "cooling_temp": float(self.latest_cooling),
            "cycle_type": self.deduce_cycle_type(total_power),
            "clamping_force": float(self.latest_force),
            "time_taken": float(self.latest_time),
            "timestamp": datetime.now().isoformat()
        }
        
        try:
            # 5. Use requests library to execute network POST
            req = requests.post(self.backend_url, json=payload, timeout=0.5)
            
            if req.status_code == 200:
                self.get_logger().info(f"Stream OK | Temp: {self.latest_temp:.1f} | Force: {self.latest_force:.1f} | Pwr: {total_power:.1f}")
            else:
                self.get_logger().warn(f"Backend HTTP error: {req.status_code}")
                
        except requests.exceptions.ConnectionError:
             self.get_logger().error("Connection refused. Make sure uvicorn main:app --reload is running.")
        except Exception as e:
            self.get_logger().error(f"Failed to post to FastAPI: {e}")

def main(args=None):
    rclpy.init(args=args)
    node = GazeboFastAPIBridge()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info("Shutting down bridge...")
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()

if __name__ == '__main__':
    main()
