import Dashboard from './components/Dashboard'
import { useWebSocket } from './hooks/useWebSocket'
import './index.css'

function App() {
  // Leverage the dedicated WebSocket service
  const { machineData, history, connectionStatus } = useWebSocket('ws://localhost:8000/ws');

  return (
    <div className="app-container">
      <header className="app-header">
        <div className="header-title">
          <h1>Industrial Control Center</h1>
          <div className="subtitle">Real-Time Machine Telemetry</div>
        </div>
        <div className={`status-badge ${connectionStatus.toLowerCase()}`}>
          <span className="dot"></span> {connectionStatus}
        </div>
      </header>
      
      <main className="app-main">
        {machineData ? (
          <Dashboard data={machineData} history={history} />
        ) : (
          <div className="loading-state">
            <div className="spinner"></div>
            <p>Awaiting Sensor Stream...</p>
          </div>
        )}
      </main>
    </div>
  )
}

export default App
