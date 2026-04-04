import React from 'react';
import { 
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer 
} from 'recharts';
import SimulationView from './SimulationView';

const Dashboard = ({ data, history }) => {
  if (!data) return null;

  const isRunning = data.cycle_type !== 'Idle';

  return (
    <div className="dashboard fade-in">
      
      {/* TIER 1 — SENSING EDGE */}
      <div className="tier-section">
        <div className="tier-label">TIER 1 — SENSING EDGE (HARDWARE / GAZEBO)</div>
        
        <div className="dashboard-grid top-metrics">
          <div className="card highlight-card">
            <div className="card-header">
              <h3>Active Power (P)</h3>
              <div className={`state-indicator ${isRunning ? 'running' : 'idle'}`}>
                {isRunning && <span className="pulse"></span>}
                {isRunning ? 'RUNNING' : 'IDLE'}
              </div>
            </div>
            <div className="value primary-value">
              {data.total_power?.toFixed(2)} <span className="unit">kW</span>
            </div>
            <div className="hint-text">Aggregated Process Load</div>
          </div>
          
          <div className="card">
            <h3>Cycle Status</h3>
            <div className="value">{data.cycle_type}</div>
            <div className="sub-value">{data.time_taken?.toFixed(2)}s elapsed</div>
          </div>
          
          <div className="card">
            <h3>Machine Core Temp</h3>
            <div className={`value ${data.temperature > 90 ? 'danger-text' : ''}`}>
              {data.temperature?.toFixed(1)} <span className="unit">°C</span>
            </div>
            <div className="hint-text">Cooling: {data.cooling_temp?.toFixed(1)}°C</div>
          </div>
          
          <div className="card">
            <h3>Clamping Force</h3>
            <div className={`value ${data.clamping_force > 800 ? 'danger-text' : ''}`}>
              {data.clamping_force?.toFixed(1)} <span className="unit">kN</span>
            </div>
            <div className="hint-text">Mechanical Strain Analysis</div>
          </div>
        </div>

        <div className="dashboard-grid bifurcated-row">
          <div className="card">
            <h3>Power Waveform — Real-Time Current (kW)</h3>
            <div className="chart-wrapper">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={history} margin={{ top: 5, right: 5, left: -25, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                  <XAxis dataKey="time" stroke="#64748B" fontSize={10} tickMargin={5} minTickGap={20} />
                  <YAxis stroke="#64748B" fontSize={10} domain={['auto', 'auto']} />
                  <Tooltip 
                    contentStyle={{ backgroundColor: '#ffffff', borderColor: '#e2e8f0', borderRadius: '4px' }}
                    itemStyle={{ color: '#0f172a', fontWeight: 600, fontFamily: 'monospace' }}
                  />
                  <Line type="monotone" dataKey="power" stroke="#3b82f6" strokeWidth={2} dot={false} isAnimationActive={true} animationDuration={300} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
          
          {/* Integrated Simulation Container (Replacing the IR array from mock image for higher utility) */}
          <SimulationView streamUrl="http://localhost:8080/stream?topic=/camera/image_raw" />
        </div>
      </div>

      {/* TIER 2 — DIGITAL TWIN SYNC */}
      <div className="tier-section">
        <div className="tier-label">TIER 2 — DIGITAL TWIN SYNC (PHYSICAL ↔ DESIGN SPECS)</div>
        <div className="dashboard-grid bifurcated-row">
          
          <div className="card">
            <h3>Design Spec Vs. Actual Parameters</h3>
            <div className="spec-grid">
              <div className="spec-row">
                <span className="spec-label">Clamping Target</span>
                <div>
                  <span className="spec-val">&le; 800 kN</span>
                  <span className={`spec-status ${data.clamping_force > 800 ? 'fail' : 'ok'}`}>
                    {data.clamping_force > 800 ? 'EXCEEDED' : 'OK'}
                  </span>
                </div>
              </div>
              
              <div className="spec-row">
                <span className="spec-label">Cooling Delta Req</span>
                <div>
                  <span className="spec-val">&ge; 20 °C</span>
                  <span className={`spec-status ${data.cooling_efficiency < 20 ? 'fail' : 'ok'}`}>
                    {data.cooling_efficiency < 20 ? 'INEFFICIENT' : 'OK'}
                  </span>
                </div>
              </div>
              
              <div className="spec-row">
                <span className="spec-label">Core Limit</span>
                <div>
                  <span className="spec-val">&le; 200 °C</span>
                  <span className={`spec-status ${data.temperature > 200 ? 'fail' : 'ok'}`}>
                    {data.temperature > 200 ? 'CRITICAL' : 'OK'}
                  </span>
                </div>
              </div>

              <div className="spec-row">
                <span className="spec-label">ML Output State</span>
                <div>
                  <span className="spec-val">IsolationForest</span>
                  <span className={`spec-status ${data.ml_anomaly_detected ? 'fail' : 'ok'}`}>
                    {data.ml_anomaly_detected ? 'ANOMALY' : 'SYNC'}
                  </span>
                </div>
              </div>
            </div>
          </div>

          <div className="card">
            <h3>Energy Optimization — Technical Insights</h3>
            <ul className="alerts-list">
              {(!data.alerts || data.alerts.length === 0) && data.temperature <= 90 && data.clamping_force <= 800 ? (
                <li className="alert-item normal">
                  <span className="icon">✓</span>
                  Twin state operating nominally. No software overrides recommended.
                </li>
              ) : (
                <>
                  {data.alerts && data.alerts.map((alert, idx) => (
                    <li key={`be-${idx}`} className="alert-item critical">
                      <span className="icon">!</span>
                      {alert.toUpperCase()}
                    </li>
                  ))}
                  {data.temperature > 90 && data.temperature <= 200 && (
                    <li className="alert-item warning">
                      <span className="icon">!</span>
                      Thermal limits nearing capacity boundaries. Check cooling fluids.
                    </li>
                  )}
                  {data.clamping_force > 700 && data.clamping_force <= 800 && (
                    <li className="alert-item warning">
                      <span className="icon">!</span>
                      Stresses climbing towards mechanical tolerance limitations.
                    </li>
                  )}
                </>
              )}
            </ul>
          </div>
          
        </div>
      </div>

      {/* TIER 3 — LEAN OUTPUT & EVENT LOG */}
      <div className="tier-section">
        <div className="tier-label">TIER 3 — LEAN OUTPUT & MACHINE LOAD DISTRIBUTION</div>
        <div className="card">
          <h3>Local Machine Thread Power Distribution</h3>
          <div className="process-list">
            {data.processes && data.processes.map((p, idx) => (
              <div key={idx} className="process-item">
                <div className="process-info">
                  <span className="process-id">Thread / Process {p.process_id}</span>
                  <span className="process-power">{p.power?.toFixed(2)} kW</span>
                </div>
                <div className="power-bar-bg">
                  <div 
                    className="power-bar-fill" 
                    style={{ 
                      width: `${Math.min((p.power / 30) * 100, 100)}%`,
                      backgroundColor: p.power > 25 ? '#d97706' : '#10b981'
                    }}
                  ></div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

    </div>
  );
};

export default Dashboard;
