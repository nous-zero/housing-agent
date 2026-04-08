/**
 * Favorites.js
 * 즐겨찾기(관심 공고) 목록 페이지
 * 
 * 작성일: 2025-12-15
 * 기능: localStorage에 저장된 즐겨찾기 공고 목록 표시
 * 
 * 저장 경로: C:\Project\housing-agent\frontend\src\pages\Favorites.js
 */

import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import '../styles/Favorites.css';

// 즐겨찾기 관련 유틸 함수
const getFavorites = () => {
  try {
    const saved = localStorage.getItem('favorites');
    if (saved && saved !== 'undefined') {
      return JSON.parse(saved);
    }
  } catch (e) {
    console.error('즐겨찾기 로드 실패:', e);
  }
  return [];
};

const saveFavorites = (favorites) => {
  localStorage.setItem('favorites', JSON.stringify(favorites));
};

function Favorites() {
  const [favorites, setFavorites] = useState([]);
  const [sortBy, setSortBy] = useState('added_at'); // added_at, apply_end_date

  useEffect(() => {
    loadFavorites();
  }, []);

  const loadFavorites = () => {
    const saved = getFavorites();
    setFavorites(saved);
  };

  const removeFavorite = (id) => {
    const newFavorites = favorites.filter(fav => fav.id !== id);
    saveFavorites(newFavorites);
    setFavorites(newFavorites);
  };

  const clearAllFavorites = () => {
    if (window.confirm('모든 즐겨찾기를 삭제하시겠습니까?')) {
      saveFavorites([]);
      setFavorites([]);
    }
  };

  // 정렬
  const sortedFavorites = [...favorites].sort((a, b) => {
    if (sortBy === 'added_at') {
      return new Date(b.added_at) - new Date(a.added_at);
    } else if (sortBy === 'apply_end_date') {
      if (!a.apply_end_date) return 1;
      if (!b.apply_end_date) return -1;
      return new Date(a.apply_end_date) - new Date(b.apply_end_date);
    }
    return 0;
  });

  // D-day 계산
  const getDaysLeft = (endDate) => {
    if (!endDate) return null;
    const end = new Date(endDate);
    const today = new Date();
    const diffDays = Math.ceil((end - today) / (1000 * 60 * 60 * 24));
    return diffDays;
  };

  // 마감 상태
  const getDeadlineStatus = (endDate) => {
    const daysLeft = getDaysLeft(endDate);
    if (daysLeft === null) return null;
    if (daysLeft < 0) return 'expired';
    if (daysLeft <= 3) return 'urgent';
    if (daysLeft <= 7) return 'soon';
    return 'normal';
  };

  return (
    <div className="favorites-page">
      <h1>❤️ 관심 공고</h1>
      
      <div className="favorites-header">
        <div className="count">
          총 <strong>{favorites.length}</strong>개의 관심 공고
        </div>
        
        <div className="actions">
          <select value={sortBy} onChange={(e) => setSortBy(e.target.value)}>
            <option value="added_at">저장순</option>
            <option value="apply_end_date">마감순</option>
          </select>
          
          {favorites.length > 0 && (
            <button onClick={clearAllFavorites} className="clear-btn">
              전체 삭제
            </button>
          )}
        </div>
      </div>

      {favorites.length === 0 ? (
        <div className="empty-state">
          <div className="empty-icon">🤍</div>
          <h2>저장된 공고가 없습니다</h2>
          <p>관심 있는 공고의 ❤️ 버튼을 눌러 저장하세요</p>
          <Link to="/" className="browse-btn">공고 둘러보기</Link>
        </div>
      ) : (
        <div className="favorites-list">
          {sortedFavorites.map(item => {
            const daysLeft = getDaysLeft(item.apply_end_date);
            const status = getDeadlineStatus(item.apply_end_date);
            
            return (
              <div key={item.id} className={`favorite-card ${status}`}>
                <div className="card-main">
                  <Link to={`/announcements/${item.id}`} className="card-link">
                    <div className="card-badges">
                      <span className={`badge ${item.rental_type}`}>
                        {item.rental_type || '기타'}
                      </span>
                      {status === 'expired' && (
                        <span className="badge expired">마감됨</span>
                      )}
                      {status === 'urgent' && (
                        <span className="badge urgent">D-{daysLeft}</span>
                      )}
                      {status === 'soon' && (
                        <span className="badge soon">D-{daysLeft}</span>
                      )}
                    </div>
                    <h3>{item.title}</h3>
                    <div className="card-info">
                      <p>📍 {item.region_sido} {item.region_sigungu}</p>
                      <p>📅 마감: {item.apply_end_date || '미정'}</p>
                    </div>
                  </Link>
                </div>
                
                <button 
                  onClick={() => removeFavorite(item.id)}
                  className="remove-btn"
                  title="즐겨찾기 해제"
                >
                  ✕
                </button>
              </div>
            );
          })}
        </div>
      )}

      {/* 마감 임박 알림 */}
      {favorites.some(f => getDeadlineStatus(f.apply_end_date) === 'urgent') && (
        <div className="urgent-notice">
          ⚠️ <strong>{favorites.filter(f => getDeadlineStatus(f.apply_end_date) === 'urgent').length}개</strong>의 공고가 3일 이내 마감됩니다!
        </div>
      )}
    </div>
  );
}

export default Favorites;
