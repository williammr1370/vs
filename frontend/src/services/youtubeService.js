import axios from 'axios';

const API_BASE_URL = 'http://localhost:8000/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const youtubeService = {
  // Obtener videos de un canal
  getChannelVideos: (channelId) => api.get(`/videos/channel/${channelId}`),
  
  // Obtener estadísticas de un video
  getVideoStats: (videoId) => api.get(`/videos/stats/${videoId}`),
  
  // Disparar actualización en segundo plano
  triggerUpdate: (channelId) => api.post(`/videos/fetch-and-store/${channelId}`),
};
