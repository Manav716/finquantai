import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import Sidebar from './components/Sidebar';
import Dashboard from './pages/Dashboard';
import Chat from './pages/Chat';
import Alerts from './pages/Alerts';

const App: React.FC = () => {
  return (
    <Router>
      <div style={{ display: 'flex', background: '#0f0f1a', minHeight: '100vh' }}>
        <Sidebar />
        <div style={{ marginLeft: '220px', flex: 1 }}>
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/chat" element={<Chat />} />
            <Route path="/alerts" element={<Alerts />} />
          </Routes>
        </div>
      </div>
    </Router>
  );
};

export default App;
