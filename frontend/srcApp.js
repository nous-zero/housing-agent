import React from 'react';
import { BrowserRouter as Router, Routes, Route, Link } from 'react-router-dom';
import AnnouncementList from './pages/AnnouncementList';
import AnnouncementDetail from './pages/AnnouncementDetail';
import './App.css';

function App() {
  return (
    <Router>
      <div className="App">
        <nav className="navbar">
          <Link to="/" className="logo">🏠 청약 에이전트</Link>
          <div className="nav-links">
            <Link to="/">공고 목록</Link>
          </div>
        </nav>

        <main className="main-content">
          <Routes>
            <Route path="/" element={<AnnouncementList />} />
            <Route path="/announcements/:id" element={<AnnouncementDetail />} />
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