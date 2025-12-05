import axios from 'axios';

const API_BASE_URL = 'http://localhost:8000/api/v1';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// 공고 목록 조회
export const getAnnouncements = async (params = {}) => {
  const response = await api.get('/announcements', { params });
  return response.data;
};

// 공고 상세 조회
export const getAnnouncementDetail = async (id) => {
  const response = await api.get(`/announcements/${id}`);
  return response.data;
};

// 회원가입
export const register = async (userData) => {
  const response = await api.post('/auth/register', userData);
  return response.data;
};

// 로그인
export const login = async (credentials) => {
  const response = await api.post('/auth/login', credentials);
  return response.data;
};

export default api;