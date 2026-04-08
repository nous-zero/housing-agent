/**
 * Notifications.js
 * 알림 페이지 - 마감 임박 공고 표시
 * 
 * 생성일: 2025-12-16
 * 기능:
 * - 관심 공고 중 마감 임박 (D-7) 표시
 * - 마감일 기준 정렬
 * - 알림 확인 표시
 */

import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import '../styles/Notifications.css';

// 즐겨찾기(관심 공고) 가져오기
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

// D-Day 계산
const calculateDDay = (endDateStr) => {
  if (!endDateStr) return null;
  
  try {
    const today = new Date();
    today.setHours(0, 0, 0, 0);
    
    const endDate = new Date(endDateStr);
    endDate.setHours(0, 0, 0, 0);
    
    const diffTime = endDate - today;
    const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));
    
    return diffDays;
  } catch {
    return null;
  }
};

// D-Day 텍스트 포맷
const formatDDay = (dDay) => {
  if (dDay === null) return '마감일 미정';
  if (dDay < 0) return '마감됨';
  if (dDay === 0) return 'D-Day';
  return `D-${dDay}`;
};

// D-Day 색상
const getDDayColor = (dDay) => {
  if (dDay === null) return '#6b7280';
  if (dDay < 0) return '#9ca3af';
  if (dDay <= 1) return '#dc2626';  // 빨강 (오늘, 내일)
  if (dDay <= 3) return '#f59e0b';  // 주황 (3일 이내)
  if (dDay <= 7) return '#eab308';  // 노랑 (7일 이내)
  return '#10b981';  // 초록 (여유)
};

function Notifications() {
  const [notifications, setNotifications] = useState([]);
  const [readNotifications, setReadNotifications] = useState([]);

  useEffect(() => {
    loadNotifications();
    loadReadStatus();
  }, []);

  // 알림 로드 (관심 공고 중 마감 임박)
  const loadNotifications = () => {
    const favorites = getFavorites();
    
    // 마감일 기준으로 알림 생성
    const alerts = favorites
      .map(fav => {
        const dDay = calculateDDay(fav.apply_end_date);
        return {
          ...fav,
          dDay,
          dDayText: formatDDay(dDay),
          dDayColor: getDDayColor(dDay),
          isUrgent: dDay !== null && dDay >= 0 && dDay <= 3,
          isExpired: dDay !== null && dDay < 0
        };
      })
      .filter(fav => fav.dDay !== null)  // 마감일이 있는 것만
      .sort((a, b) => {
        // 마감 임박 순 정렬
        if (a.dDay < 0 && b.dDay >= 0) return 1;
        if (a.dDay >= 0 && b.dDay < 0) return -1;
        return a.dDay - b.dDay;
      });
    
    setNotifications(alerts);
  };

  // 읽음 상태 로드
  const loadReadStatus = () => {
    try {
      const saved = localStorage.getItem('readNotifications');
      if (saved) {
        setReadNotifications(JSON.parse(saved));
      }
    } catch (e) {
      console.error('읽음 상태 로드 실패:', e);
    }
  };

  // 알림 읽음 처리
  const markAsRead = (id) => {
    const newReadList = [...readNotifications, id];
    setReadNotifications(newReadList);
    localStorage.setItem('readNotifications', JSON.stringify(newReadList));
  };

  // 모두 읽음 처리
  const markAllAsRead = () => {
    const allIds = notifications.map(n => n.id);
    setReadNotifications(allIds);
    localStorage.setItem('readNotifications', JSON.stringify(allIds));
  };

  // 읽지 않은 알림 개수
  const unreadCount = notifications.filter(n => 
    !readNotifications.includes(n.id) && !n.isExpired
  ).length;

  // 긴급 알림 (D-3 이내)
  const urgentNotifications = notifications.filter(n => n.isUrgent && !n.isExpired);
  
  // 일반 알림
  const normalNotifications = notifications.filter(n => !n.isUrgent && !n.isExpired);
  
  // 마감된 공고
  const expiredNotifications = notifications.filter(n => n.isExpired);

  return (
    <div className="notifications-container">
      <div className="notifications-header">
        <h1>🔔 알림</h1>
        {unreadCount > 0 && (
          <button onClick={markAllAsRead} className="mark-all-read-btn">
            모두 읽음 처리
          </button>
        )}
      </div>

      <p className="page-desc">
        관심 공고의 마감일을 알려드립니다.
      </p>

      {notifications.length === 0 ? (
        <div className="no-notifications">
          <p>📭 알림이 없습니다.</p>
          <p className="sub-text">관심 공고를 추가하면 마감일 알림을 받을 수 있습니다.</p>
          <Link to="/favorites" className="btn-link">관심 공고 보기 →</Link>
        </div>
      ) : (
        <>
          {/* 긴급 알림 (D-3 이내) */}
          {urgentNotifications.length > 0 && (
            <div className="notification-section urgent">
              <h2>🚨 긴급 (마감 3일 이내)</h2>
              <div className="notification-list">
                {urgentNotifications.map(notification => (
                  <Link
                    to={`/announcements/${notification.id}`}
                    key={notification.id}
                    className={`notification-card urgent ${readNotifications.includes(notification.id) ? 'read' : 'unread'}`}
                    onClick={() => markAsRead(notification.id)}
                  >
                    <div className="notification-badge" style={{ backgroundColor: notification.dDayColor }}>
                      {notification.dDayText}
                    </div>
                    <div className="notification-content">
                      <span className="rental-type">{notification.rental_type}</span>
                      <h3>{notification.title}</h3>
                      <p className="region">
                        📍 {notification.region_sido} {notification.region_sigungu || ''}
                      </p>
                      <p className="end-date">
                        마감: {notification.apply_end_date}
                      </p>
                    </div>
                    {!readNotifications.includes(notification.id) && (
                      <span className="unread-dot"></span>
                    )}
                  </Link>
                ))}
              </div>
            </div>
          )}

          {/* 일반 알림 */}
          {normalNotifications.length > 0 && (
            <div className="notification-section normal">
              <h2>📋 예정된 마감</h2>
              <div className="notification-list">
                {normalNotifications.map(notification => (
                  <Link
                    to={`/announcements/${notification.id}`}
                    key={notification.id}
                    className={`notification-card ${readNotifications.includes(notification.id) ? 'read' : 'unread'}`}
                    onClick={() => markAsRead(notification.id)}
                  >
                    <div className="notification-badge" style={{ backgroundColor: notification.dDayColor }}>
                      {notification.dDayText}
                    </div>
                    <div className="notification-content">
                      <span className="rental-type">{notification.rental_type}</span>
                      <h3>{notification.title}</h3>
                      <p className="region">
                        📍 {notification.region_sido} {notification.region_sigungu || ''}
                      </p>
                      <p className="end-date">
                        마감: {notification.apply_end_date}
                      </p>
                    </div>
                    {!readNotifications.includes(notification.id) && (
                      <span className="unread-dot"></span>
                    )}
                  </Link>
                ))}
              </div>
            </div>
          )}

          {/* 마감된 공고 */}
          {expiredNotifications.length > 0 && (
            <div className="notification-section expired">
              <h2>⏰ 마감된 공고</h2>
              <div className="notification-list">
                {expiredNotifications.map(notification => (
                  <Link
                    to={`/announcements/${notification.id}`}
                    key={notification.id}
                    className="notification-card expired"
                  >
                    <div className="notification-badge expired">
                      마감
                    </div>
                    <div className="notification-content">
                      <span className="rental-type">{notification.rental_type}</span>
                      <h3>{notification.title}</h3>
                      <p className="region">
                        📍 {notification.region_sido} {notification.region_sigungu || ''}
                      </p>
                    </div>
                  </Link>
                ))}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}

// 읽지 않은 알림 개수 반환 함수 (외부에서 사용)
export const getUnreadNotificationCount = () => {
  const favorites = getFavorites();
  let readNotifications = [];
  
  try {
    const saved = localStorage.getItem('readNotifications');
    if (saved) {
      readNotifications = JSON.parse(saved);
    }
  } catch (e) {}
  
  const urgentCount = favorites.filter(fav => {
    const dDay = calculateDDay(fav.apply_end_date);
    return dDay !== null && dDay >= 0 && dDay <= 7 && !readNotifications.includes(fav.id);
  }).length;
  
  return urgentCount;
};

export default Notifications;
