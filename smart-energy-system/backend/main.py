import asyncio
import json
from datetime import datetime
from contextlib import asynccontextmanager
from typing import List, Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.encoders import jsonable_encoder

from models import MachineData, ProcessedMachineData

from integration import process_machine_data

# Live sensor tracking structures for Data Fusion
gazebo_raw: dict = {}
esp32_raw: dict = {}
esp32_last_timestamp: Optional[datetime] = None
latest_data: Optional[ProcessedMachineData] = None

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: str):
        # Create a copy of the list to safely iterate over it
        for connection in list(self.active_connections):
            try:
                await connection.send_text(message)
            except Exception:
                # Handle gracefully if the client drops connection unexpectedly
                pass

manager = ConnectionManager()

app = FastAPI()

# Enable CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins, adjust in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/data")
async def receive_data(payload: dict):
    """
    Receives raw REST payload dicts, identifies source routing, performs
    Live Data Fusion prioritising real sensors over simulated loops, 
    validates through Pydantic to ensure memory safety, and instantly 
    broadcasts to all active WebSockets with zero delay.
    """
    global gazebo_raw, esp32_raw, esp32_last_timestamp, latest_data
    
    # 1. Identify source
    source = payload.pop("source", "simulation")
    
    # 2. Update tracking state
    if source == "esp32":
        esp32_raw = payload
        esp32_last_timestamp = datetime.now()
    else:
        gazebo_raw = payload
        
    # 3. Fuse data with hardware priority
    merged_dict = gazebo_raw.copy()
    
    # Standard ESP timeout threshold
    is_esp32_active = esp32_last_timestamp and (datetime.now() - esp32_last_timestamp).total_seconds() < 5.0
    if is_esp32_active:
        merged_dict.update(esp32_raw)
        
    # 4. Strict Validation & Instant Processing
    try:
        # Fallback dynamic properties
        if "processes" not in merged_dict:
            merged_dict["processes"] = [{"process_id": 1, "power": merged_dict.get("total_power", 0.0)}]
        if "timestamp" not in merged_dict:
            merged_dict["timestamp"] = datetime.now().isoformat()
            
        machine_entry_data = MachineData(**merged_dict)
        latest_data = process_machine_data(machine_entry_data)
        
        # 5. Guaranteed Real-Time Zero-Delay Broadcast
        data_json = json.dumps(jsonable_encoder(latest_data))
        await manager.broadcast(data_json)
        
    except Exception as e:
        print(f"Data Fusion Error. Dropping invalid partial packet: {e}")
        return {"status": "error", "message": "Failed to fuse incoming subset to valid MachineData class."}

    return {"status": "success", "message": f"Data routed and fused. (Source tracking: {source})"}

@app.get("/data")
async def get_latest_data():
    """Returns the latest ProcessedMachineData received."""
    if latest_data:
        return latest_data
    return {"message": "No data available yet"}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time updates."""
    await manager.connect(websocket)
    try:
        while True:
            # Keep connection alive; wait for messages from the clients if necessary
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
