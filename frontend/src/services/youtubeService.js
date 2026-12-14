// frontend/src/services/youtubeService.js
import axios from 'axios';

const API_BASE_URL = process.env.NODE_ENV === 'production'
  ? '/api'
  : process.env.REACT_APP_API_URL || 'http://localhost:8000/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const youtubeService = {
  searchSongVideos: (artist, song) => api.get('/videos/search', {
    params: { artist, song }, timeout: 25000,
  }),

  // ========== VISTA ACTUAL (Canales Monitoreados) ==========
  getMonitoredChannels: () => api.get('/videos/channels/monitored'),
  addChannels: (data) => api.post('/videos/channels/add', data),
  addTrendingChannels: (channels) => api.post('/videos/channels/add-trending', { channels }),
  fetchAllChannels: () => api.post('/videos/channels/fetch-all'),
  getChannelVideosWithMetrics: (channelId, publishedAfter) =>
    api.get(`/videos/channel/${encodeURIComponent(channelId)}/videos`, {
      params: publishedAfter ? { start_date: publishedAfter } : {},
    }),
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
