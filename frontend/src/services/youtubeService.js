// frontend/src/services/youtubeService.js
import axios from 'axios';

// 👇 Usa la variable de entorno que configurarás en Vercel
const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const youtubeService = {
  getChannelVideos: (channelId) => api.get(`/videos/channel/${channelId}`),
  getVideoStats: (videoId) => api.get(`/videos/stats/${videoId}`),
  triggerUpdate: (channelId) => api.post(`/videos/fetch-and-store/${channelId}`),
};
