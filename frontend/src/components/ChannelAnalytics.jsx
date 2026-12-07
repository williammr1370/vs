// frontend/src/components/ChannelAnalytics.jsx
import React, { useState, useEffect } from 'react';
import { youtubeService } from '../services/youtubeService';

const DEFAULT_START_DATE = '2026-03-01';

function ChannelAnalytics() {
  const [channelUrls, setChannelUrls] = useState('');
  const [monitoredChannels, setMonitoredChannels] = useState([]);
  const [selectedChannel, setSelectedChannel] = useState(null);
  const [channelVideos, setChannelVideos] = useState([]);
  const [channelInfo, setChannelInfo] = useState(null);
  const [startDate, setStartDate] = useState(DEFAULT_START_DATE);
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

  const loadChannelVideos = async (channelId, channelName, dateOverride = startDate) => {
    setLoading(true);
    setSelectedChannel({ id: channelId, name: channelName });
    try {
      const response = await youtubeService.getChannelVideosWithMetrics(channelId, dateOverride);
      setChannelVideos(response.data.videos || []);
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

  const handleDateChange = (newDate) => {
    setStartDate(newDate);
    if (selectedChannel && newDate) {
      loadChannelVideos(selectedChannel.id, selectedChannel.name, newDate);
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

      {/* Lista de canales monitoreados */}
      <div className="channels-section">
        <h2>📺 Canales Monitoreados</h2>
        {monitoredChannels.length === 0 ? (
          <p>No hay canales agregados. ¡Agrega algunos arriba!</p>
        ) : (
          <div className="channels-grid">
            {monitoredChannels.map((channel) => (
              <div
                key={channel.id}
                className={`channel-card ${selectedChannel?.id === channel.channel_id ? 'active' : ''}`}
                onClick={() => loadChannelVideos(channel.channel_id, channel.channel_name)}
              >
                <button
                  className="delete-channel-btn"
                  onClick={(e) =>
                    handleDeleteChannel(
                      channel.id,
                      channel.channel_id,
                      channel.channel_name || channel.channel_id,
                      e
                    )
                  }
                  title="Eliminar canal"
                >
                  ✖
                </button>

                <h3>{channel.channel_name || channel.channel_id}</h3>
                {channel.channel_country_display && (
                  <p className="channel-country-badge">{channel.channel_country_display}</p>
                )}
                <p className="url">{channel.url}</p>
                {channel.last_fetched && (
                  <p className="last-fetch">
                    🕒 {new Date(channel.last_fetched).toLocaleDateString()}
                  </p>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Lista de videos del canal seleccionado */}
      {selectedChannel && (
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
              <div className="filter-group" style={{ margin: '8px 0' }}>
                <label htmlFor="channel-start-date">📅 Desde: </label>
                <input
                  id="channel-start-date"
                  type="date"
                  value={startDate}
                  onChange={(e) => handleDateChange(e.target.value)}
                />
              </div>
              <p className="video-count">
                📹 Videos desde {startDate}: {channelVideos.length}
              </p>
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
          ) : (
            <div className="videos-table-container">
              <table className="videos-table">
                <thead>
                  <tr>
                    <th>#</th>
                    <th>Título</th>
                    <th>Fecha</th>
                    <th>Duración</th>
                    <th>Vistas</th>
                    <th>Likes</th>
                    <th>Comentarios</th>
                    <th>Engagement</th>
                  </tr>
                </thead>
                <tbody>
                  {channelVideos.map((video, index) => {
                    const title = video.title || 'Sin título';
                    const views = video.views || 0;
                    const likes = video.likes || 0;
                    const comments = video.comments || 0;
                    const engagement =
                      views > 0 ? (((likes + comments) / views) * 100).toFixed(2) : 0;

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
      )}
    </div>
  );
}

export default ChannelAnalytics;
