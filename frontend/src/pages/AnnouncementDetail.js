/**
 * AnnouncementDetail.js
 * 공고 상세 페이지
 * 
 * 수정일: 2025-12-15
 * 수정내용: 
 * - AI 자격 분석 버튼 추가
 * - 즐겨찾기(관심 공고) 기능 추가
 * - 가점 분석 및 선정 확률 표시 추가
 */

import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { getAnnouncementDetail } from '../services/api';
import '../styles/AnnouncementDetail.css';

const API_BASE = 'http://localhost:8000/api/v1';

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

function AnnouncementDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [announcement, setAnnouncement] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  
  // 자격 분석 상태
  const [analyzing, setAnalyzing] = useState(false);
  const [analysis, setAnalysis] = useState(null);
  const [analysisError, setAnalysisError] = useState(null);
  
  // 즐겨찾기 상태
  const [isFavorite, setIsFavorite] = useState(false);

  useEffect(() => {
    fetchDetail();
    // 즐겨찾기 여부 확인
    const favorites = getFavorites();
    setIsFavorite(favorites.some(fav => fav.id === parseInt(id)));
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

  // 즐겨찾기 토글
  const toggleFavorite = () => {
    const favorites = getFavorites();
    const announcementId = parseInt(id);
    
    if (isFavorite) {
      // 즐겨찾기 해제
      const newFavorites = favorites.filter(fav => fav.id !== announcementId);
      saveFavorites(newFavorites);
      setIsFavorite(false);
    } else {
      // 즐겨찾기 추가
      const newFavorite = {
        id: announcementId,
        title: announcement.title,
        rental_type: announcement.rental_type,
        region_sido: announcement.region_sido,
        region_sigungu: announcement.region_sigungu,
        apply_end_date: announcement.apply_end_date,
        added_at: new Date().toISOString()
      };
      saveFavorites([...favorites, newFavorite]);
      setIsFavorite(true);
    }
  };

  // AI 자격 분석 요청 (토큰 기반)
  const handleAnalyzeEligibility = async () => {
    setAnalyzing(true);
    setAnalysisError(null);
    setAnalysis(null);

    try {
      // 🔒 토큰 기반 프로필 조회
      const token = localStorage.getItem('token');
      let profileData = null;
      let pointsData = null;

      if (token) {
        // 프로필 조회
        const profileRes = await fetch(`${API_BASE}/profiles/me`, {
          headers: { 'Authorization': `Bearer ${token}` }
        });
        
        if (profileRes.ok) {
          profileData = await profileRes.json();
          
          // 가점 조회
          const pointsRes = await fetch(`${API_BASE}/profiles/me/points`, {
            headers: { 'Authorization': `Bearer ${token}` }
          });
          
          if (pointsRes.ok) {
            pointsData = await pointsRes.json();
          }
        }
      }

      if (!profileData) {
        setAnalysisError('프로필이 없습니다. 먼저 프로필을 등록해주세요.');
        setAnalyzing(false);
        return;
      }

      // 나이 계산
      let age = null;
      if (profileData.birth_date) {
        const today = new Date();
        const birth = new Date(profileData.birth_date);
        age = today.getFullYear() - birth.getFullYear();
        const monthDiff = today.getMonth() - birth.getMonth();
        if (monthDiff < 0 || (monthDiff === 0 && today.getDate() < birth.getDate())) {
          age--;
        }
      }

      // 프로필 변환 (가점 정보 포함)
      const userProfile = {
        name: profileData.name,
        birthDate: profileData.birth_date,
        age: age,
        householdCount: profileData.household_members?.total_count || 1,
        minorCount: profileData.household_members?.minor_count || 0,
        isSingleParent: profileData.household_members?.single_parent || false,
        isNewlywed: profileData.household_members?.newlywed_status || false,
        isMultiChild: (profileData.household_members?.minor_count || 0) >= 2,
        isMarried: profileData.marital_status === 'married' || profileData.household_members?.newlywed_status || false,
        monthlyIncome: profileData.monthly_income,
        totalAssets: profileData.total_assets,
        isHomeless: profileData.housing_status === 'homeless',
        homelessPeriodYears: profileData.homeless_period_years || 0,
        subscriptionMonths: profileData.subscription_months || 0,
        preferredLocations: profileData.preferred_locations?.sido_list?.map((sido, idx) => {
          const sigungu = profileData.preferred_locations?.sigungu_list?.[idx] || '';
          return `${sido} ${sigungu}`.trim();
        }) || [],
        // 🎯 가점 정보 추가
        points: pointsData ? {
          total: pointsData.total_points,
          homeless: pointsData.homeless_period?.points || 0,
          dependents: pointsData.dependents?.points || 0,
          subscription: pointsData.subscription?.points || 0,
          percentage: pointsData.percentage
        } : null
      };

      // AI 분석 요청
      const response = await fetch(`${API_BASE}/ai/analyze`, {
        method: 'POST',
        headers: { 
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({
          profile: userProfile,
          announcement_id: parseInt(id)
        })
      });

      if (response.ok) {
        const result = await response.json();
        // 백엔드 응답 구조에 맞게 처리
        setAnalysis(result.analysis || result);
      } else {
        const errorData = await response.json().catch(() => ({}));
        setAnalysisError(errorData.detail || '분석 요청에 실패했습니다.');
      }
    } catch (err) {
      console.error('분석 에러:', err);
      setAnalysisError('서버 연결에 실패했습니다.');
    } finally {
      setAnalyzing(false);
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
        <span className={`badge ${announcement.rental_type}`}>
          {announcement.rental_type}
        </span>
        <span className={`status ${announcement.status}`}>
          {announcement.status === 'active' ? '접수중' : '마감'}
        </span>
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '16px' }}>
        <h1 style={{ margin: 0, flex: 1 }}>{announcement.title}</h1>
        <button
          onClick={toggleFavorite}
          style={{
            background: isFavorite ? '#fef2f2' : '#f9fafb',
            border: `2px solid ${isFavorite ? '#ef4444' : '#e5e7eb'}`,
            borderRadius: '12px',
            padding: '12px 16px',
            cursor: 'pointer',
            fontSize: '20px',
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            transition: 'all 0.2s'
          }}
          title={isFavorite ? '즐겨찾기 해제' : '즐겨찾기 추가'}
        >
          {isFavorite ? '❤️' : '🤍'}
          <span style={{ fontSize: '14px', color: isFavorite ? '#ef4444' : '#6b7280' }}>
            {isFavorite ? '저장됨' : '저장'}
          </span>
        </button>
      </div>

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

      {/* AI 자격 분석 섹션 */}
      <div className="info-section">
        <h2>🤖 AI 자격 분석</h2>
        
        {!analysis && !analyzing && (
          <div style={{ textAlign: 'center', padding: '20px' }}>
            <p style={{ marginBottom: '16px', color: '#666' }}>
              내 프로필 기준으로 이 공고의 자격 요건을 AI가 분석해드립니다.
            </p>
            <button 
              onClick={handleAnalyzeEligibility}
              style={{
                background: 'linear-gradient(135deg, #10b981 0%, #059669 100%)',
                color: 'white',
                border: 'none',
                padding: '12px 24px',
                borderRadius: '8px',
                fontSize: '16px',
                cursor: 'pointer',
                fontWeight: 'bold'
              }}
            >
              🔍 자격 분석하기
            </button>
          </div>
        )}

        {analyzing && (
          <div style={{ textAlign: 'center', padding: '30px' }}>
            <div style={{ fontSize: '24px', marginBottom: '10px' }}>🔄</div>
            <p>AI가 자격 요건을 분석 중입니다...</p>
          </div>
        )}

        {analysisError && (
          <div style={{ 
            background: '#fef2f2', 
            border: '1px solid #fecaca', 
            borderRadius: '8px', 
            padding: '16px',
            color: '#dc2626'
          }}>
            ❌ {analysisError}
          </div>
        )}

        {analysis && (
          <div style={{ 
            background: analysis.eligible ? '#f0fdf4' : '#fef2f2',
            border: `1px solid ${analysis.eligible ? '#bbf7d0' : '#fecaca'}`,
            borderRadius: '12px',
            padding: '20px'
          }}>
            {/* 자격 여부 및 선정확률 */}
            <div style={{ 
              display: 'flex', 
              justifyContent: 'space-between',
              alignItems: 'flex-start',
              flexWrap: 'wrap',
              gap: '16px',
              marginBottom: '16px'
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                <span style={{ fontSize: '32px' }}>
                  {analysis.eligible ? '✅' : '❌'}
                </span>
                <div>
                  <div style={{ 
                    fontSize: '20px', 
                    fontWeight: 'bold',
                    color: analysis.eligible ? '#16a34a' : '#dc2626'
                  }}>
                    {analysis.eligible ? '신청 가능' : '신청 불가'}
                  </div>
                  <div style={{ color: '#666', fontSize: '14px' }}>
                    신뢰도: {analysis.confidence || 0}%
                    {analysis.priority_rank && ` | ${analysis.priority_rank}`}
                  </div>
                </div>
              </div>

              {/* 선정 확률 표시 */}
              {analysis.selection_probability && (
                <div style={{
                  background: 'white',
                  borderRadius: '12px',
                  padding: '12px 20px',
                  textAlign: 'center',
                  minWidth: '120px'
                }}>
                  <div style={{ fontSize: '28px', fontWeight: 'bold', color: '#10b981' }}>
                    {analysis.selection_probability.percentage || 0}%
                  </div>
                  <div style={{ fontSize: '12px', color: '#666' }}>
                    예상 선정확률
                  </div>
                  <div style={{ 
                    fontSize: '11px', 
                    color: analysis.selection_probability.estimated_rate === '높음' ? '#16a34a' : 
                           analysis.selection_probability.estimated_rate === '중간' ? '#d97706' : '#dc2626',
                    fontWeight: 'bold'
                  }}>
                    {analysis.selection_probability.estimated_rate}
                  </div>
                </div>
              )}
            </div>

            {/* 소득/자산 기준 충족 여부 */}
            {(analysis.income_eligible !== undefined || analysis.asset_eligible !== undefined) && (
              <div style={{ 
                display: 'flex', 
                gap: '12px', 
                marginBottom: '16px',
                flexWrap: 'wrap'
              }}>
                {analysis.income_eligible !== undefined && (
                  <div style={{
                    padding: '8px 16px',
                    borderRadius: '20px',
                    background: analysis.income_eligible ? '#d1fae5' : '#fef2f2',
                    color: analysis.income_eligible ? '#065f46' : '#991b1b',
                    fontSize: '14px'
                  }}>
                    💰 소득기준 {analysis.income_eligible ? '충족' : '미충족'}
                  </div>
                )}
                {analysis.asset_eligible !== undefined && (
                  <div style={{
                    padding: '8px 16px',
                    borderRadius: '20px',
                    background: analysis.asset_eligible ? '#d1fae5' : '#fef2f2',
                    color: analysis.asset_eligible ? '#065f46' : '#991b1b',
                    fontSize: '14px'
                  }}>
                    🏦 자산기준 {analysis.asset_eligible ? '충족' : '미충족'}
                  </div>
                )}
              </div>
            )}

            {/* 가점 분석 */}
            {analysis.point_analysis && (
              <div style={{ 
                background: 'white', 
                borderRadius: '8px', 
                padding: '16px',
                marginBottom: '16px'
              }}>
                <div style={{ fontWeight: 'bold', marginBottom: '12px', fontSize: '16px' }}>
                  📊 가점 분석
                </div>
                <div style={{ 
                  display: 'grid', 
                  gridTemplateColumns: 'repeat(auto-fit, minmax(140px, 1fr))',
                  gap: '12px',
                  marginBottom: '12px'
                }}>
                  <div style={{ textAlign: 'center', padding: '12px', background: '#f0fdf4', borderRadius: '8px' }}>
                    <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#10b981' }}>
                      {analysis.point_analysis.total_points || 0}점
                    </div>
                    <div style={{ fontSize: '12px', color: '#666' }}>예상 총 가점</div>
                  </div>
                  {analysis.point_analysis.homeless_points !== undefined && (
                    <div style={{ textAlign: 'center', padding: '12px', background: '#f9fafb', borderRadius: '8px' }}>
                      <div style={{ fontSize: '18px', fontWeight: 'bold' }}>
                        {analysis.point_analysis.homeless_points}점
                      </div>
                      <div style={{ fontSize: '12px', color: '#666' }}>무주택 가점</div>
                    </div>
                  )}
                  {analysis.point_analysis.dependents_points !== undefined && (
                    <div style={{ textAlign: 'center', padding: '12px', background: '#f9fafb', borderRadius: '8px' }}>
                      <div style={{ fontSize: '18px', fontWeight: 'bold' }}>
                        {analysis.point_analysis.dependents_points}점
                      </div>
                      <div style={{ fontSize: '12px', color: '#666' }}>부양가족 가점</div>
                    </div>
                  )}
                  {analysis.point_analysis.subscription_points !== undefined && (
                    <div style={{ textAlign: 'center', padding: '12px', background: '#f9fafb', borderRadius: '8px' }}>
                      <div style={{ fontSize: '18px', fontWeight: 'bold' }}>
                        {analysis.point_analysis.subscription_points}점
                      </div>
                      <div style={{ fontSize: '12px', color: '#666' }}>청약통장 가점</div>
                    </div>
                  )}
                  {analysis.point_analysis.special_points !== undefined && analysis.point_analysis.special_points > 0 && (
                    <div style={{ textAlign: 'center', padding: '12px', background: '#fef3c7', borderRadius: '8px' }}>
                      <div style={{ fontSize: '18px', fontWeight: 'bold', color: '#d97706' }}>
                        +{analysis.point_analysis.special_points}점
                      </div>
                      <div style={{ fontSize: '12px', color: '#666' }}>특별공급 가점</div>
                    </div>
                  )}
                </div>
                {analysis.point_analysis.point_breakdown && (
                  <div style={{ fontSize: '13px', color: '#666', lineHeight: 1.5 }}>
                    {analysis.point_analysis.point_breakdown}
                  </div>
                )}
              </div>
            )}

            {/* 판단 근거 */}
            {analysis.reasons && analysis.reasons.length > 0 && (
              <div style={{ marginBottom: '16px' }}>
                <div style={{ fontWeight: 'bold', marginBottom: '8px' }}>📋 판단 근거</div>
                <ul style={{ margin: 0, paddingLeft: '20px' }}>
                  {analysis.reasons.map((reason, idx) => (
                    <li key={idx} style={{ marginBottom: '4px' }}>{reason}</li>
                  ))}
                </ul>
              </div>
            )}

            {/* 추천 사항 */}
            {analysis.recommendations && analysis.recommendations.length > 0 && (
              <div style={{ marginBottom: '16px' }}>
                <div style={{ fontWeight: 'bold', marginBottom: '8px' }}>💡 추천 사항</div>
                <ul style={{ margin: 0, paddingLeft: '20px' }}>
                  {analysis.recommendations.map((rec, idx) => (
                    <li key={idx} style={{ marginBottom: '4px' }}>{rec}</li>
                  ))}
                </ul>
              </div>
            )}

            {/* 경쟁률 참고 */}
            {analysis.selection_probability?.competition_note && (
              <div style={{ 
                background: '#fffbeb', 
                border: '1px solid #fde68a',
                borderRadius: '8px', 
                padding: '12px',
                marginBottom: '16px',
                fontSize: '14px'
              }}>
                ⚠️ {analysis.selection_probability.competition_note}
              </div>
            )}

            {/* 요약 */}
            {analysis.summary && (
              <div style={{ 
                background: 'white', 
                borderRadius: '8px', 
                padding: '12px',
                marginTop: '12px'
              }}>
                <div style={{ fontWeight: 'bold', marginBottom: '4px' }}>📝 종합 분석</div>
                <p style={{ margin: 0, lineHeight: 1.6 }}>{analysis.summary}</p>
              </div>
            )}

            {/* 다시 분석 버튼 */}
            <button
              onClick={handleAnalyzeEligibility}
              style={{
                marginTop: '16px',
                background: 'transparent',
                border: '1px solid #10b981',
                color: '#10b981',
                padding: '8px 16px',
                borderRadius: '6px',
                cursor: 'pointer'
              }}
            >
              🔄 다시 분석
            </button>
          </div>
        )}
      </div>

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
