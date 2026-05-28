import { useState, useEffect } from 'react';
import { Activity, AlertTriangle, ShieldAlert, CheckCircle, Database } from 'lucide-react';
import ReactMarkdown from 'react-markdown';

function App() {
  const [logs, setLogs] = useState([]);
  const [incidents, setIncidents] = useState([]);
  const [loading, setLoading] = useState(true);

  const fetchData = async () => {
    try {
      const logsRes = await fetch('http://localhost:8000/api/logs?limit=50');
      const logsData = await logsRes.json();
      setLogs(logsData);

      const incidentsRes = await fetch('http://localhost:8000/api/incidents?limit=5');
      const incidentsData = await incidentsRes.json();
      setIncidents(incidentsData);
      
      setLoading(false);
    } catch (err) {
      console.error('Failed to fetch data', err);
    }
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 5000); // Poll every 5 seconds
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="app-container">
      <header className="header">
        <Activity color="#8b5cf6" size={40} style={{ marginRight: '16px' }} />
        <h1 className="header-title">Nexus Agentic Log Analyzer</h1>
      </header>

      <div className="grid-layout">
        {/* Left Column: Stats & Logs */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
          
          <div className="glass-panel" style={{ display: 'flex', gap: '40px' }}>
            <div className="stat-card">
              <span className="stat-value">{logs.length}</span>
              <span className="stat-label">Recent Logs</span>
            </div>
            <div className="stat-card">
              <span className="stat-value" style={{ color: '#ef4444' }}>{incidents.length}</span>
              <span className="stat-label">Active Incidents</span>
            </div>
          </div>

          <div className="glass-panel">
            <div style={{ display: 'flex', alignItems: 'center', marginBottom: '20px', gap: '8px' }}>
              <Database size={20} color="#94a3b8" />
              <h2 style={{ fontSize: '1.25rem', fontWeight: 600 }}>Live Log Stream</h2>
            </div>
            
            <div style={{ overflowX: 'auto' }}>
              <table className="log-table">
                <thead>
                  <tr>
                    <th>Time</th>
                    <th>Level</th>
                    <th>Service</th>
                    <th>Message</th>
                  </tr>
                </thead>
                <tbody>
                  {logs.map((log, i) => (
                    <tr key={i}>
                      <td style={{ color: '#94a3b8' }}>{log.timestamp.split('T')[1]?.substring(0,8) || log.timestamp}</td>
                      <td>
                        <span className={`badge badge-${log.level || 'INFO'}`}>
                          {log.level || 'INFO'}
                        </span>
                      </td>
                      <td style={{ fontWeight: 500 }}>{log.service}</td>
                      <td className="log-message">{log.message}</td>
                    </tr>
                  ))}
                  {logs.length === 0 && (
                    <tr><td colSpan="4" style={{ textAlign: 'center', color: '#94a3b8' }}>Waiting for logs...</td></tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>

        </div>

        {/* Right Column: AI Analysis */}
        <div className="glass-panel">
          <div style={{ display: 'flex', alignItems: 'center', marginBottom: '20px', gap: '8px' }}>
            <ShieldAlert size={24} color="#8b5cf6" />
            <h2 style={{ fontSize: '1.5rem', fontWeight: 600 }}>Agentic Reports</h2>
          </div>

          {loading ? (
            <div style={{ color: '#94a3b8', textAlign: 'center', padding: '40px' }}>Loading AI Insights...</div>
          ) : incidents.length === 0 ? (
            <div style={{ color: '#94a3b8', textAlign: 'center', padding: '40px', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '16px' }}>
              <CheckCircle size={48} color="#22c55e" />
              <p>System is healthy. No incidents detected.</p>
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
              {incidents.map((incident, i) => (
                <div key={i} className="incident-card">
                  <div className="incident-header">
                    <div>
                      <span className={`badge badge-${incident.overall_severity}`} style={{ fontSize: '0.85rem', padding: '6px 12px' }}>
                        {incident.overall_severity}
                      </span>
                      <span style={{ marginLeft: '12px', color: '#94a3b8', fontSize: '0.875rem' }}>
                        {new Date(incident.created_at).toLocaleString()}
                      </span>
                    </div>
                    <div style={{ color: '#94a3b8', fontSize: '0.875rem' }}>
                      {incident.total_incidents} errors
                    </div>
                  </div>
                  
                  <div className="markdown-body">
                    <ReactMarkdown>{incident.ai_analysis}</ReactMarkdown>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default App;
