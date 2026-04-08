/**
 * App.js
 * 메인 앱 컴포넌트
 * 
 * 수정일: 2025-12-16
 * 수정내용: 
 * - 알림 페이지 추가
 * - 네비게이션에 알림 아이콘 + 배지 추가
 */

import React, { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Link } from 'react-router-dom';
import AnnouncementList from './pages/AnnouncementList';
import AnnouncementDetail from './pages/AnnouncementDetail';
import Login from './pages/Login';
import Register from './pages/Register';
import Recommendations from './pages/Recommendations';
import ProfileFormExtended from './pages/ProfileFormExtended';
import Calendar from './pages/Calendar';
import Favorites from './pages/Favorites';
import Notifications, { getUnreadNotificationCount } from './pages/Notifications';
import './App.css';

function Navigation() {
  const [user, setUser] = useState(null);
  const [notificationCount, setNotificationCount] = useState(0);

  useEffect(() => {
    try {
      const savedUser = localStorage.getItem('user');
      if (savedUser && savedUser !== 'undefined' && savedUser !== 'null') {
        setUser(JSON.parse(savedUser));
      }
    } catch (error) {
      console.error('사용자 정보 로드 실패:', error);
      localStorage.removeItem('user');
    }
    
    // 알림 개수 로드
    updateNotificationCount();
    
    // 주기적으로 알림 개수 업데이트 (30초마다)
    const interval = setInterval(updateNotificationCount, 30000);
    
    // localStorage 변경 감지
    window.addEventListener('storage', updateNotificationCount);
    
    return () => {
      clearInterval(interval);
      window.removeEventListener('storage', updateNotificationCount);
    };
  }, []);

  const updateNotificationCount = () => {
    const count = getUnreadNotificationCount();
    setNotificationCount(count);
  };

  const handleLogout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    localStorage.removeItem('my_phone');
    setUser(null);
    window.location.href = '/';
  };

  return (
    <nav className="navbar">
      <Link to="/" className="logo">🏠 청약 에이전트</Link>
      <div className="nav-links">
        <Link to="/">공고 목록</Link>
        <Link to="/calendar">📅 일정</Link>
        <Link to="/favorites">❤️ 관심</Link>
        <Link to="/notifications" className="notification-link">
          🔔
          {notificationCount > 0 && (
            <span className="notification-badge">{notificationCount > 9 ? '9+' : notificationCount}</span>
          )}
        </Link>
        {user ? (
          <>
            <Link to="/recommendations">AI 추천</Link>
            <Link to="/profile">내 프로필</Link>
            <span className="user-name">{user.name}님</span>
            <button onClick={handleLogout} className="nav-btn">로그아웃</button>
          </>
        ) : (
          <>
            <Link to="/recommendations">AI 추천</Link>
            <Link to="/profile">프로필</Link>
            <Link to="/login">로그인</Link>
            <Link to="/register" className="register-link">회원가입</Link>
          </>
        )}
      </div>
    </nav>
  );
}

function App() {
  return (
    <Router>
      <div className="App">
        <Navigation />

        <main className="main-content">
          <Routes>
            <Route path="/" element={<AnnouncementList />} />
            <Route path="/announcements/:id" element={<AnnouncementDetail />} />
            <Route path="/calendar" element={<Calendar />} />
            <Route path="/favorites" element={<Favorites />} />
            <Route path="/notifications" element={<Notifications />} />
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />
            <Route path="/profile" element={<ProfileFormExtended />} />
            <Route path="/profile/edit" element={<ProfileFormExtended />} />
            <Route path="/profile/edit/:id" element={<ProfileFormExtended />} />
            <Route path="/recommendations" element={<Recommendations />} />
          </Routes>
        </main>

        <footer className="footer">
          <p>© 2025 청약 에이전트 - 공공주택 청약 정보 서비스</p>
        </footer>
      </div>
    </Router>
  );
}

export default App;
