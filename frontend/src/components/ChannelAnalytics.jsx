// frontend/src/components/ChannelAnalytics.jsx
import React, { useState, useEffect } from 'react';
import { youtubeService } from '../services/youtubeService';

function ChannelAnalytics() {
  const [channelUrls, setChannelUrls] = useState('');
  const [monitoredChannels, setMonitoredChannels] = useState([]);
  const [selectedChannel, setSelectedChannel] = useState(null);
  const [channelVideos, setChannelVideos] = useState([]);
  const [channelInfo, setChannelInfo] = useState(null);
  const [metricsWindowStart, setMetricsWindowStart] = useState(null);
  const [formatFilter, setFormatFilter] = useState('all');
  const [loading, setLoading] = useState(false);
  const [fetchingAll, setFetchingAll] = useState(false);
  const [message, setMessage] = useState('');

  useEffect(() => {
    loadMonitoredChannels();
  }, []);

  const loadMonitoredChannels = async () => {
    try {
      const response = await youtubeService.getMonitoredChannels();
      setMonitoredChannels(response.data);
    } catch (error) {
      console.error('Error cargando canales:', error);
    }
  };

  const loadChannelVideos = async (channelId, channelName) => {
    const windowStart = new Date(Date.now() - 7 * 24 * 60 * 60 * 1000);
    const publishedAfter = windowStart.toISOString();
    setLoading(true);
    setSelectedChannel({ id: channelId, name: channelName });
    setMetricsWindowStart(publishedAfter);
    setChannelVideos([]);
    try {
      const response = await youtubeService.getChannelVideosWithMetrics(
        channelId,
        publishedAfter.slice(0, 10)
      );
      setChannelVideos(
        (response.data.videos || []).filter((video) => {
          const publishedAt = Date.parse(video.published_at);
          return Number.isFinite(publishedAt) && publishedAt >= windowStart.getTime();
        })
      );
      setChannelInfo(response.data.channel);
    } catch (error) {
      console.error('Error cargando videos:', error);
      setChannelVideos([]);
      setChannelInfo(null);
      setMessage(error.response?.data?.detail || '❌ Error al cargar videos del canal');
    } finally {
      setLoading(false);
    }
  };

  const handleAddChannels = async (e) => {
    e.preventDefault();
    if (!channelUrls.trim()) return;

    setFetchingAll(true);
    setMessage('');

    const urls = channelUrls.split(/[\n,]+/).map((u) => u.trim()).filter((u) => u);

    try {
      const response = await youtubeService.addChannels({ urls });
      const results = response.data;
      const successCount = results.filter((r) => r.status === 'success').length;
      const existsCount = results.filter((r) => r.status === 'already_exists').length;
      const errorCount = results.filter((r) => r.status === 'error').length;

      setMessage(
        `✅ Agregados: ${successCount}. Ya existentes: ${existsCount}. Errores: ${errorCount}.`
      );
      setChannelUrls('');
      loadMonitoredChannels();
    } catch (error) {
      setMessage(error.response?.data?.detail || '❌ Error al agregar canales');
    } finally {
      setFetchingAll(false);
      setTimeout(() => setMessage(''), 4000);
    }
  };

  const handleFetchAll = async () => {
    setFetchingAll(true);
    try {
      await youtubeService.fetchAllChannels();
      setMessage('📡 Actualización iniciada en segundo plano');
      setTimeout(() => {
        loadMonitoredChannels();
        if (selectedChannel) {
          loadChannelVideos(selectedChannel.id, selectedChannel.name);
        }
      }, 5000);
    } catch (error) {
      setMessage('❌ Error al actualizar');
    } finally {
      setFetchingAll(false);
      setTimeout(() => setMessage(''), 4000);
    }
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

  const getVideoFormat = (video) => {
    const contentType = (video.content_type || '').toLowerCase();
    if (['short', 'live', 'premiere', 'video'].includes(contentType)) return contentType;
    if (video.live_broadcast === 'live') return 'live';
    if (video.live_broadcast === 'upcoming') return 'premiere';
    if (video.duration_seconds > 0 && video.duration_seconds <= 60) return 'short';
    return 'video';
  };

  const formatLabels = { video: 'Video', short: 'Short', live: 'En vivo', premiere: 'Estreno' };
  const filteredVideos = formatFilter === 'all'
    ? channelVideos
    : channelVideos.filter((video) => getVideoFormat(video) === formatFilter);

  const getCountryDisplay = (countryCode) => {
    const countryMap = {
      PE: '🇵🇪 Perú',
      AR: '🇦🇷 Argentina',
      MX: '🇲🇽 México',
      ES: '🇪🇸 España',
      CO: '🇨🇴 Colombia',
      CL: '🇨🇱 Chile',
      US: '🇺🇸 Estados Unidos',
      GB: '🇬🇧 Reino Unido',
      FR: '🇫🇷 Francia',
      DE: '🇩🇪 Alemania',
      IT: '🇮🇹 Italia',
      BR: '🇧🇷 Brasil',
      CA: '🇨🇦 Canadá',
      AU: '🇦🇺 Australia',
      JP: '🇯🇵 Japón',
      KR: '🇰🇷 Corea del Sur',
      IN: '🇮🇳 India',
    };
    return countryMap[countryCode] || `🏳️ ${countryCode}`;
  };

  const handleDeleteChannel = async (dbId, ytChannelId, channelName, e) => {
    e.stopPropagation();

    if (window.confirm(`¿Estás seguro de que deseas eliminar el canal "${channelName}"?`)) {
      try {
        await youtubeService.deleteChannel(dbId);
        setMessage(`✅ Canal "${channelName}" eliminado`);

        if (selectedChannel?.id === ytChannelId) {
          setSelectedChannel(null);
          setChannelInfo(null);
          setChannelVideos([]);
        }

        loadMonitoredChannels();
      } catch (error) {
        setMessage('❌ Error al eliminar el canal');
        console.error(error);
      } finally {
        setTimeout(() => setMessage(''), 3000);
      }
    }
  };

  return (
    <div className="analytics-view">
      {/* Formulario para agregar canales */}
      <div className="add-channels">
        <h3>➕ Agregar Canales</h3>
        <form onSubmit={handleAddChannels}>
          <textarea
            rows="3"
            placeholder="Pega URLs de YouTube o @handles aquí (uno por línea)"
            value={channelUrls}
            onChange={(e) => setChannelUrls(e.target.value)}
          />
          <button type="submit" disabled={fetchingAll}>
            {fetchingAll ? 'Agregando...' : '➕ Agregar Canales'}
          </button>
        </form>
      </div>

      {message && <div className="message">{message}</div>}

      <div className="actions">
        <button onClick={handleFetchAll} disabled={fetchingAll}>
          {fetchingAll ? '🔄 Actualizando...' : '🔄 Actualizar TODOS los canales'}
        </button>
      </div>

      <div className="analytics-layout">
        <aside className="channels-sidebar" aria-label="Canales monitoreados">
          <div className="channels-sidebar-heading">
            <h2>Canales</h2>
            <span>{monitoredChannels.length}</span>
          </div>
          {monitoredChannels.length === 0 ? (
            <p className="channels-empty">Agrega canales para ver sus métricas.</p>
          ) : (
            <nav className="channels-list" aria-label="Seleccionar canal">
              {monitoredChannels.map((channel) => {
                const channelName = channel.channel_name || channel.channel_id;
                const isSelected = selectedChannel?.id === channel.channel_id;
                return (
                  <div className={`channel-list-row ${isSelected ? 'active' : ''}`} key={channel.id}>
                    <button
                      type="button"
                      className="channel-list-button"
                      aria-pressed={isSelected}
                      onClick={() => loadChannelVideos(channel.channel_id, channelName)}
                      title={channel.url || channelName}
                    >
                      <span className="channel-avatar" aria-hidden="true">
                        {channelName.trim().charAt(0).toUpperCase() || 'Y'}
                      </span>
                      <span className="channel-list-copy">
                        <span className="channel-list-name">{channelName}</span>
                        <span className="channel-list-meta">
                          {channel.channel_country_display || (channel.last_fetched
                            ? `Actualizado ${new Date(channel.last_fetched).toLocaleDateString()}`
                            : 'Canal monitoreado')}
                        </span>
                      </span>
                    </button>
                    <button
                      type="button"
                      className="delete-channel-btn"
                      onClick={(e) => handleDeleteChannel(
                        channel.id,
                        channel.channel_id,
                        channelName,
                        e
                      )}
                      title={`Eliminar ${channelName}`}
                      aria-label={`Eliminar ${channelName}`}
                    >
                      ×
                    </button>
                  </div>
                );
              })}
            </nav>
          )}
        </aside>

        <main className="analytics-main" aria-live="polite">
          {selectedChannel ? (
            <div className="videos-section">
          <div className="videos-header">
            <h2>📹 Videos de {selectedChannel.name}</h2>
            <button
              onClick={() => {
                setSelectedChannel(null);
                setChannelInfo(null);
              }}
              className="close-btn"
            >
              ✖ Cerrar
            </button>
          </div>

          {channelInfo && (
            <div className="channel-info">
              <h2>{channelInfo.channel_name}</h2>
              <p>ID: {channelInfo.channel_id}</p>
              {channelInfo.channel_country && (
                <p className="channel-country">
                  📍 País de origen: {getCountryDisplay(channelInfo.channel_country)}
                </p>
              )}
              <p className="video-count">
                📅 Últimos 7 días{metricsWindowStart && (
                  <> · desde {new Date(metricsWindowStart).toLocaleString('es-PE', {
                    day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit',
                  })}</>
                )} · {channelVideos.length} publicaciones
              </p>
            </div>
          )}

          {!loading && channelVideos.length > 0 && (
            <div className="video-format-toolbar">
              <label htmlFor="video-format-filter">Formato</label>
              <select
                id="video-format-filter"
                value={formatFilter}
                onChange={(e) => setFormatFilter(e.target.value)}
              >
                <option value="all">Todos los formatos</option>
                <option value="video">Videos</option>
                <option value="short">Shorts</option>
                <option value="live">En vivo</option>
                <option value="premiere">Estrenos</option>
              </select>
              <span>{filteredVideos.length} de {channelVideos.length} publicaciones</span>
            </div>
          )}

          {loading ? (
            <div className="loading">🔄 Cargando videos...</div>
          ) : channelVideos.length === 0 ? (
            <div className="no-videos">
              <p>⚠️ No se encontraron videos para este canal.</p>
              <button onClick={handleFetchAll} className="small-btn">
                Actualizar datos
              </button>
            </div>
          ) : filteredVideos.length === 0 ? (
            <div className="no-videos format-empty-state">
              <p>No hay publicaciones de formato {formatLabels[formatFilter]?.toLowerCase()} en los últimos siete días.</p>
            </div>
          ) : (
            <div className="videos-table-container">
              <table className="videos-table">
                <thead>
                  <tr>
                    <th>#</th>
                    <th>Título</th>
                    <th>Formato</th>
                    <th>Fecha</th>
                    <th>Duración</th>
                    <th>Vistas</th>
                    <th>Likes</th>
                    <th>Comentarios</th>
                    <th>Engagement</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredVideos.map((video, index) => {
                    const title = video.title || 'Sin título';
                    const views = video.views || 0;
                    const likes = video.likes || 0;
                    const comments = video.comments || 0;
                    const engagement =
                      views > 0 ? (((likes + comments) / views) * 100).toFixed(2) : 0;
                    const videoFormat = getVideoFormat(video);

                    return (
                      <tr key={video.video_id}>
                        <td className="number">{index + 1}</td>
                        <td className="video-title">
                          <a
                            href={`https://youtube.com/watch?v=${video.video_id}`}
                            target="_blank"
                            rel="noopener noreferrer"
                          >
                            {title.length > 60 ? `${title.substring(0, 60)}...` : title}
                          </a>
                        </td>
                        <td><span className={`video-format-badge format-${videoFormat}`}>{formatLabels[videoFormat]}</span></td>
                        <td className="number">
                          {video.published_at
                            ? new Date(video.published_at).toLocaleDateString()
                            : '-'}
                        </td>
                        <td className="number">{formatDuration(video.duration_seconds)}</td>
                        <td className="number">{views.toLocaleString()}</td>
                        <td className="number">{likes.toLocaleString()}</td>
                        <td className="number">{comments.toLocaleString()}</td>
                        <td className="number">{engagement}%</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
            </div>
          ) : (
            <div className="analytics-placeholder">
              <span className="placeholder-icon" aria-hidden="true">▶</span>
              <h2>Selecciona un canal</h2>
              <p>Elige uno del menú para consultar sus publicaciones de los últimos siete días.</p>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}

export default ChannelAnalytics;
