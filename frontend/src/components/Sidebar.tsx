import React from 'react';
import { useNavigate, useLocation } from 'react-router-dom';

const Sidebar: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();

  const navItems = [
    { path: '/', label: 'Dashboard', icon: '📊' },
    { path: '/chat', label: 'Chat', icon: '💬' },
    { path: '/alerts', label: 'Alerts', icon: '🚨' },
  ];

  return (
    <div style={{
      width: '220px',
      minHeight: '100vh',
      background: '#1a1a2e',
      color: 'white',
      display: 'flex',
      flexDirection: 'column',
      padding: '20px 0',
      position: 'fixed',
      left: 0,
      top: 0
    }}>
      <div style={{ padding: '0 20px 30px', borderBottom: '1px solid #333' }}>
        <h1 style={{ fontSize: '20px', fontWeight: 'bold', color: '#4fc3f7' }}>
          FinQuantAI
        </h1>
        <p style={{ fontSize: '11px', color: '#888', marginTop: '4px' }}>
          Financial Intelligence
        </p>
      </div>

      <nav style={{ marginTop: '20px', flex: 1 }}>
        {navItems.map((item) => (
          <div
            key={item.path}
            onClick={() => navigate(item.path)}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '12px',
              padding: '14px 20px',
              cursor: 'pointer',
              background: location.pathname === item.path ? '#16213e' : 'transparent',
              borderLeft: location.pathname === item.path ? '3px solid #4fc3f7' : '3px solid transparent',
              color: location.pathname === item.path ? '#4fc3f7' : '#aaa',
              fontSize: '14px',
              transition: 'all 0.2s'
            }}
          >
            <span style={{ fontSize: '18px' }}>{item.icon}</span>
            {item.label}
          </div>
        ))}
      </nav>

      <div style={{ padding: '20px', borderTop: '1px solid #333', fontSize: '11px', color: '#555' }}>
        v1.0.0 — Production
      </div>
    </div>
  );
};

export default Sidebar;
