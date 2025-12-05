import React, { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { getRecommendations } from '../services/api';
import '../styles/Recommendations.css';

function Recommendations() {
  const navigate = useNavigate();
  const [recommendations, setRecommendations] = useState([]);
  const [advice, setAdvice] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [profile, setProfile] = useState(null);

useEffect(() => {
    const user = localStorage.getItem('user');
    if (!user) {
      navigate('/login');
      return;
    }

    const savedProfile = localStorage.getItem('profile');
    if (savedProfile) {
      const profileData = JSON.parse(savedProfile);
      setProfile(profileData);
      
      // 프로필에 희망 지역이 있으면 자동으로 추천 실행
      if (profileData.preferredLocations && profileData.preferredLocations.length > 0) {
        fetchRecommendations(profileData);
      }
    }
  }, [navigate]);

  const fetchRecommendations = async (profileData) => {
    setLoading(true);
    setError('');

    try {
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

    setLoading(true);
    setError('');

    try {
      const result = await getRecommendations(profile, 5);
      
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

  const getScoreColor = (score) => {
    if (score >= 80) return '#2E7D32';
    if (score >= 60) return '#F57C00';
    return '#C62828';
  };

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
                <span className="value">{profile.householdCount || 1}명</span>
              </div>
              <div className="summary-item">
                <span className="label">청약통장</span>
                <span className="value">{profile.hasSubscriptionAccount ? '보유' : '미보유'}</span>
              </div>
            </div>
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
                <Link to={`/announcements/${rec.id}`} key={rec.id} className="recommendation-card">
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