// frontend/src/App.js
import React, { useState } from 'react';
import AdMonitoring from './components/AdMonitoring';
import ChannelAnalytics from './components/ChannelAnalytics';
import SongVideoSearch from './components/SongVideoSearch';
import TrendingChart from './components/TrendingChart';
import './App.css';

function App() {
  const [activeView, setActiveView] = useState('analytics');

  return (
    <div className="App">
      <header className="App-header">
        <div className="app-topbar">
          <div className="brand-lockup">
            <span className="brand-mark" aria-hidden="true">57</span>
            <span>Channels</span>
          </div>
          <span className="topbar-note">Panel de inteligencia de video</span>
        </div>

        <section className="hero">
          <span className="eyebrow">YouTube · Analítica</span>
          <h1>Datos que mueven <span>tu contenido.</span></h1>
          <p>Explora el rendimiento de tus canales y descubre qué está marcando tendencia.</p>
        </section>

        <nav className="main-nav" aria-label="Secciones principales">
          <button
            type="button"
            aria-pressed={activeView === 'analytics'}
            className={activeView === 'analytics' ? 'active' : ''}
            onClick={() => setActiveView('analytics')}
          >
            Análisis de canales
          </button>
          <button
            type="button"
            aria-pressed={activeView === 'trending'}
            className={activeView === 'trending' ? 'active' : ''}
            onClick={() => setActiveView('trending')}
          >
            Tendencias YouTube
          </button>
          <button
            type="button"
            aria-pressed={activeView === 'song-search'}
            className={activeView === 'song-search' ? 'active' : ''}
            onClick={() => setActiveView('song-search')}
          >
            Buscar videos
          </button>
          <button
            type="button"
            aria-pressed={activeView === 'ad-monitor'}
            className={activeView === 'ad-monitor' ? 'active' : ''}
            onClick={() => setActiveView('ad-monitor')}
          >
            Monitoreo de publicidad
          </button>
        </nav>

        <div className="view-container">
          {activeView === 'ad-monitor' && <AdMonitoring />}
          {activeView === 'analytics' && <ChannelAnalytics />}
          {activeView === 'trending' && <TrendingChart />}
          <div hidden={activeView !== 'song-search'}><SongVideoSearch /></div>
        </div>
      </header>
    </div>
  );
}

export default App;
