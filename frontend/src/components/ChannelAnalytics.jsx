// frontend/src/components/ChannelAnalytics.jsx
import React, { useState, useEffect } from 'react';
import { youtubeService } from '../services/youtubeService';

function ChannelAnalytics() {
  // Estado para canales monitoreados
  const [channelUrls, setChannelUrls] = useState('');
  const [monitoredChannels, setMonitoredChannels] = useState([]);
  const [selectedChannel, setSelectedChannel] = useState(null);
  const [channelVideos, setChannelVideos] = useState([]);
  const [channelInfo, setChannelInfo] = useState(null);  // ✅ Nuevo estado para info del canal
  const [loading, setLoading] = useState(false);
  const [fetchingAll, setFetchingAll] = useState(false);
  const [message, setMessage] = useState('');

  // Cargar canales monitoreados al inicio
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
    setLoading(true);
    setSelectedChannel({ id: channelId, name: channelName });
    try {
      const response = await youtubeService.getChannelVideosWithMetrics(channelId, '2026-04-01');
      setChannelVideos(response.data.videos || []);
      setChannelInfo(response.data.channel);  // ✅ Guardar información del canal
    } catch (error) {
      console.error('Error cargando videos:', error);
      setChannelVideos([]);
      setChannelInfo(null);
    } finally {
      setLoading(false);
    }
  };

  const handleAddChannels = async (e) => {
    e.preventDefault();
    if (!channelUrls.trim()) return;
    
    setFetchingAll(true);
    setMessage('');
    
    const urls = channelUrls.split(/[\n,]+/).map(u => u.trim()).filter(u => u);
    
    try {
      const response = await youtubeService.addChannels({ urls });
      const results = response.data;
      const successCount = results.filter(r => r.status === 'success').length;
      const errorCount = results.filter(r => r.status === 'error').length;
      
      setMessage(`✅ Agregados ${successCount} canales. ${errorCount} errores.`);
      setChannelUrls('');
      loadMonitoredChannels();
    } catch (error) {
      setMessage('❌ Error al agregar canales');
    } finally {
      setFetchingAll(false);
      setTimeout(() => setMessage(''), 3000);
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
      setTimeout(() => setMessage(''), 3000);
    }
  };

  const formatDuration = (seconds) => {
    if (!seconds) return '0:00';
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    const secs = seconds % 60;
    if (hours > 0) return `${hours}:${minutes.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
    return `${minutes}:${secs.toString().padStart(2, '0')}`;
  };

  // ✅ Función auxiliar para mostrar país con bandera
  const getCountryDisplay = (countryCode) => {
    const countryMap = {
      'PE': '🇵🇪 Perú', 'AR': '🇦🇷 Argentina', 'MX': '🇲🇽 México',
      'ES': '🇪🇸 España', 'CO': '🇨🇴 Colombia', 'CL': '🇨🇱 Chile',
      'US': '🇺🇸 Estados Unidos', 'GB': '🇬🇧 Reino Unido', 'FR': '🇫🇷 Francia',
      'DE': '🇩🇪 Alemania', 'IT': '🇮🇹 Italia', 'BR': '🇧🇷 Brasil',
      'CA': '🇨🇦 Canadá', 'AU': '🇦🇺 Australia', 'JP': '🇯🇵 Japón',
      'KR': '🇰🇷 Corea del Sur', 'IN': '🇮🇳 India'
    };
    return countryMap[countryCode] || `🏳️ ${countryCode}`;
  };

    // Agrega la función handleDeleteChannel

    const handleDeleteChannel = async (channelId, channelName, e) => {
    e.stopPropagation(); // Evitar que se seleccione el canal al hacer clic en eliminar
    
    if (window.confirm(`¿Estás seguro de que deseas eliminar el canal "${channelName}"?`)) {
        try {
        await youtubeService.deleteChannel(channelId);
        setMessage(`✅ Canal "${channelName}" eliminado`);
        
        // Si el canal eliminado estaba seleccionado, limpiar la selección
        if (selectedChannel?.id === channelId) {
            setSelectedChannel(null);
            setChannelInfo(null);
            setChannelVideos([]);
        }
        
        // Recargar la lista de canales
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
            placeholder="Pega URLs de YouTube aquí (una por línea)&#10;"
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
                {/* Botón de eliminar */}
                <button 
                    className="delete-channel-btn"
                    onClick={(e) => handleDeleteChannel(channel.id, channel.channel_name, e)}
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
                    <p className="last-fetch">🕒 {new Date(channel.last_fetched).toLocaleDateString()}</p>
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
            <button onClick={() => {
              setSelectedChannel(null);
              setChannelInfo(null);  // ✅ Limpiar información del canal
            }} className="close-btn">✖ Cerrar</button>
          </div>
          
          {/* ✅ Información detallada del canal seleccionado */}
          {channelInfo && (
            <div className="channel-info">
              <h2>{channelInfo.channel_name}</h2>
              <p>ID: {channelInfo.channel_id}</p>
              {channelInfo.channel_country && (
                <p className="channel-country">
                  📍 País de origen: {getCountryDisplay(channelInfo.channel_country)}
                </p>
              )}
              <p className="video-count">📹 Videos desde el 1/3/2026: {channelVideos.length}</p>
            </div>
          )}
          
          {loading ? (
            <div className="loading">🔄 Cargando videos...</div>
          ) : channelVideos.length === 0 ? (
            <div className="no-videos">
              <p>⚠️ No se encontraron videos para este canal.</p>
              <button onClick={handleFetchAll} className="small-btn">Actualizar datos</button>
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
                    const engagement = video.views > 0 ? ((video.likes + video.comments) / video.views * 100).toFixed(2) : 0;
                    return (
                      <tr key={video.video_id}>
                        <td className="number">{index + 1}</td>
                        <td className="video-title">
                          <a href={`https://youtube.com/watch?v=${video.video_id}`} target="_blank" rel="noopener noreferrer">
                            {video.title.length > 60 ? video.title.substring(0, 60) + '...' : video.title}
                          </a>
                        </td>
                        <td className="number">{new Date(video.published_at).toLocaleDateString()}</td>
                        <td className="number">{formatDuration(video.duration_seconds)}</td>
                        <td className="number">{video.views.toLocaleString()}</td>
                        <td className="number">{video.likes.toLocaleString()}</td>
                        <td className="number">{video.comments.toLocaleString()}</td>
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