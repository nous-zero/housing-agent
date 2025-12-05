import axios from 'axios';

const API_BASE_URL = 'http://localhost:8000/api/v1';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const getAnnouncements = async (params = {}) => {
  const response = await api.get('/announcements', { params });
  return response.data;
};

export const getAnnouncementDetail = async (id) => {
  const response = await api.get('/announcements/' + id);
  return response.data;
};

export const register = async (userData) => {
  const response = await api.post('/auth/register', userData);
  return response.data;
};

export const login = async (credentials) => {
  const response = await api.post('/auth/login', credentials);
  return response.data;
};

export default api;

// AI 자격 분석
export const analyzeEligibility = async (profile, announcementId) => {
  const response = await api.post('/ai/analyze', {
    profile: profile,
    announcement_id: announcementId
  });
  return response.data;
};

// AI 맞춤 추천
export const getRecommendations = async (profile, limit = 5) => {
  const response = await api.post('/ai/recommend', {
    profile: profile,
    limit: limit
  });
  return response.data;
};