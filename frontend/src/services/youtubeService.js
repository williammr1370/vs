// frontend/src/services/youtubeService.js
import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api';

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
  getChannelVideosWithMetrics: (channelId, startDate = '2026-06-01') => 
    api.get(`/videos/channel/${channelId}/videos?start_date=${startDate}`),
  deleteChannel: (channelId) => api.delete(`/videos/channels/${channelId}`),
  
  // ========== NUEVA VISTA (Tendencias de YouTube) ==========
  getTrendingVideos: (regionCode = 'PE', categoryId = null, maxResults = 50) => {
    let url = `/videos/trending?region_code=${regionCode}&max_results=${maxResults}`;
    if (categoryId) url += `&category_id=${categoryId}`;
    return api.get(url);
  },
  getCategories: () => api.get('/videos/categories'),
  getTrendingByCountry: (regionCode) => 
    api.get(`/videos/trending/country/${regionCode}`),
};
