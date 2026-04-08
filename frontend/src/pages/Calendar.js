/**
 * Calendar.js
 * 청약 일정 캘린더 페이지
 * 
 * 작성일: 2025-12-15
 * 기능: 공고 마감일 캘린더 표시, 일정별 공고 목록
 * 
 * 저장 경로: C:\Project\housing-agent\frontend\src\pages\Calendar.js
 */

import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import '../styles/Calendar.css';

const API_BASE = 'http://localhost:8000/api/v1';

function Calendar() {
  const [currentDate, setCurrentDate] = useState(new Date());
  const [announcements, setAnnouncements] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedDate, setSelectedDate] = useState(null);

  useEffect(() => {
    fetchAnnouncements();
  }, [currentDate]);

  const fetchAnnouncements = async () => {
    try {
      setLoading(true);
      const response = await fetch(`${API_BASE}/announcements?size=200`);
      if (response.ok) {
        const data = await response.json();
        setAnnouncements(data.items || []);
      }
    } catch (error) {
      console.error('공고 로드 실패:', error);
    } finally {
      setLoading(false);
    }
  };

  // 현재 월의 날짜 배열 생성
  const getDaysInMonth = () => {
    const year = currentDate.getFullYear();
    const month = currentDate.getMonth();
    
    const firstDay = new Date(year, month, 1);
    const lastDay = new Date(year, month + 1, 0);
    
    const days = [];
    
    // 이전 달 날짜 (빈 칸)
    for (let i = 0; i < firstDay.getDay(); i++) {
      days.push({ day: null, date: null });
    }
    
    // 현재 달 날짜
    for (let i = 1; i <= lastDay.getDate(); i++) {
      const date = new Date(year, month, i);
      days.push({ day: i, date: date });
    }
    
    return days;
  };

  // 특정 날짜의 공고 목록
  const getAnnouncementsForDate = (date) => {
    if (!date) return [];
    
    const dateStr = formatDateToString(date);
    
    return announcements.filter(ann => {
      // 마감일 기준
      if (ann.apply_end_date === dateStr) return true;
      // 시작일 기준
      if (ann.apply_start_date === dateStr) return true;
      return false;
    });
  };

  // 날짜를 YYYY-MM-DD 형식으로 변환
  const formatDateToString = (date) => {
    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, '0');
    const day = String(date.getDate()).padStart(2, '0');
    return `${year}-${month}-${day}`;
  };

  // 이전/다음 달 이동
  const goToPrevMonth = () => {
    setCurrentDate(new Date(currentDate.getFullYear(), currentDate.getMonth() - 1, 1));
    setSelectedDate(null);
  };

  const goToNextMonth = () => {
    setCurrentDate(new Date(currentDate.getFullYear(), currentDate.getMonth() + 1, 1));
    setSelectedDate(null);
  };

  const goToToday = () => {
    setCurrentDate(new Date());
    setSelectedDate(new Date());
  };

  // 날짜 클릭
  const handleDateClick = (date) => {
    if (date) {
      setSelectedDate(date);
    }
  };

  // 오늘인지 확인
  const isToday = (date) => {
    if (!date) return false;
    const today = new Date();
    return date.getDate() === today.getDate() &&
           date.getMonth() === today.getMonth() &&
           date.getFullYear() === today.getFullYear();
  };

  // 선택된 날짜인지 확인
  const isSelected = (date) => {
    if (!date || !selectedDate) return false;
    return date.getDate() === selectedDate.getDate() &&
           date.getMonth() === selectedDate.getMonth() &&
           date.getFullYear() === selectedDate.getFullYear();
  };

  // 해당 날짜에 공고가 있는지 확인
  const hasAnnouncements = (date) => {
    return getAnnouncementsForDate(date).length > 0;
  };

  // 마감일인 공고가 있는지 확인
  const hasDeadline = (date) => {
    if (!date) return false;
    const dateStr = formatDateToString(date);
    return announcements.some(ann => ann.apply_end_date === dateStr);
  };

  const days = getDaysInMonth();
  const weekDays = ['일', '월', '화', '수', '목', '금', '토'];
  const monthNames = ['1월', '2월', '3월', '4월', '5월', '6월', '7월', '8월', '9월', '10월', '11월', '12월'];

  const selectedAnnouncements = selectedDate ? getAnnouncementsForDate(selectedDate) : [];

  return (
    <div className="calendar-page">
      <h1>📅 청약 일정 캘린더</h1>
      
      {/* 캘린더 헤더 */}
      <div className="calendar-header">
        <button onClick={goToPrevMonth} className="nav-btn">◀ 이전</button>
        <div className="current-month">
          <span className="year">{currentDate.getFullYear()}년</span>
          <span className="month">{monthNames[currentDate.getMonth()]}</span>
        </div>
        <button onClick={goToNextMonth} className="nav-btn">다음 ▶</button>
      </div>

      <button onClick={goToToday} className="today-btn">오늘</button>

      {/* 범례 */}
      <div className="legend">
        <span className="legend-item">
          <span className="dot deadline"></span> 마감일
        </span>
        <span className="legend-item">
          <span className="dot start"></span> 접수 시작
        </span>
      </div>

      {loading ? (
        <div className="loading">로딩 중...</div>
      ) : (
        <>
          {/* 캘린더 */}
          <div className="calendar">
            {/* 요일 헤더 */}
            <div className="calendar-weekdays">
              {weekDays.map(day => (
                <div key={day} className={`weekday ${day === '일' ? 'sunday' : ''} ${day === '토' ? 'saturday' : ''}`}>
                  {day}
                </div>
              ))}
            </div>

            {/* 날짜 */}
            <div className="calendar-days">
              {days.map((item, index) => (
                <div
                  key={index}
                  className={`calendar-day 
                    ${!item.day ? 'empty' : ''} 
                    ${isToday(item.date) ? 'today' : ''} 
                    ${isSelected(item.date) ? 'selected' : ''}
                    ${hasAnnouncements(item.date) ? 'has-events' : ''}
                    ${index % 7 === 0 ? 'sunday' : ''}
                    ${index % 7 === 6 ? 'saturday' : ''}
                  `}
                  onClick={() => handleDateClick(item.date)}
                >
                  {item.day && (
                    <>
                      <span className="day-number">{item.day}</span>
                      {hasDeadline(item.date) && <span className="event-dot deadline"></span>}
                      {hasAnnouncements(item.date) && !hasDeadline(item.date) && (
                        <span className="event-dot start"></span>
                      )}
                      {getAnnouncementsForDate(item.date).length > 0 && (
                        <span className="event-count">{getAnnouncementsForDate(item.date).length}</span>
                      )}
                    </>
                  )}
                </div>
              ))}
            </div>
          </div>

          {/* 선택된 날짜의 공고 목록 */}
          {selectedDate && (
            <div className="selected-date-info">
              <h2>
                📋 {selectedDate.getMonth() + 1}월 {selectedDate.getDate()}일 일정
              </h2>
              
              {selectedAnnouncements.length > 0 ? (
                <div className="event-list">
                  {selectedAnnouncements.map(ann => (
                    <Link to={`/announcements/${ann.id}`} key={ann.id} className="event-card">
                      <div className="event-header">
                        <span className={`badge ${ann.rental_type}`}>
                          {ann.rental_type || '기타'}
                        </span>
                        {ann.apply_end_date === formatDateToString(selectedDate) && (
                          <span className="badge deadline">마감일</span>
                        )}
                        {ann.apply_start_date === formatDateToString(selectedDate) && (
                          <span className="badge start">접수시작</span>
                        )}
                      </div>
                      <h3>{ann.title}</h3>
                      <p>📍 {ann.region_sido} {ann.region_sigungu}</p>
                      <p>📅 {ann.apply_start_date} ~ {ann.apply_end_date}</p>
                    </Link>
                  ))}
                </div>
              ) : (
                <p className="no-events">이 날짜에 예정된 일정이 없습니다.</p>
              )}
            </div>
          )}

          {/* 이번 달 마감 임박 공고 */}
          <div className="upcoming-deadlines">
            <h2>⏰ 이번 달 마감 임박</h2>
            <div className="deadline-list">
              {announcements
                .filter(ann => {
                  if (!ann.apply_end_date) return false;
                  const endDate = new Date(ann.apply_end_date);
                  const today = new Date();
                  const diffDays = Math.ceil((endDate - today) / (1000 * 60 * 60 * 24));
                  return diffDays >= 0 && diffDays <= 14;
                })
                .sort((a, b) => new Date(a.apply_end_date) - new Date(b.apply_end_date))
                .slice(0, 5)
                .map(ann => {
                  const endDate = new Date(ann.apply_end_date);
                  const today = new Date();
                  const diffDays = Math.ceil((endDate - today) / (1000 * 60 * 60 * 24));
                  
                  return (
                    <Link to={`/announcements/${ann.id}`} key={ann.id} className="deadline-card">
                      <div className="d-day">D-{diffDays}</div>
                      <div className="deadline-info">
                        <span className={`badge small ${ann.rental_type}`}>{ann.rental_type}</span>
                        <h4>{ann.title}</h4>
                        <p>마감: {ann.apply_end_date}</p>
                      </div>
                    </Link>
                  );
                })}
              {announcements.filter(ann => {
                if (!ann.apply_end_date) return false;
                const endDate = new Date(ann.apply_end_date);
                const today = new Date();
                const diffDays = Math.ceil((endDate - today) / (1000 * 60 * 60 * 24));
                return diffDays >= 0 && diffDays <= 14;
              }).length === 0 && (
                <p className="no-deadlines">2주 내 마감되는 공고가 없습니다.</p>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}

export default Calendar;
