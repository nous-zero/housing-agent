import React, { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Link } from 'react-router-dom';
import AnnouncementList from './pages/AnnouncementList';
import AnnouncementDetail from './pages/AnnouncementDetail';
import Login from './pages/Login';
import Register from './pages/Register';
import Profile from './pages/Profile';
import Recommendations from './pages/Recommendations';
import ProfileFormExtended from './pages/ProfileFormExtended';
import './App.css';

function Navigation() {
  const [user, setUser] = useState(null);

  useEffect(() => {
    try {
      const savedUser = localStorage.getItem('user');
      // savedUser가 존재하고, "undefined" 문자열이 아닐 때만 파싱
      if (savedUser && savedUser !== 'undefined' && savedUser !== 'null') {
        setUser(JSON.parse(savedUser));
      }
    } catch (error) {
      console.error('사용자 정보 로드 실패:', error);
      // 잘못된 데이터 정리
      localStorage.removeItem('user');
    }
  }, []);

  const handleLogout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    setUser(null);
    window.location.href = '/';
  };

  return (
    <nav className="navbar">
      <Link to="/" className="logo">🏠 청약 에이전트</Link>
      <div className="nav-links">
        <Link to="/">공고 목록</Link>
        {user ? (
          <>
            <Link to="/recommendations">AI 추천</Link>
            <Link to="/profile">내 프로필</Link>
            <Link to="/profile/edit">프로필 수정</Link>
            <span className="user-name">{user.name}님</span>
            <button onClick={handleLogout} className="nav-btn">로그아웃</button>
          </>
        ) : (
          <>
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
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />
            <Route path="/profile" element={<Profile />} />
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
