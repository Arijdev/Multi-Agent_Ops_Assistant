import { useEffect, useState } from 'react';

export default function Home() {
  const [alerts, setAlerts] = useState([]);

  useEffect(() => {
    fetch('http://localhost:5000/api/alerts')
      .then((r) => r.json())
      .then((d) => setAlerts(d.alerts || []))
      .catch(() => setAlerts([]));
  }, []);

  return (
    <div style={{ padding: 20, fontFamily: 'Arial, sans-serif' }}>
      <h1>NewAgent Dashboard</h1>
      <h2>Alerts</h2>
      {alerts.length === 0 ? (
        <p>No alerts yet.</p>
      ) : (
        <ul>
          {alerts.map((a) => (
            <li key={a.id} style={{ marginBottom: 12 }}>
              <strong>{a.title || 'Alert'}</strong>
              <div>{a.summary || a.message}</div>
              <small>source: {a.source || 'agent'}</small>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
