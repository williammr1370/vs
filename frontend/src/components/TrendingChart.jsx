// frontend/src/components/TrendingChart.jsx
import React, { useState, useEffect, useCallback } from 'react';
import { youtubeService } from '../services/youtubeService';

const DEFAULT_CATEGORIES = [
  { id: null, name: '📊 Todas las categorías' },
  { id: '1', name: '🎬 Cine y animación' },
  { id: '2', name: '🚗 Autos y vehículos' },
  { id: '10', name: '🎵 Música' },
  { id: '15', name: '🐶 Mascotas y animales' },
  { id: '17', name: '⚽ Deportes' },
  { id: '20', name: '🎮 Videojuegos' },
  { id: '22', name: '🧑 Personas y blogs' },
  { id: '23', name: '🎭 Comedia' },
  { id: '24', name: '🎭 Entretenimiento' },
  { id: '25', name: '📰 Noticias y política' },
  { id: '26', name: '💡 Estilo y consejos' },
  { id: '28', name: '🔬 Ciencia y tecnología' },
];

const countries = [
  { code: 'PE', name: '🇵🇪 Perú' },
  { code: 'US', name: '🇺🇸 Estados Unidos' },
  { code: 'ES', name: '🇪🇸 España' },
  { code: 'MX', name: '🇲🇽 México' },
  { code: 'AR', name: '🇦🇷 Argentina' },
  { code: 'CO', name: '🇨🇴 Colombia' },
  { code: 'CL', name: '🇨🇱 Chile' },
  { code: 'GT', name: '🇬🇹 Guatemala' },
  { code: 'CR', name: '🇨🇷 Costa Rica' },
  { code: 'DO', name: '🇩🇴 República Dominicana' },
  { code: 'EC', name: '🇪🇨 Ecuador' },
  { code: 'BO', name: '🇧🇴 Bolivia' },
  { code: 'UY', name: '🇺🇾 Uruguay' },
  { code: 'PY', name: '🇵🇾 Paraguay' },
  { code: 'BR', name: '🇧🇷 Brasil' },
  { code: 'GB', name: '🇬🇧 Reino Unido' },
  { code: 'FR', name: '🇫🇷 Francia' },
  { code: 'DE', name: '🇩🇪 Alemania' },
  { code: 'IT', name: '🇮🇹 Italia' },
  { code: 'JP', name: '🇯🇵 Japón' },
  { code: 'KR', name: '🇰🇷 Corea del Sur' },
  { code: 'IN', name: '🇮🇳 India' },
];

function TrendingChart() {
  const [videos, setVideos] = useState([]);
  const [categories, setCategories] = useState(DEFAULT_CATEGORIES);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [regionCode, setRegionCode] = useState('PE');
  const [categoryId, setCategoryId] = useState(null);
  const [maxResults, setMaxResults] = useState(50);
  const [dataSource, setDataSource] = useState('mostPopular');
  const [selectedVideo, setSelectedVideo] = useState(null);

  useEffect(() => {
    let active = true;
    const loadCategories = async () => {
      try {
        const response = await youtubeService.getCategories(regionCode);
        const apiCategories = response.data?.categories || [];
        if (active && apiCategories.length > 0) {
          const merged = [
            { id: null, name: '📊 Todas las categorías' },
            ...apiCategories.map((cat) => ({ id: String(cat.id), name: cat.name })),
          ];
          setCategories(merged);
          if (categoryId && !merged.some((c) => c.id === categoryId)) {
            setCategoryId(null);
          }
        }
      } catch (err) {
        if (active) {
          setCategories(DEFAULT_CATEGORIES);
        }
      }
    };
    loadCategories();
    return () => {
      active = false;
    };
  }, [regionCode]); // eslint-disable-line react-hooks/exhaustive-deps

  const loadTrending = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await youtubeService.getTrendingVideos(
        regionCode,
        categoryId,
        maxResults
      );
      setVideos(response.data.videos || []);
      setDataSource(response.data.source || 'mostPopular');
    } catch (err) {
      setError(err.response?.data?.detail || 'Error al cargar tendencias');
      setVideos([]);
    } finally {
      setLoading(false);
    }
  }, [regionCode, categoryId, maxResults]);

  useEffect(() => {
    loadTrending();
  }, [loadTrending]);

  const formatNumber = (num) => {
    if (!num) return '0';
    if (num >= 1000000) return `${(num / 1000000).toFixed(1)}M`;
    if (num >= 1000) return `${(num / 1000).toFixed(1)}K`;
    return num.toString();
  };

  const formatDuration = (seconds) => {
    if (!seconds) return '0:00';
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    const secs = seconds % 60;
    if (hours > 0) {
      return `${hours}:${minutes.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
    }
    return `${minutes}:${secs.toString().padStart(2, '0')}`;
  };

  const getVideoTypeTag = (video) => {
    if (video.content_type === 'live' || video.live_broadcast === 'live') {
      return <span className="badge-live">🔴 EN VIVO</span>;
    }
    if (video.content_type === 'premiere' || video.live_broadcast === 'upcoming') {
      return <span className="badge-upcoming">⏰ PRÓXIMO</span>;
    }
    const titleLower = (video.title || '').toLowerCase();
    if (
      video.content_type === 'short' ||
      (video.duration_seconds > 0 && video.duration_seconds <= 60) ||
      (video.duration_seconds > 60 &&
        video.duration_seconds <= 180 &&
        titleLower.includes('#short'))
    ) {
      return <span className="badge-short">📱 SHORT</span>;
    }
    return null;
  };

  const openVideoPopup = (video) => {
    setSelectedVideo(video);
  };

  const closePopup = () => {
    setSelectedVideo(null);
  };

  return (
    <div className="trending-view">
      <div className="trending-header">
        <h2>📈 Tendencias de YouTube</h2>
        <p>Videos más populares del momento</p>
      </div>

      {/* Filtros */}
      <div className="filters">
        <div className="filter-group">
          <label>🌍 País</label>
          <select value={regionCode} onChange={(e) => setRegionCode(e.target.value)}>
            {countries.map((country) => (
              <option key={country.code} value={country.code}>
                {country.name}
              </option>
            ))}
          </select>
        </div>

        <div className="filter-group">
          <label>📂 Categoría</label>
          <select
            value={categoryId || ''}
            onChange={(e) => setCategoryId(e.target.value || null)}
          >
            {categories.map((cat) => (
              <option key={cat.id || 'all'} value={cat.id || ''}>
                {cat.name}
              </option>
            ))}
          </select>
        </div>

        <div className="filter-group">
          <label>📊 Cantidad</label>
          <select
            value={maxResults}
            onChange={(e) => setMaxResults(Number(e.target.value))}
          >
            <option value={25}>25 videos</option>
            <option value={50}>50 videos</option>
            <option value={100}>100 videos</option>
          </select>
        </div>

        <button onClick={loadTrending} disabled={loading} className="refresh-btn">
          🔄 Actualizar
        </button>
      </div>

      {/* Resumen */}
      <div className="trending-summary">
        <span>📍 {countries.find((c) => c.code === regionCode)?.name || regionCode}</span>
        <span>📹 {videos.length} videos encontrados</span>
        <span>
          {dataSource === 'search_fallback'
            ? '🔍 Top por vistas recientes (14 días)'
            : '🔥 Actualizado al momento'}
        </span>
      </div>

      {error && <div className="error">{error}</div>}

      {loading && <div className="loading">🔄 Cargando tendencias...</div>}

      {/* Tabla de videos */}
      {!loading && videos.length > 0 && (
        <div className="trending-table-container">
          <table className="trending-table">
            <thead>
              <tr>
                <th>#</th>
                <th>Miniatura</th>
                <th>Título / Canal</th>
                <th>Métricas</th>
                <th>Duración</th>
                <th>Fecha</th>
                <th>Acción</th>
              </tr>
            </thead>
            <tbody>
              {videos.map((video, index) => {
                const title = video.title || 'Sin título';
                const views = video.views || 0;
                const likes = video.likes || 0;
                const comments = video.comments || 0;
                return (
                  <tr key={video.video_id}>
                    <td className="rank-cell">{index + 1}</td>
                    <td className="thumbnail-cell">
                      <img
                        src={video.thumbnail}
                        alt={title}
                        className="video-thumbnail"
                        onClick={() => openVideoPopup(video)}
                      />
                    </td>
                    <td className="info-cell">
                      <div className="video-title">
                        <a
                          href={`https://youtube.com/watch?v=${video.video_id}`}
                          target="_blank"
                          rel="noopener noreferrer"
                        >
                          {title.length > 50 ? `${title.substring(0, 50)}...` : title}
                        </a>
                      </div>
                      <div className="video-channel">{video.channel_title}</div>
                      {getVideoTypeTag(video)}
                    </td>
                    <td className="metrics-cell">
                      <div className="metrics-horizontal">
                        <div className="metric">
                          <span className="metric-icon">👁️</span>
                          <span className="metric-value">{formatNumber(views)}</span>
                          <span className="metric-label">vistas</span>
                        </div>
                        <div className="metric">
                          <span className="metric-icon">❤️</span>
                          <span className="metric-value">{formatNumber(likes)}</span>
                          <span className="metric-label">likes</span>
                        </div>
                        <div className="metric">
                          <span className="metric-icon">💬</span>
                          <span className="metric-value">{formatNumber(comments)}</span>
                          <span className="metric-label">comentarios</span>
                        </div>
                        <div className="metric">
                          <span className="metric-icon">📊</span>
                          <span className="metric-value">
                            {views > 0
                              ? (((likes + comments) / views) * 100).toFixed(1)
                              : 0}
                            %
                          </span>
                          <span className="metric-label">engagement</span>
                        </div>
                      </div>
                    </td>
                    <td className="duration-cell">
                      <span className="duration-badge">
                        {formatDuration(video.duration_seconds)}
                      </span>
                    </td>
                    <td className="date-cell">
                      {video.published_at
                        ? new Date(video.published_at).toLocaleDateString()
                        : '-'}
                    </td>
                    <td className="action-cell">
                      <button
                        className="play-btn"
                        onClick={() => openVideoPopup(video)}
                        title="Ver video"
                      >
                        ▶️
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      {!loading && videos.length === 0 && !error && (
        <div className="no-data">No se encontraron videos en tendencia</div>
      )}

      {/* Pop-up del video */}
      {selectedVideo && (
        <div className="popup-overlay" onClick={closePopup}>
          <div className="popup-content" onClick={(e) => e.stopPropagation()}>
            <div className="popup-header">
              <h3>{selectedVideo.title}</h3>
              <button className="popup-close" onClick={closePopup}>
                ✖
              </button>
            </div>
            <div className="popup-video">
              <iframe
                src={`https://www.youtube.com/embed/${selectedVideo.video_id}?autoplay=1`}
                title={selectedVideo.title}
                frameBorder="0"
                allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                allowFullScreen
              ></iframe>
            </div>
            <div className="popup-info">
              <div className="popup-channel">
                <strong>Canal:</strong> {selectedVideo.channel_title}
              </div>
              <div className="popup-metrics">
                <div className="popup-metric">
                  <span>👁️</span> {formatNumber(selectedVideo.views)} vistas
                </div>
                <div className="popup-metric">
                  <span>❤️</span> {formatNumber(selectedVideo.likes)} likes
                </div>
                <div className="popup-metric">
                  <span>💬</span> {formatNumber(selectedVideo.comments)} comentarios
                </div>
                <div className="popup-metric">
                  <span>📅</span>{' '}
                  {selectedVideo.published_at
                    ? new Date(selectedVideo.published_at).toLocaleDateString()
                    : '-'}
                </div>
              </div>
              <div className="popup-link">
                <a
                  href={`https://youtube.com/watch?v=${selectedVideo.video_id}`}
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  Abrir en YouTube ↗
                </a>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default TrendingChart;
