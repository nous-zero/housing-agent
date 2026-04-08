/**
 * AnnouncementList.js
 * 공고 목록 페이지
 * 
 * 수정일: 2025-12-15
 * 수정내용: 
 * - 제목 검색 기능 추가
 * - 시군구 필터 추가
 * - UI 개선
 */

import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { getAnnouncements } from '../services/api';
import '../styles/AnnouncementList.css';

function AnnouncementList() {
  const [announcements, setAnnouncements] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [searchKeyword, setSearchKeyword] = useState('');
  const [filters, setFilters] = useState({
    page: 1,
    size: 20,
    rental_type: '',
    region_sido: '',
    region_sigungu: '',
    status: ''
  });
  const [totalCount, setTotalCount] = useState(0);

  const rentalTypes = ['국민임대', '행복주택', '공공임대', '영구임대', '전세임대', '공공분양', '분양주택', '매입임대'];
  
  const regions = ['서울특별시', '부산광역시', '대구광역시', '인천광역시', '광주광역시', 
                   '대전광역시', '울산광역시', '세종특별자치시', '경기도', '강원특별자치도',
                   '충청북도', '충청남도', '전북특별자치도', '전라남도', '경상북도', '경상남도', '제주특별자치도'];

  // 시군구 매핑
  const sigunguMap = {
    '서울특별시': ['강남구', '강동구', '강북구', '강서구', '관악구', '광진구', '구로구', '금천구', '노원구', '도봉구', '동대문구', '동작구', '마포구', '서대문구', '서초구', '성동구', '성북구', '송파구', '양천구', '영등포구', '용산구', '은평구', '종로구', '중구', '중랑구'],
    '부산광역시': ['강서구', '금정구', '기장군', '남구', '동구', '동래구', '부산진구', '북구', '사상구', '사하구', '서구', '수영구', '연제구', '영도구', '중구', '해운대구'],
    '대구광역시': ['남구', '달서구', '달성군', '동구', '북구', '서구', '수성구', '중구'],
    '인천광역시': ['강화군', '계양구', '남동구', '동구', '미추홀구', '부평구', '서구', '연수구', '옹진군', '중구'],
    '광주광역시': ['광산구', '남구', '동구', '북구', '서구'],
    '대전광역시': ['대덕구', '동구', '서구', '유성구', '중구'],
    '울산광역시': ['남구', '동구', '북구', '울주군', '중구'],
    '세종특별자치시': ['세종시'],
    '경기도': ['가평군', '고양시', '과천시', '광명시', '광주시', '구리시', '군포시', '김포시', '남양주시', '동두천시', '부천시', '성남시', '수원시', '시흥시', '안산시', '안성시', '안양시', '양주시', '양평군', '여주시', '연천군', '오산시', '용인시', '의왕시', '의정부시', '이천시', '파주시', '평택시', '포천시', '하남시', '화성시'],
    '강원특별자치도': ['강릉시', '고성군', '동해시', '삼척시', '속초시', '양구군', '양양군', '영월군', '원주시', '인제군', '정선군', '철원군', '춘천시', '태백시', '평창군', '홍천군', '화천군', '횡성군'],
    '충청북도': ['괴산군', '단양군', '보은군', '영동군', '옥천군', '음성군', '제천시', '증평군', '진천군', '청주시', '충주시'],
    '충청남도': ['계룡시', '공주시', '금산군', '논산시', '당진시', '보령시', '부여군', '서산시', '서천군', '아산시', '예산군', '천안시', '청양군', '태안군', '홍성군'],
    '전북특별자치도': ['고창군', '군산시', '김제시', '남원시', '무주군', '부안군', '순창군', '완주군', '익산시', '임실군', '장수군', '전주시', '정읍시', '진안군'],
    '전라남도': ['강진군', '고흥군', '곡성군', '광양시', '구례군', '나주시', '담양군', '목포시', '무안군', '보성군', '순천시', '신안군', '여수시', '영광군', '영암군', '완도군', '장성군', '장흥군', '진도군', '함평군', '해남군', '화순군'],
    '경상북도': ['경산시', '경주시', '고령군', '구미시', '군위군', '김천시', '문경시', '봉화군', '상주시', '성주군', '안동시', '영덕군', '영양군', '영주시', '영천시', '예천군', '울릉군', '울진군', '의성군', '청도군', '청송군', '칠곡군', '포항시'],
    '경상남도': ['거제시', '거창군', '고성군', '김해시', '남해군', '밀양시', '사천시', '산청군', '양산시', '의령군', '진주시', '창녕군', '창원시', '통영시', '하동군', '함안군', '함양군', '합천군'],
    '제주특별자치도': ['서귀포시', '제주시']
  };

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
      
      // 검색어 필터링 (프론트에서 처리)
      let filtered = data.items;
      if (searchKeyword.trim()) {
        const keyword = searchKeyword.trim().toLowerCase();
        filtered = filtered.filter(item => 
          item.title?.toLowerCase().includes(keyword) ||
          item.region_sido?.toLowerCase().includes(keyword) ||
          item.region_sigungu?.toLowerCase().includes(keyword)
        );
      }
      
      setAnnouncements(filtered);
      setTotalCount(searchKeyword.trim() ? filtered.length : data.total);
    } catch (err) {
      setError('공고를 불러오는데 실패했습니다.');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleFilterChange = (e) => {
    const { name, value } = e.target;
    
    // 시도 변경 시 시군구 초기화
    if (name === 'region_sido') {
      setFilters(prev => ({ ...prev, [name]: value, region_sigungu: '', page: 1 }));
    } else {
      setFilters(prev => ({ ...prev, [name]: value, page: 1 }));
    }
  };

  const handleSearch = (e) => {
    e.preventDefault();
    fetchAnnouncements();
  };

  const handleReset = () => {
    setSearchKeyword('');
    setFilters({
      page: 1,
      size: 20,
      rental_type: '',
      region_sido: '',
      region_sigungu: '',
      status: ''
    });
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

  const getDaysLeft = (endDate) => {
    if (!endDate) return null;
    const end = new Date(endDate);
    const today = new Date();
    const diffDays = Math.ceil((end - today) / (1000 * 60 * 60 * 24));
    return diffDays;
  };

  if (error) return <div className="error">{error}</div>;

  return (
    <div className="announcement-list">
      <h1>🏠 공공주택 청약 공고</h1>
      
      {/* 검색창 */}
      <form onSubmit={handleSearch} style={{ marginBottom: '16px' }}>
        <div style={{ display: 'flex', gap: '8px' }}>
          <input
            type="text"
            value={searchKeyword}
            onChange={(e) => setSearchKeyword(e.target.value)}
            placeholder="공고명, 지역 검색..."
            style={{
              flex: 1,
              padding: '12px 16px',
              borderRadius: '8px',
              border: '1px solid #e5e7eb',
              fontSize: '14px'
            }}
          />
          <button 
            type="submit"
            style={{
              padding: '12px 20px',
              background: '#10b981',
              color: 'white',
              border: 'none',
              borderRadius: '8px',
              cursor: 'pointer',
              fontWeight: 'bold'
            }}
          >
            🔍 검색
          </button>
        </div>
      </form>

      {/* 필터 */}
      <div className="filters">
        <select name="rental_type" value={filters.rental_type} onChange={handleFilterChange}>
          <option value="">전체 유형</option>
          {rentalTypes.map(type => (
            <option key={type} value={type}>{type}</option>
          ))}
        </select>

        <select name="region_sido" value={filters.region_sido} onChange={handleFilterChange}>
          <option value="">전체 시/도</option>
          {regions.map(region => (
            <option key={region} value={region}>{region}</option>
          ))}
        </select>

        <select 
          name="region_sigungu" 
          value={filters.region_sigungu} 
          onChange={handleFilterChange}
          disabled={!filters.region_sido}
        >
          <option value="">전체 시/군/구</option>
          {filters.region_sido && sigunguMap[filters.region_sido]?.map(sigungu => (
            <option key={sigungu} value={sigungu}>{sigungu}</option>
          ))}
        </select>

        <select name="status" value={filters.status} onChange={handleFilterChange}>
          <option value="">전체 상태</option>
          <option value="active">접수중</option>
          <option value="closed">마감</option>
        </select>

        <button 
          onClick={handleReset}
          style={{
            padding: '8px 16px',
            background: '#f3f4f6',
            border: '1px solid #e5e7eb',
            borderRadius: '6px',
            cursor: 'pointer',
            fontSize: '14px'
          }}
        >
          초기화
        </button>
      </div>

      <div className="result-info">
        총 <strong>{totalCount}</strong>개의 공고
        {searchKeyword && <span style={{ color: '#10b981' }}> (검색: "{searchKeyword}")</span>}
      </div>

      {loading ? (
        <div className="loading">로딩 중...</div>
      ) : (
        <>
          <div className="announcement-cards">
            {announcements.map(item => (
              <Link to={`/announcements/${item.id}`} key={item.id} className="card">
                <div className="card-header">
                  <span className={`badge ${item.rental_type}`}>
                    {item.rental_type || '기타'}
                  </span>
                  {isDeadlineSoon(item.apply_end_date) && (
                    <span className="badge deadline">
                      D-{getDaysLeft(item.apply_end_date)}
                    </span>
                  )}
                  {item.status === 'closed' && (
                    <span className="badge closed">마감</span>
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
            <div className="no-results">
              <p>검색 결과가 없습니다.</p>
              <button onClick={handleReset} style={{ marginTop: '12px', padding: '8px 16px', cursor: 'pointer' }}>
                필터 초기화
              </button>
            </div>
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
        </>
      )}
    </div>
  );
}

export default AnnouncementList;
