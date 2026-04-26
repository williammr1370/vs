// frontend/src/App.js
import React, { useState } from 'react';
import ChannelAnalytics from './components/ChannelAnalytics';
import TrendingChart from './components/TrendingChart';
import './App.css';

function App() {
  const [activeView, setActiveView] = useState('analytics');

  return (
    <div className="App">
      <header className="App-header">
        <h1>VS metrics</h1>
        
        <nav className="main-nav">
          <button 
            className={activeView === 'analytics' ? 'active' : ''}
            onClick={() => setActiveView('analytics')}
          >
            📺 Análisis de Canales
          </button>
          <button 
            className={activeView === 'trending' ? 'active' : ''}
            onClick={() => setActiveView('trending')}
          >
            📈 Tendencias YouTube
          </button>
        </nav>

        <div className="view-container">
          {activeView === 'analytics' && <ChannelAnalytics />}
          {activeView === 'trending' && <TrendingChart />}
        </div>
      </header>
    </div>
  );
}

export default App;