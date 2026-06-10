import React, { useState, useEffect } from 'react';
import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer, Legend } from 'recharts';
import config from '../config/api';

const TICKERS = ['AAPL', 'JPM', 'XOM', 'JNJ', 'SPY'];
const PIE_COLORS = ['#4fc3f7', '#81c784', '#ffb74d', '#f06292', '#ce93d8'];

const PORTFOLIO_WEIGHTS = [
  { name: 'AAPL', value: 30 },
  { name: 'JPM', value: 20 },
  { name: 'XOM', value: 15 },
  { name: 'JNJ', value: 20 },
  { name: 'SPY', value: 15 },
];

const Dashboard: React.FC = () => {
  const [signals, setSignals] = useState<any>({});
  const [varData, setVarData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const signalPromises = TICKERS.map(ticker =>
          fetch(`${config.BASE_URL}${config.ENDPOINTS.predictPrice(ticker)}`)
            .then(r => r.json())
            .then(data => ({ ticker, data }))
            .catch(() => ({ ticker, data: null }))
        );
        const results = await Promise.all(signalPromises);
        const signalMap: any = {};
        results.forEach(({ ticker, data }) => { signalMap[ticker] = data; });
        setSignals(signalMap);

        const varRes = await fetch(`${config.BASE_URL}${config.ENDPOINTS.portfolioVar}`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            holdings: { AAPL: 0.30, JPM: 0.20, XOM: 0.15, JNJ: 0.20, SPY: 0.15 },
            portfolio_value: 1000000,
            confidence: 0.95
          })
        });
        const varJson = await varRes.json();
        setVarData(varJson);
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  const getSignalColor = (signal: string) => {
    if (signal === 'BUY') return '#4caf50';
    if (signal === 'SELL') return '#f44336';
    return '#ff9800';
  };

  const metricCards = [
    { label: 'Portfolio Value', value: '$1,000,000', color: '#4fc3f7' },
    { label: 'Sharpe Ratio', value: varData ? varData.sharpe_ratio?.toFixed(2) : '...', color: '#81c784' },
    { label: 'VaR 95%', value: varData ? `$${Math.abs(varData.var_dollar).toLocaleString()}` : '...', color: '#f06292' },
    { label: 'Ann. Return', value: varData ? `${(varData.annualized_return * 100).toFixed(1)}%` : '...', color: '#ffb74d' },
  ];

  return (
    <div style={{ padding: '30px', background: '#0f0f1a', minHeight: '100vh', color: 'white' }}>
      <h2 style={{ fontSize: '24px', fontWeight: 'bold', marginBottom: '8px', color: '#4fc3f7' }}>
        Portfolio Dashboard
      </h2>
      <p style={{ color: '#888', marginBottom: '30px', fontSize: '13px' }}>
        Real-time market intelligence and risk analytics
      </p>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px', marginBottom: '30px' }}>
        {metricCards.map((card) => (
          <div key={card.label} style={{
            background: '#1a1a2e', borderRadius: '12px', padding: '20px',
            borderLeft: `4px solid ${card.color}`
          }}>
            <p style={{ color: '#888', fontSize: '12px', marginBottom: '8px' }}>{card.label}</p>
            <p style={{ fontSize: '24px', fontWeight: 'bold', color: card.color }}>{card.value}</p>
          </div>
        ))}
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px', marginBottom: '30px' }}>
        <div style={{ background: '#1a1a2e', borderRadius: '12px', padding: '20px' }}>
          <h3 style={{ fontSize: '16px', fontWeight: '600', marginBottom: '16px', color: '#ddd' }}>
            Portfolio Allocation
          </h3>
          <ResponsiveContainer width="100%" height={200}>
            <PieChart>
              <Pie data={PORTFOLIO_WEIGHTS} cx="50%" cy="50%" outerRadius={80}
                dataKey="value" label={({ name, value }) => `${name} ${value}%`}
                labelLine={false}>
                {PORTFOLIO_WEIGHTS.map((_, index) => (
                  <Cell key={index} fill={PIE_COLORS[index % PIE_COLORS.length]} />
                ))}
              </Pie>
              <Tooltip formatter={(value) => `${value}%`} />
            </PieChart>
          </ResponsiveContainer>
        </div>

        <div style={{ background: '#1a1a2e', borderRadius: '12px', padding: '20px' }}>
          <h3 style={{ fontSize: '16px', fontWeight: '600', marginBottom: '16px', color: '#ddd' }}>
            Risk Metrics
          </h3>
          {varData ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {[
                { label: 'VaR 95% (Daily)', value: `$${Math.abs(varData.var_dollar).toLocaleString()}`, color: '#f06292' },
                { label: 'CVaR 95% (Daily)', value: `$${Math.abs(varData.cvar_dollar).toLocaleString()}`, color: '#f44336' },
                { label: 'Sharpe Ratio', value: varData.sharpe_ratio?.toFixed(4), color: '#81c784' },
                { label: 'Annual Volatility', value: `${(varData.annualized_volatility * 100).toFixed(1)}%`, color: '#ffb74d' },
                { label: 'Annual Return', value: `${(varData.annualized_return * 100).toFixed(1)}%`, color: '#4fc3f7' },
              ].map((item) => (
                <div key={item.label} style={{
                  display: 'flex', justifyContent: 'space-between', alignItems: 'center',
                  padding: '10px 14px', background: '#0f0f1a', borderRadius: '8px'
                }}>
                  <span style={{ color: '#888', fontSize: '13px' }}>{item.label}</span>
                  <span style={{ color: item.color, fontWeight: 'bold', fontSize: '14px' }}>{item.value}</span>
                </div>
              ))}
            </div>
          ) : (
            <p style={{ color: '#888' }}>Loading risk metrics...</p>
          )}
        </div>
      </div>

      <div style={{ background: '#1a1a2e', borderRadius: '12px', padding: '20px' }}>
        <h3 style={{ fontSize: '16px', fontWeight: '600', marginBottom: '16px', color: '#ddd' }}>
          Market Signals
        </h3>
        {loading ? (
          <p style={{ color: '#888' }}>Loading signals...</p>
        ) : (
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: '12px' }}>
            {TICKERS.map((ticker) => {
              const data = signals[ticker];
              return (
                <div key={ticker} style={{
                  background: '#0f0f1a', borderRadius: '10px', padding: '16px',
                  border: `1px solid ${data ? getSignalColor(data.signal) + '44' : '#333'}`
                }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                    <span style={{ fontWeight: 'bold', fontSize: '16px' }}>{ticker}</span>
                    {data && (
                      <span style={{
                        background: getSignalColor(data.signal) + '22',
                        color: getSignalColor(data.signal),
                        padding: '3px 8px', borderRadius: '6px', fontSize: '11px', fontWeight: 'bold'
                      }}>
                        {data.signal}
                      </span>
                    )}
                  </div>
                  {data ? (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                        <span style={{ color: '#888', fontSize: '11px' }}>RSI</span>
                        <span style={{ color: '#ddd', fontSize: '11px' }}>{data.indicators?.rsi}</span>
                      </div>
                      <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                        <span style={{ color: '#888', fontSize: '11px' }}>MACD</span>
                        <span style={{ color: data.indicators?.macd > 0 ? '#4caf50' : '#f44336', fontSize: '11px' }}>
                          {data.indicators?.macd}
                        </span>
                      </div>
                      <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                        <span style={{ color: '#888', fontSize: '11px' }}>Confidence</span>
                        <span style={{ color: '#4fc3f7', fontSize: '11px' }}>
                          {(data.confidence * 100).toFixed(0)}%
                        </span>
                      </div>
                    </div>
                  ) : (
                    <p style={{ color: '#555', fontSize: '11px' }}>No data</p>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
};

export default Dashboard;
