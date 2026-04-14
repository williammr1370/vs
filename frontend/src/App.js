import React, { useState, useEffect } from 'react';
import { youtubeService } from './services/youtubeService';
import './App.css';

function App() {
  const [channelId, setChannelId] = useState('');
  const [videos, setVideos] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleSearch = async (e) => {
    e.preventDefault();
    if (!channelId) return;
    
    setLoading(true);
    setError(null);
    
    try {
      const response = await youtubeService.getChannelVideos(channelId);
      setVideos(response.data);
    } catch (err) {
      setError('Error al cargar los videos. Verifica el ID del canal.');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="App">
      <header className="App-header">
        <h1>📊 Proyecto VS - Analítica de YouTube</h1>
        
        <form onSubmit={handleSearch}>
          <input
            type="text"
            placeholder="ID del canal de YouTube"
            value={channelId}
            onChange={(e) => setChannelId(e.target.value)}
            style={{ padding: '10px', width: '300px', marginRight: '10px' }}
          />
          <button type="submit" disabled={loading}>
            {loading ? 'Cargando...' : 'Analizar Canal'}
          </button>
        </form>
        
        {error && <p style={{ color: 'red' }}>{error}</p>}
        
        <div className="videos-grid">
          {videos.map((video) => (
            <div key={video.video_id} className="video-card">
              <img 
                src={`https://img.youtube.com/vi/${video.video_id}/mqdefault.jpg`}
                alt={video.title}
              />
              <h3>{video.title}</h3>
              <p>Views: {video.views?.toLocaleString() || 'N/A'}</p>
              <a 
                href={`https://youtube.com/watch?v=${video.video_id}`}
                target="_blank"
                rel="noopener noreferrer"
              >
                Ver en YouTube
              </a>
            </div>
          ))}
        </div>
      </header>
    </div>
  );
}

export default App;
