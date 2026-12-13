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
  const [maxResults, setMaxResults] = useState(57);
  const [dataSource, setDataSource] = useState('mostPopular');
  const [selectedVideo, setSelectedVideo] = useState(null);
  const [channelSyncStatus, setChannelSyncStatus] = useState('');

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
      const trendingVideos = response.data.videos || [];
      setVideos(trendingVideos);
      setDataSource(response.data.source || 'mostPopular');
      const channelsById = new Map();
      trendingVideos.forEach((video) => {
        if (video.channel_id?.startsWith('UC')) {
          channelsById.set(video.channel_id, video.channel_title || video.channel_id);
        }
      });
      if (channelsById.size) {
        setChannelSyncStatus('Añadiendo canales al análisis…');
        try {
          const syncResponse = await youtubeService.addTrendingChannels(
            Array.from(channelsById, ([channel_id, channel_name]) => ({ channel_id, channel_name }))
          );
          const { added = 0, existing = 0 } = syncResponse.data || {};
          setChannelSyncStatus(
            added
              ? `${added} canales nuevos añadidos al Análisis de canales · ${existing} ya estaban guardados`
              : `${existing} canales de Tendencias ya están en Análisis de canales`
          );
        } catch (syncError) {
          setChannelSyncStatus('No se pudieron sincronizar los canales con Análisis de canales');
        }
      } else {
        setChannelSyncStatus('No hay canales para agregar en estos resultados');
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Error al cargar tendencias');
      setVideos([]);
      setChannelSyncStatus('');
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
        <span className="trending-kicker">57 CHANNELS · DESCUBRIMIENTO</span>
        <div className="trending-heading-row">
          <div>
            <h2>Tendencias <span>YouTube</span></h2>
            <p>Lo que está captando la atención ahora.</p>
          </div>
          <div className="trending-live-indicator"><i /> {dataSource === 'search_fallback' ? 'Top reciente' : 'En tiempo real'}</div>
        </div>
      </div>

      {/* Filtros */}
      <div className="filters trending-filters">
        <div className="filter-group">
          <label htmlFor="trending-country">PAÍS</label>
          <select id="trending-country" value={regionCode} onChange={(e) => setRegionCode(e.target.value)}>
            {countries.map((country) => (
              <option key={country.code} value={country.code}>
                {country.name}
              </option>
            ))}
          </select>
        </div>

        <div className="filter-group">
          <label htmlFor="trending-category">CATEGORÍA</label>
          <select
            id="trending-category"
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
          <label htmlFor="trending-count">RESULTADOS</label>
          <select
            id="trending-count"
            value={maxResults}
            onChange={(e) => setMaxResults(Number(e.target.value))}
          >
            <option value={25}>25 videos</option>
            <option value={57}>57 videos</option>
            <option value={100}>100 videos</option>
          </select>
        </div>

        <button onClick={loadTrending} disabled={loading} className="refresh-btn">
          {loading ? 'Actualizando…' : '↻ Actualizar'}
        </button>
      </div>

      {/* Resumen */}
      <div className="trending-summary">
        <span>{countries.find((c) => c.code === regionCode)?.name || regionCode}</span>
        <span>{videos.length} videos</span>
        <span>{dataSource === 'search_fallback' ? 'Ordenados por vistas · últimos 14 días' : 'Más populares del momento'}</span>
      </div>
      {channelSyncStatus && <div className="trending-sync-status" role="status"><span aria-hidden="true">↗</span>{channelSyncStatus}</div>}

      {error && <div className="error trending-error"><div><strong>No pudimos cargar las tendencias</strong><span>{error}</span></div><button onClick={loadTrending} disabled={loading}>Reintentar</button></div>}

      {loading && <div className="loading">🔄 Cargando tendencias...</div>}

      {/* Ranking de videos */}
      {!loading && videos.length > 0 && (
        <div className="trending-grid">
          {videos.map((video, index) => {
                const title = video.title || 'Sin título';
                const views = video.views || 0;
                const likes = video.likes || 0;
                const comments = video.comments || 0;
                return (
                  <article className={`trend-card${index === 0 ? ' trend-card-featured' : ''}`} key={video.video_id}>
                    <div className="trend-card-cover" onClick={() => openVideoPopup(video)} role="button" tabIndex={0} onKeyDown={(e) => e.key === 'Enter' && openVideoPopup(video)}>
                      <img
                        src={video.thumbnail}
                        alt={title}
                        className="video-thumbnail"
                      />
                      <span className="trend-rank">#{String(index + 1).padStart(2, '0')}</span>
                      <span className="trend-duration">{formatDuration(video.duration_seconds)}</span>
                      {getVideoTypeTag(video)}
                      <button className="trend-play" onClick={(e) => { e.stopPropagation(); openVideoPopup(video); }} aria-label={`Reproducir ${title}`}>▶</button>
                    </div>
                    <div className="trend-card-body">
                      <div className="trend-card-title">
                        <a
                          href={`https://youtube.com/watch?v=${video.video_id}`}
                          target="_blank"
                          rel="noopener noreferrer"
                        >
                          {title}
                        </a>
                      </div>
                      <div className="video-channel">{video.channel_title || 'Canal de YouTube'}</div>
                      <div className="trend-card-metrics">
                        <div><span>Vistas</span><strong>◉ {formatNumber(views)}</strong></div>
                        <div><span>Me gusta</span><strong>♥ {formatNumber(likes)}</strong></div>
                        <div><span>Interacción</span><strong>{views > 0 ? (((likes + comments) / views) * 100).toFixed(1) : 0}%</strong></div>
                      </div>
                      <div className="trend-card-footer"><span>{video.published_at ? new Date(video.published_at).toLocaleDateString() : 'Fecha no disponible'}</span><a href={`https://youtube.com/watch?v=${video.video_id}`} target="_blank" rel="noopener noreferrer">Ver en YouTube ↗</a></div>
                    </div>
                  </article>
                );
          })}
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
