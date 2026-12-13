// frontend/src/services/youtubeService.js
import axios from 'axios';

const DEFAULT_API_URL = process.env.NODE_ENV === 'production'
  ? 'https://vs-km08.onrender.com/api'
  : 'http://localhost:8000/api';
const API_BASE_URL = process.env.REACT_APP_API_URL || DEFAULT_API_URL;

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const youtubeService = {
  // ========== VISTA ACTUAL (Canales Monitoreados) ==========
  getMonitoredChannels: () => api.get('/videos/channels/monitored'),
  addChannels: (data) => api.post('/videos/channels/add', data),
  fetchAllChannels: () => api.post('/videos/channels/fetch-all'),
  getChannelVideosWithMetrics: (channelId, startDate = '2026-03-01') =>
    api.get(`/videos/channel/${encodeURIComponent(channelId)}/videos?start_date=${startDate}`),
  deleteChannel: (channelId) => api.delete(`/videos/channels/${channelId}`),

  // ========== VISTA DE TENDENCIAS DE YOUTUBE ==========
  getTrendingVideos: (regionCode = 'PE', categoryId = null, maxResults = 50) => {
    let url = `/videos/trending?region_code=${regionCode}&max_results=${maxResults}`;
    if (categoryId) url += `&category_id=${categoryId}`;
    return api.get(url);
  },
  getCategories: (regionCode = 'PE') =>
    api.get(`/videos/categories?region_code=${regionCode}`),
  getTrendingByCountry: (regionCode, maxResults = 50) =>
    api.get(`/videos/trending/country/${regionCode}?max_results=${maxResults}`),
};
