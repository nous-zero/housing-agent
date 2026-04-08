/**
 * Recommendations.js
 * AI 맞춤 공고 추천 페이지
 * 
 * 수정일: 2025-12-15
 * 수정내용:
 * - 프로필 요약에 신혼부부 항목 추가
 * - 프로필 변환 로직 개선 (신혼부부, 다자녀 정확히 인식)
 * - 디버깅 로그 추가
 */

import React, { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { getRecommendations } from '../services/api';
import '../styles/Recommendations.css';

// API Base URL
const API_BASE = process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1';

function Recommendations() {
  const navigate = useNavigate();
  const [recommendations, setRecommendations] = useState([]);
  const [advice, setAdvice] = useState('');
  const [loading, setLoading] = useState(false);
  const [profileLoading, setProfileLoading] = useState(true);
  const [error, setError] = useState('');
  const [profile, setProfile] = useState(null);
  const [points, setPoints] = useState(null);  // 가점 정보 추가

  useEffect(() => {
    // 백엔드에서 프로필 가져오기
    fetchProfileFromServer();
  }, []);

  // 백엔드에서 프로필 조회 (토큰 기반)
  const fetchProfileFromServer = async () => {
    setProfileLoading(true);
    
    try {
      // 🔒 토큰 기반 프로필 조회 (user_id 연결)
      const token = localStorage.getItem('token');
      
      if (token) {
        // 1. 프로필 조회
        const profileResponse = await fetch(`${API_BASE}/profiles/me`, {
          headers: { 'Authorization': `Bearer ${token}` }
        });
        
        if (profileResponse.ok) {
          const profileData = await profileResponse.json();
          console.log('[추천] 토큰으로 프로필 조회:', profileData);
          
          const convertedProfile = convertProfileForAI(profileData);
          console.log('[추천] 변환된 프로필:', convertedProfile);
          
          setProfile(convertedProfile);
          
          // 2. 가점 조회
          const pointsResponse = await fetch(`${API_BASE}/profiles/me/points`, {
            headers: { 'Authorization': `Bearer ${token}` }
          });
          
          if (pointsResponse.ok) {
            const pointsData = await pointsResponse.json();
            console.log('[추천] 가점 정보:', pointsData);
            setPoints(pointsData);
          }
          
          setProfileLoading(false);
          return;
        }
      }
      
      // 토큰 없거나 프로필 없으면 null
      setProfile(null);
      
    } catch (error) {
      console.error('프로필 조회 에러:', error);
      setError('프로필을 불러오는데 실패했습니다.');
    } finally {
      setProfileLoading(false);
    }
  };

  // 나이 계산 함수
  const calculateAge = (birthDateStr) => {
    if (!birthDateStr) return null;
    
    try {
      const birthDate = new Date(birthDateStr);
      const today = new Date();
      let age = today.getFullYear() - birthDate.getFullYear();
      const monthDiff = today.getMonth() - birthDate.getMonth();
      
      if (monthDiff < 0 || (monthDiff === 0 && today.getDate() < birthDate.getDate())) {
        age--;
      }
      
      return age;
    } catch {
      return null;
    }
  };

  // 백엔드 프로필 형식 → AI 추천용 형식 변환 (수정됨)
  const convertProfileForAI = (bp) => {  // bp = backendProfile
    // 희망 지역: sido + sigungu 조합
    let preferredLocations = [];
    if (bp.preferred_locations) {
      const sidoList = bp.preferred_locations.sido_list || [];
      const sigunguList = bp.preferred_locations.sigungu_list || [];
      
      // 시도 + 시군구 조합
      if (sidoList.length > 0 && sigunguList.length > 0) {
        preferredLocations = sidoList.map((sido, idx) => {
          const sigungu = sigunguList[idx] || sigunguList[0] || '';
          return sigungu ? `${sido} ${sigungu}` : sido;
        });
      } else if (sidoList.length > 0) {
        preferredLocations = sidoList;
      }
    }

    // 나이 계산
    const age = calculateAge(bp.birth_date);
    
    // household_members에서 값 추출 (수정됨 - 정확한 필드명 사용)
    const hm = bp.household_members || {};
    
    // 한부모가정 여부
    const isSingleParent = hm.single_parent === true || 
                           bp.special_categories?.includes('single_parent') ||
                           false;
    
    // 미성년 자녀 수
    const minorCount = hm.minor_count || 0;
    
    // 다자녀 여부 (미성년 2명 이상)
    const isMultiChild = hm.multi_child === true ||
                         bp.special_categories?.includes('multi_child') ||
                         minorCount >= 2;
    
    // 신혼부부 여부 (수정됨 - newlywed_status 필드 확인)
    const isNewlywed = hm.newlywed_status === true ||
                       bp.special_categories?.includes('newlywed') ||
                       false;

    // 청년 여부 (19-39세)
    const isYouth = age ? (age >= 19 && age <= 39) : false;
    
    // 고령자 여부 (65세 이상)
    const isSenior = age ? (age >= 65) : false;

    // 디버깅 로그
    console.log('[변환] household_members 원본:', hm);
    console.log('[변환] single_parent:', hm.single_parent, '→', isSingleParent);
    console.log('[변환] newlywed_status:', hm.newlywed_status, '→', isNewlywed);
    console.log('[변환] minor_count:', minorCount, '→ isMultiChild:', isMultiChild);
    console.log('[변환] marital_status:', bp.marital_status, '→ isMarried 판단에 사용');
    console.log('[변환] 청약통장:', bp.subscription_months, '개월, type:', bp.subscription_type);

    return {
      // 기본 정보
      id: bp.id,
      name: bp.name,
      phone: bp.phone,
      email: bp.email,
      birthDate: bp.birth_date,
      age: age,
      
      // 희망 지역 (시도 + 시군구 조합)
      preferredLocations: preferredLocations,
      
      // 가구 정보
      householdCount: hm.total_count || 1,
      minorCount: minorCount,
      hasMinors: minorCount > 0,
      elderlyCount: hm.elderly_parent ? 1 : 0,
      
      // 주택 정보
      isHomeless: bp.housing_status === 'homeless' || !bp.housing_status,
      
      // 소득 정보
      monthlyIncome: bp.monthly_income,
      totalAssets: bp.total_assets,
      incomeLevel: bp.income_level,
      
      // 청약통장 (수정됨 - 다양한 필드명 지원)
      hasSubscriptionAccount: bp.subscription_months > 0 || bp.has_subscription_account || false,
      subscriptionMonths: bp.subscription_months || 0,
      subscriptionType: bp.subscription_type || '',
      subscriptionStartDate: bp.subscription_start_date || '',
      subscriptionPaymentCount: bp.subscription_payment_count || bp.subscription_months || 0,
      subscriptionBalance: bp.subscription_balance || 0,
      
      // 무주택 기간
      homelessPeriodYears: bp.homeless_period_years || bp.homeless_years || 0,
      
      // 특별 자격 (수정됨)
      isSingleParent: isSingleParent,
      isNewlywed: isNewlywed,
      isMultiChild: isMultiChild,
      isYouth: isYouth,
      isSenior: isSenior,
      
      // 혼인 정보 (수정됨 - marital_status 필드 우선)
      isMarried: bp.marital_status === 'married' || 
                 (hm.newlywed_status === true && bp.marital_status !== 'single'),
      marriageDate: bp.marriage_date,
      maritalStatus: bp.marital_status,  // 원본 혼인 상태 전달
      
      // 특별 카테고리 원본
      specialCategories: bp.special_categories || [],
      
      // 원본 데이터 (AI 분석용)
      rawProfile: bp
    };
  };

  const fetchRecommendations = async (profileData) => {
    setLoading(true);
    setError('');

    try {
      console.log('[추천 요청] 전송 프로필:', profileData);
      const result = await getRecommendations(profileData, 5);
      
      if (result.success) {
        setRecommendations(result.recommendations || []);
        setAdvice(result.overall_advice || '');
      } else {
        setError(result.error || '추천을 가져오는데 실패했습니다.');
        setRecommendations(result.recommendations || []);
      }
    } catch (err) {
      setError('서버 오류가 발생했습니다.');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleGetRecommendations = async () => {
    if (!profile) {
      setError('프로필을 먼저 설정해주세요.');
      return;
    }

    if (!profile.preferredLocations || profile.preferredLocations.length === 0) {
      setError('희망 거주 지역을 먼저 설정해주세요.');
      return;
    }

    await fetchRecommendations(profile);
  };

  const getScoreColor = (score) => {
    if (score >= 80) return '#2E7D32';
    if (score >= 60) return '#F57C00';
    return '#C62828';
  };

  // 프로필 로딩 중
  if (profileLoading) {
    return (
      <div className="recommendations-container">
        <h1>🤖 AI 맞춤 공고 추천</h1>
        <div className="loading-message">
          <p>프로필을 불러오는 중...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="recommendations-container">
      <h1>🤖 AI 맞춤 공고 추천</h1>
      <p className="page-desc">
        프로필 정보를 기반으로 AI가 가장 적합한 청약 공고를 추천해드립니다.
      </p>

      {!profile ? (
        <div className="no-profile">
          <p>프로필 설정이 필요합니다.</p>
          <Link to="/profile" className="btn primary">프로필 설정하기</Link>
        </div>
      ) : (
        <>
          <div className="profile-summary">
            <h3>📋 내 프로필 요약</h3>
            <div className="summary-grid">
              <div className="summary-item">
                <span className="label">이름</span>
                <span className="value">{profile.name || '미설정'}</span>
              </div>
              <div className="summary-item">
                <span className="label">나이</span>
                <span className="value">{profile.age ? `${profile.age}세` : '미설정'}</span>
              </div>
              <div className="summary-item">
                <span className="label">희망 지역</span>
                <span className="value">
                  {profile.preferredLocations?.length > 0 
                    ? profile.preferredLocations.join(', ') 
                    : '미설정'}
                </span>
              </div>
              <div className="summary-item">
                <span className="label">무주택 여부</span>
                <span className="value">{profile.isHomeless ? '무주택' : '유주택'}</span>
              </div>
              <div className="summary-item">
                <span className="label">가구원 수</span>
                <span className="value">{profile.householdCount || 1}명 (미성년 {profile.minorCount || 0}명)</span>
              </div>
              <div className="summary-item">
                <span className="label">신혼부부</span>
                <span className="value" style={{ color: profile.isNewlywed ? '#10b981' : '#6b7280' }}>
                  {profile.isNewlywed ? '✅ 해당' : '미해당'}
                </span>
              </div>
              <div className="summary-item">
                <span className="label">한부모가정</span>
                <span className="value" style={{ color: profile.isSingleParent ? '#10b981' : '#6b7280' }}>
                  {profile.isSingleParent ? '✅ 해당' : '미해당'}
                </span>
              </div>
              <div className="summary-item">
                <span className="label">다자녀가구</span>
                <span className="value" style={{ color: profile.isMultiChild ? '#10b981' : '#6b7280' }}>
                  {profile.isMultiChild ? '✅ 해당' : '미해당'}
                </span>
              </div>
              <div className="summary-item">
                <span className="label">월소득</span>
                <span className="value">{profile.monthlyIncome ? `${profile.monthlyIncome}만원` : '미설정'}</span>
              </div>
              <div className="summary-item">
                <span className="label">총자산</span>
                <span className="value">{profile.totalAssets ? `${profile.totalAssets}만원` : '미설정'}</span>
              </div>
              <div className="summary-item">
                <span className="label">청약통장</span>
                <span className="value" style={{ color: profile.subscriptionMonths > 0 ? '#10b981' : '#ef4444' }}>
                  {profile.subscriptionMonths > 0 
                    ? `✅ ${profile.subscriptionMonths}개월` 
                    : '❌ 미가입'}
                </span>
              </div>
              <div className="summary-item">
                <span className="label">무주택 기간</span>
                <span className="value">
                  {profile.homelessPeriodYears > 0 
                    ? `${profile.homelessPeriodYears}년` 
                    : '미설정'}
                </span>
              </div>
              <div className="summary-item">
                <span className="label">혼인 상태</span>
                <span className="value">
                  {profile.maritalStatus === 'married' ? '기혼' : 
                   profile.maritalStatus === 'single' ? '미혼' : 
                   profile.isMarried ? '기혼' : '미혼'}
                </span>
              </div>
            </div>
            
            {/* 🎯 가점 정보 표시 */}
            {points && (
              <div className="points-summary" style={{
                marginTop: '20px',
                padding: '20px',
                backgroundColor: '#1e293b',
                borderRadius: '12px',
                border: '1px solid #334155'
              }}>
                <h4 style={{ color: '#10b981', marginBottom: '15px', fontSize: '16px' }}>
                  🎯 청약 가점 현황 (총 {points.total_points}점 / {points.max_points}점)
                </h4>
                
                {/* 가점 프로그레스 바 */}
                <div style={{
                  width: '100%',
                  height: '24px',
                  backgroundColor: '#334155',
                  borderRadius: '12px',
                  overflow: 'hidden',
                  marginBottom: '20px'
                }}>
                  <div style={{
                    width: `${points.percentage}%`,
                    height: '100%',
                    backgroundColor: points.percentage >= 70 ? '#10b981' : points.percentage >= 40 ? '#f59e0b' : '#ef4444',
                    borderRadius: '12px',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    color: 'white',
                    fontWeight: 'bold',
                    fontSize: '12px',
                    transition: 'width 0.5s ease'
                  }}>
                    {points.percentage}%
                  </div>
                </div>
                
                {/* 항목별 가점 */}
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '15px' }}>
                  <div style={{
                    padding: '15px',
                    backgroundColor: '#0f172a',
                    borderRadius: '8px',
                    textAlign: 'center'
                  }}>
                    <div style={{ color: '#94a3b8', fontSize: '12px', marginBottom: '5px' }}>무주택 기간</div>
                    <div style={{ color: '#10b981', fontSize: '20px', fontWeight: 'bold' }}>
                      {points.homeless_period.points}점
                    </div>
                    <div style={{ color: '#64748b', fontSize: '11px' }}>
                      / {points.homeless_period.max}점 ({points.homeless_period.description})
                    </div>
                  </div>
                  
                  <div style={{
                    padding: '15px',
                    backgroundColor: '#0f172a',
                    borderRadius: '8px',
                    textAlign: 'center'
                  }}>
                    <div style={{ color: '#94a3b8', fontSize: '12px', marginBottom: '5px' }}>부양가족 수</div>
                    <div style={{ color: '#3b82f6', fontSize: '20px', fontWeight: 'bold' }}>
                      {points.dependents.points}점
                    </div>
                    <div style={{ color: '#64748b', fontSize: '11px' }}>
                      / {points.dependents.max}점 ({points.dependents.description})
                    </div>
                  </div>
                  
                  <div style={{
                    padding: '15px',
                    backgroundColor: '#0f172a',
                    borderRadius: '8px',
                    textAlign: 'center'
                  }}>
                    <div style={{ color: '#94a3b8', fontSize: '12px', marginBottom: '5px' }}>청약통장 기간</div>
                    <div style={{ color: '#f59e0b', fontSize: '20px', fontWeight: 'bold' }}>
                      {points.subscription.points}점
                    </div>
                    <div style={{ color: '#64748b', fontSize: '11px' }}>
                      / {points.subscription.max}점 ({points.subscription.description})
                    </div>
                  </div>
                </div>
                
                {/* 가점 안내 메시지 */}
                <div style={{
                  marginTop: '15px',
                  padding: '10px 15px',
                  backgroundColor: '#1e3a5f',
                  borderRadius: '8px',
                  fontSize: '13px',
                  color: '#93c5fd'
                }}>
                  💡 {points.percentage >= 70 
                    ? '높은 가점으로 가점제 청약에서 유리합니다!' 
                    : points.percentage >= 40 
                      ? '추첨제 청약도 함께 노려보세요.' 
                      : '무주택 기간과 부양가족 수를 늘리면 가점이 올라갑니다.'}
                </div>
              </div>
            )}
            
            <Link to="/profile" className="edit-link">프로필 수정 →</Link>
          </div>

          <button 
            className="recommend-btn" 
            onClick={handleGetRecommendations}
            disabled={loading}
          >
            {loading ? '🔍 AI가 분석 중...' : '🎯 맞춤 공고 추천받기'}
          </button>

          {error && <div className="error-message">{error}</div>}

          {advice && (
            <div className="ai-advice">
              <h3>💡 AI 조언</h3>
              <p>{advice}</p>
            </div>
          )}

          {recommendations.length > 0 && (
            <div className="recommendations-list">
              <h3>📌 추천 공고 ({recommendations.length}건)</h3>
              
              {recommendations.map((rec, index) => (
                <Link to={`/announcements/${rec.id}`} key={`${rec.id}-${index}`} className="recommendation-card">
                  <div className="card-rank">#{index + 1}</div>
                  <div className="card-content">
                    <div className="card-header">
                      <span className="rental-type">{rec.rental_type}</span>
                      <span 
                        className="match-score"
                        style={{ backgroundColor: getScoreColor(rec.match_score) }}
                      >
                        적합도 {rec.match_score}%
                      </span>
                    </div>
                    <h4 className="card-title">{rec.title}</h4>
                    <p className="card-region">📍 {rec.region}</p>
                    <p className="card-date">📅 마감: {rec.apply_end_date || '미정'}</p>
                    <p className="card-reason">💬 {rec.reason}</p>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}

export default Recommendations;
