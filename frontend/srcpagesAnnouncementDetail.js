import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { getAnnouncementDetail } from '../services/api';
import '../styles/AnnouncementDetail.css';

function AnnouncementDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [announcement, setAnnouncement] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetchDetail();
  }, [id]);

  const fetchDetail = async () => {
    try {
      setLoading(true);
      const data = await getAnnouncementDetail(id);
      setAnnouncement(data);
    } catch (err) {
      setError('공고 정보를 불러오는데 실패했습니다.');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const formatDate = (dateStr) => {
    if (!dateStr) return '-';
    return dateStr;
  };

  const formatMoney = (amount) => {
    if (!amount) return '-';
    return Number(amount).toLocaleString() + '원';
  };

  if (loading) return <div className="loading">로딩 중...</div>;
  if (error) return <div className="error">{error}</div>;
  if (!announcement) return <div className="error">공고를 찾을 수 없습니다.</div>;

  const parsed = announcement.parsed_content || {};

  return (
    <div className="announcement-detail">
      <button className="back-btn" onClick={() => navigate(-1)}>
        ← 목록으로
      </button>

      <div className="detail-header">
        <span className={`badge ${announcement.rental_type?.replace(/\s/g, '')}`}>
          {announcement.rental_type}
        </span>
        <span className={`status ${announcement.status}`}>
          {announcement.status === 'active' ? '접수중' : '마감'}
        </span>
      </div>

      <h1>{announcement.title}</h1>

      <div className="info-section">
        <h2>📋 기본 정보</h2>
        <table>
          <tbody>
            <tr>
              <th>지역</th>
              <td>{announcement.region_sido} {announcement.region_sigungu} {announcement.region_dong}</td>
            </tr>
            <tr>
              <th>주소</th>
              <td>{announcement.address || '-'}</td>
            </tr>
            <tr>
              <th>공고일</th>
              <td>{formatDate(announcement.announcement_date)}</td>
            </tr>
            <tr>
              <th>접수기간</th>
              <td>{formatDate(announcement.apply_start_date)} ~ {formatDate(announcement.apply_end_date)}</td>
            </tr>
            <tr>
              <th>당첨자 발표일</th>
              <td>{formatDate(announcement.winner_announce_date)}</td>
            </tr>
            <tr>
              <th>공급세대수</th>
              <td>{announcement.supply_count ? announcement.supply_count + '세대' : '-'}</td>
            </tr>
          </tbody>
        </table>
      </div>

      {parsed && Object.keys(parsed).length > 0 && (
        <div className="info-section">
          <h2>🏠 상세 정보</h2>
          <table>
            <tbody>
              {parsed.house_name && (
                <tr>
                  <th>주택명</th>
                  <td>{parsed.house_name}</td>
                </tr>
              )}
              {parsed.house_type && (
                <tr>
                  <th>주택유형</th>
                  <td>{parsed.house_type}</td>
                </tr>
              )}
              {parsed.supply_institution && (
                <tr>
                  <th>공급기관</th>
                  <td>{parsed.supply_institution}</td>
                </tr>
              )}
              {parsed.total_household && (
                <tr>
                  <th>총세대수</th>
                  <td>{parsed.total_household}세대</td>
                </tr>
              )}
              {parsed.rent_deposit && (
                <tr>
                  <th>보증금</th>
                  <td>{formatMoney(parsed.rent_deposit)}</td>
                </tr>
              )}
              {parsed.monthly_rent && (
                <tr>
                  <th>월임대료</th>
                  <td>{formatMoney(parsed.monthly_rent)}</td>
                </tr>
              )}
              {parsed.heat_method && (
                <tr>
                  <th>난방방식</th>
                  <td>{parsed.heat_method}</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      <div className="action-buttons">
        {parsed.apply_url && (
          <a href={parsed.apply_url} target="_blank" rel="noopener noreferrer" className="btn primary">
            청약 신청하기
          </a>
        )}
        {parsed.mobile_url && (
          <a href={parsed.mobile_url} target="_blank" rel="noopener noreferrer" className="btn secondary">
            상세 공고 보기
          </a>
        )}
        {announcement.source_url && (
          <a href={announcement.source_url} target="_blank" rel="noopener noreferrer" className="btn secondary">
            원문 보기
          </a>
        )}
      </div>
    </div>
  );
}

export default AnnouncementDetail;