import React, { useState } from 'react';
import config from '../config/api';

interface FraudResult {
  transaction_id: string;
  fraud_probability: number;
  is_flagged: boolean;
  risk_level: string;
  action: string;
  risk_factors: {
    amount_ratio: number;
    is_night_transaction: boolean;
    is_far_from_home: boolean;
    amount_anomaly: boolean;
  };
  timestamp: string;
}

const Alerts: React.FC = () => {
  const [form, setForm] = useState({
    amount: '5000',
    hour_of_day: '14',
    distance_from_home: '50',
    user_avg_amount: '2000'
  });
  const [result, setResult] = useState<FraudResult | null>(null);
  const [history, setHistory] = useState<FraudResult[]>([]);
  const [loading, setLoading] = useState(false);

  const getRiskColor = (level: string) => {
    if (level === 'HIGH') return '#f44336';
    if (level === 'MEDIUM') return '#ff9800';
    return '#4caf50';
  };

  const handleSubmit = async () => {
    setLoading(true);
    try {
      const res = await fetch(`${config.BASE_URL}${config.ENDPOINTS.predictFraud}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          transaction_id: `TXN_${Date.now()}`,
          user_id: 'USR_001',
          amount: parseFloat(form.amount),
          hour_of_day: parseInt(form.hour_of_day),
          day_of_week: new Date().getDay(),
          distance_from_home: parseFloat(form.distance_from_home),
          user_avg_amount: parseFloat(form.user_avg_amount),
          merchant_category: 'general'
        })
      });
      const data = await res.json();
      setResult(data);
      setHistory(prev => [data, ...prev].slice(0, 5));
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ padding: '30px', background: '#0f0f1a', minHeight: '100vh', color: 'white' }}>
      <h2 style={{ fontSize: '24px', fontWeight: 'bold', marginBottom: '8px', color: '#4fc3f7' }}>
        Fraud Detection
      </h2>
      <p style={{ color: '#888', marginBottom: '30px', fontSize: '13px' }}>
        Real-time transaction risk assessment
      </p>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '24px' }}>
        <div style={{ background: '#1a1a2e', borderRadius: '12px', padding: '24px' }}>
          <h3 style={{ fontSize: '16px', fontWeight: '600', marginBottom: '20px', color: '#ddd' }}>
            Transaction Checker
          </h3>

          {[
            { label: 'Amount ($)', key: 'amount', placeholder: '5000' },
            { label: 'Hour of Day (0-23)', key: 'hour_of_day', placeholder: '14' },
            { label: 'Distance from Home (km)', key: 'distance_from_home', placeholder: '50' },
            { label: 'User Average Amount ($)', key: 'user_avg_amount', placeholder: '2000' },
          ].map((field) => (
            <div key={field.key} style={{ marginBottom: '16px' }}>
              <label style={{ display: 'block', color: '#888', fontSize: '12px', marginBottom: '6px' }}>
                {field.label}
              </label>
              <input
                value={form[field.key as keyof typeof form]}
                onChange={e => setForm(prev => ({ ...prev, [field.key]: e.target.value }))}
                placeholder={field.placeholder}
                style={{
                  width: '100%', padding: '10px 14px', borderRadius: '8px',
                  background: '#0f0f1a', border: '1px solid #333',
                  color: 'white', fontSize: '14px', outline: 'none',
                  boxSizing: 'border-box'
                }}
              />
            </div>
          ))}

          <button
            onClick={handleSubmit}
            disabled={loading}
            style={{
              width: '100%', padding: '12px', borderRadius: '8px',
              background: loading ? '#333' : '#1565c0',
              color: 'white', border: 'none', cursor: 'pointer',
              fontSize: '14px', fontWeight: 'bold', marginTop: '8px'
            }}
          >
            {loading ? 'Analyzing...' : 'Check Transaction'}
          </button>
        </div>

        <div>
          {result && (
            <div style={{
              background: '#1a1a2e', borderRadius: '12px', padding: '24px',
              border: `2px solid ${getRiskColor(result.risk_level)}44`,
              marginBottom: '20px'
            }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
                <h3 style={{ fontSize: '16px', fontWeight: '600', color: '#ddd' }}>
                  Analysis Result
                </h3>
                <span style={{
                  padding: '6px 14px', borderRadius: '20px', fontSize: '13px', fontWeight: 'bold',
                  background: getRiskColor(result.risk_level) + '22',
                  color: getRiskColor(result.risk_level)
                }}>
                  {result.risk_level} RISK
                </span>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px', marginBottom: '16px' }}>
                <div style={{ background: '#0f0f1a', borderRadius: '8px', padding: '14px', textAlign: 'center' }}>
                  <p style={{ color: '#888', fontSize: '11px', marginBottom: '6px' }}>Fraud Probability</p>
                  <p style={{ fontSize: '28px', fontWeight: 'bold', color: getRiskColor(result.risk_level) }}>
                    {(result.fraud_probability * 100).toFixed(1)}%
                  </p>
                </div>
                <div style={{ background: '#0f0f1a', borderRadius: '8px', padding: '14px', textAlign: 'center' }}>
                  <p style={{ color: '#888', fontSize: '11px', marginBottom: '6px' }}>Action</p>
                  <p style={{ fontSize: '20px', fontWeight: 'bold', color: result.action === 'BLOCK' ? '#f44336' : '#4caf50' }}>
                    {result.action}
                  </p>
                </div>
              </div>

              <div style={{ background: '#0f0f1a', borderRadius: '8px', padding: '14px' }}>
                <p style={{ color: '#888', fontSize: '12px', marginBottom: '10px' }}>Risk Factors</p>
                {Object.entries(result.risk_factors).map(([key, value]) => (
                  <div key={key} style={{
                    display: 'flex', justifyContent: 'space-between',
                    padding: '6px 0', borderBottom: '1px solid #1a1a2e',
                    fontSize: '12px'
                  }}>
                    <span style={{ color: '#888' }}>{key.replace(/_/g, ' ')}</span>
                    <span style={{ color: value ? '#f44336' : '#4caf50', fontWeight: 'bold' }}>
                      {typeof value === 'boolean' ? (value ? 'YES' : 'NO') : value}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {history.length > 0 && (
            <div style={{ background: '#1a1a2e', borderRadius: '12px', padding: '20px' }}>
              <h3 style={{ fontSize: '14px', fontWeight: '600', marginBottom: '14px', color: '#ddd' }}>
                Recent Checks
              </h3>
              {history.map((item, i) => (
                <div key={i} style={{
                  display: 'flex', justifyContent: 'space-between', alignItems: 'center',
                  padding: '10px 0', borderBottom: i < history.length - 1 ? '1px solid #333' : 'none',
                  fontSize: '12px'
                }}>
                  <span style={{ color: '#888' }}>{item.transaction_id.slice(-8)}</span>
                  <span style={{ color: '#ddd' }}>{(item.fraud_probability * 100).toFixed(1)}%</span>
                  <span style={{
                    padding: '3px 8px', borderRadius: '4px', fontSize: '11px',
                    background: getRiskColor(item.risk_level) + '22',
                    color: getRiskColor(item.risk_level)
                  }}>
                    {item.risk_level}
                  </span>
                  <span style={{ color: item.action === 'BLOCK' ? '#f44336' : '#4caf50', fontWeight: 'bold' }}>
                    {item.action}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default Alerts;
