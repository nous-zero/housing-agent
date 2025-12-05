import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { getAnnouncements } from '../services/api';
import '../styles/AnnouncementList.css';

function AnnouncementList() {
  const [announcements, setAnnouncements] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [filters, setFilters] = useState({
    page: 1,
    size: 20,
    rental_type: '',
    region_sido: '',
    status: ''
  });
  const [totalCount, setTotalCount] = useState(0);

  const rentalTypes = ['국민임대', '행복주택', '공공임대', '영구임대', '전세임대', '공공분양'];
  const regions = ['서울특별시', '부산광역시', '대구광역시', '인천광역시', '광주광역시', 
                   '대전광역시', '울산광역시', '세종특별자치시', '경기도', '강원특별자치도',
                   '충청북도', '충청남도', '전라북도', '전라남도', '경상북도', '경상남도', '제주특별자치도'];

  useEffect(() => {
    fetchAnnouncements();
  }, [filters]);

  const fetchAnnouncements = async () => {
    try {
      setLoading(true);
      const params = {};
      Object.keys(filters).forEach(key => {
        if (filters[key]) params[key] = filters[key];
      });
      const data = await getAnnouncements(params);
      setAnnouncements(data.items);
      setTotalCount(data.total);
    } catch (err) {
      setError('공고를 불러오는데 실패했습니다.');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleFilterChange = (e) => {
    const { name, value } = e.target;
    setFilters(prev => ({ ...prev, [name]: value, page: 1 }));
  };

  const formatDate = (dateStr) => {
    if (!dateStr) return '-';
    return dateStr;
  };

  const isDeadlineSoon = (endDate) => {
    if (!endDate) return false;
    const end = new Date(endDate);
    const today = new Date();
    const diffDays = Math.ceil((end - today) / (1000 * 60 * 60 * 24));
    return diffDays <= 7 && diffDays >= 0;
  };

  if (loading) return <div className="loading">로딩 중...</div>;
  if (error) return <div className="error">{error}</div>;

  return (
    <div className="announcement-list">
      <h1>🏠 공공주택 청약 공고</h1>
      
      <div className="filters">
        <select name="rental_type" value={filters.rental_type} onChange={handleFilterChange}>
          <option value="">전체 유형</option>
          {rentalTypes.map(type => (
            <option key={type} value={type}>{type}</option>
          ))}
        </select>

        <select name="region_sido" value={filters.region_sido} onChange={handleFilterChange}>
          <option value="">전체 지역</option>
          {regions.map(region => (
            <option key={region} value={region}>{region}</option>
          ))}
        </select>

        <select name="status" value={filters.status} onChange={handleFilterChange}>
          <option value="">전체 상태</option>
          <option value="active">접수중</option>
          <option value="closed">마감</option>
        </select>
      </div>

      <div className="result-info">
        총 <strong>{totalCount}</strong>개의 공고
      </div>

      <div className="announcement-cards">
        {announcements.map(item => (
          <Link to={`/announcements/${item.id}`} key={item.id} className="card">
            <div className="card-header">
              <span className={`badge ${item.rental_type?.replace(/\s/g, '')}`}>
                {item.rental_type}
              </span>
              {isDeadlineSoon(item.apply_end_date) && (
                <span className="badge deadline">마감임박</span>
              )}
            </div>
            <h3 className="card-title">{item.title}</h3>
            <div className="card-info">
              <p>📍 {item.region_sido} {item.region_sigungu}</p>
              <p>📅 {formatDate(item.apply_start_date)} ~ {formatDate(item.apply_end_date)}</p>
            </div>
          </Link>
        ))}
      </div>

      {announcements.length === 0 && (
        <div className="no-results">검색 결과가 없습니다.</div>
      )}

      <div className="pagination">
        <button 
          disabled={filters.page <= 1}
          onClick={() => setFilters(prev => ({ ...prev, page: prev.page - 1 }))}
        >
          이전
        </button>
        <span>페이지 {filters.page}</span>
        <button 
          disabled={announcements.length < filters.size}
          onClick={() => setFilters(prev => ({ ...prev, page: prev.page + 1 }))}
        >
          다음
        </button>
      </div>
    </div>
  );
}

export default AnnouncementList;