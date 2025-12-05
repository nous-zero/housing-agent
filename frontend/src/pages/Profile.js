import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import '../styles/Profile.css';

function Profile() {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState('');
  const [profile, setProfile] = useState({
    name: '',
    email: '',
    phone: '',
    birthDate: '',
    monthlyIncome: '',
    totalAssets: '',
    carValue: '',
    hasCar: false,
    householdCount: 1,
    minorCount: 0,
    elderlyCount: 0,
    isMarried: false,
    marriageDate: '',
    isNewlywed: false,
    isHomeless: true,
    homelessPeriodYears: '',
    hasOwnedHouse: false,
    hasSubscriptionAccount: false,
    subscriptionType: '',
    subscriptionStartDate: '',
    subscriptionPaymentCount: '',
    preferredLocations: [],
    currentAddress: '',
    workplaceAddress: ''
  });

  const [newLocation, setNewLocation] = useState({ sido: '', sigungu: '' });

  const sidoList = [
    '서울특별시', '부산광역시', '대구광역시', '인천광역시', '광주광역시',
    '대전광역시', '울산광역시', '세종특별자치시', '경기도', '강원특별자치도',
    '충청북도', '충청남도', '전라북도', '전라남도', '경상북도', '경상남도', '제주특별자치도'
  ];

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
    '전라북도': ['고창군', '군산시', '김제시', '남원시', '무주군', '부안군', '순창군', '완주군', '익산시', '임실군', '장수군', '전주시', '정읍시', '진안군'],
    '전라남도': ['강진군', '고흥군', '곡성군', '광양시', '구례군', '나주시', '담양군', '목포시', '무안군', '보성군', '순천시', '신안군', '여수시', '영광군', '영암군', '완도군', '장성군', '장흥군', '진도군', '함평군', '해남군', '화순군'],
    '경상북도': ['경산시', '경주시', '고령군', '구미시', '군위군', '김천시', '문경시', '봉화군', '상주시', '성주군', '안동시', '영덕군', '영양군', '영주시', '영천시', '예천군', '울릉군', '울진군', '의성군', '청도군', '청송군', '칠곡군', '포항시'],
    '경상남도': ['거제시', '거창군', '고성군', '김해시', '남해군', '밀양시', '사천시', '산청군', '양산시', '의령군', '진주시', '창녕군', '창원시', '통영시', '하동군', '함안군', '함양군', '합천군'],
    '제주특별자치도': ['서귀포시', '제주시']
  };

  const subscriptionTypes = [
    { value: 'national', label: '주택청약종합저축' },
    { value: 'savings', label: '청약저축' },
    { value: 'deposit', label: '청약예금' },
    { value: 'installment', label: '청약부금' }
  ];

  const getIncomeLevel = (monthlyIncome) => {
    const income = parseInt(monthlyIncome) || 0;
    if (income === 0) return '';
    if (income <= 1500000) return '1분위 (약 150만원 이하)';
    if (income <= 2500000) return '2분위 (약 250만원 이하)';
    if (income <= 3500000) return '3분위 (약 350만원 이하)';
    if (income <= 4500000) return '4분위 (약 450만원 이하)';
    if (income <= 5500000) return '5분위 (약 550만원 이하) - 중위소득';
    if (income <= 6500000) return '6분위 (약 650만원 이하)';
    if (income <= 7500000) return '7분위 (약 750만원 이하)';
    if (income <= 9000000) return '8분위 (약 900만원 이하)';
    if (income <= 12000000) return '9분위 (약 1200만원 이하)';
    return '10분위 (약 1200만원 초과)';
  };

  useEffect(() => {
    const user = localStorage.getItem('user');
    if (!user) {
      navigate('/login');
      return;
    }

    const userData = JSON.parse(user);
    const savedProfile = localStorage.getItem('profile');
    
    if (savedProfile) {
      const profileData = JSON.parse(savedProfile);
      setProfile(prev => ({
        ...prev,
        ...profileData,
        name: profileData.name || userData.name || '',
        email: userData.email || ''
      }));
    } else {
      setProfile(prev => ({
        ...prev,
        name: userData.name || '',
        email: userData.email || ''
      }));
    }
  }, [navigate]);

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target;
    setProfile(prev => ({
      ...prev,
      [name]: type === 'checkbox' ? checked : value
    }));
  };

  const handleAddLocation = () => {
    if (newLocation.sido && newLocation.sigungu) {
      const locationStr = `${newLocation.sido} ${newLocation.sigungu}`;
      if (!profile.preferredLocations.includes(locationStr)) {
        setProfile(prev => ({
          ...prev,
          preferredLocations: [...prev.preferredLocations, locationStr]
        }));
      }
      setNewLocation({ sido: '', sigungu: '' });
    }
  };

  const handleRemoveLocation = (location) => {
    setProfile(prev => ({
      ...prev,
      preferredLocations: prev.preferredLocations.filter(l => l !== location)
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setMessage('');

    try {
      localStorage.setItem('profile', JSON.stringify(profile));
      setMessage('프로필이 저장되었습니다! AI 추천 페이지로 이동합니다...');
      
      setTimeout(() => {
        navigate('/recommendations');
      }, 1000);
    } catch (err) {
      setMessage('저장에 실패했습니다.');
      setLoading(false);
    }
  };

  const formatCurrency = (value) => {
    if (!value) return '';
    return parseInt(value).toLocaleString();
  };

  return (
    <div className="profile-container">
      <div className="profile-box">
        <h2>📋 내 프로필 설정</h2>
        <p className="profile-desc">청약 자격 분석과 맞춤 추천을 위해 정보를 입력해주세요.</p>

        {message && <div className={`message ${message.includes('실패') ? 'error' : 'success'}`}>{message}</div>}

        <form onSubmit={handleSubmit}>
          {/* 기본 정보 */}
          <div className="section">
            <h3>👤 기본 정보</h3>
            
            <div className="form-row-2">
              <div className="form-group">
                <label>이름</label>
                <input
                  type="text"
                  name="name"
                  value={profile.name}
                  onChange={handleChange}
                  placeholder="이름을 입력하세요"
                />
              </div>

              <div className="form-group">
                <label>이메일</label>
                <input
                  type="email"
                  value={profile.email}
                  disabled
                  className="disabled-input"
                />
              </div>
            </div>

            <div className="form-group">
              <label>연락처</label>
              <input
                type="tel"
                name="phone"
                value={profile.phone}
                onChange={handleChange}
                placeholder="010-0000-0000"
              />
            </div>

            <div className="form-group">
              <label>생년월일</label>
              <input
                type="date"
                name="birthDate"
                value={profile.birthDate}
                onChange={handleChange}
              />
            </div>
          </div>

          {/* 소득 정보 */}
          <div className="section">
            <h3>💰 소득 정보</h3>
            
            <div className="form-group">
              <label>월 소득 (세전, 원)</label>
              <input
                type="number"
                name="monthlyIncome"
                value={profile.monthlyIncome}
                onChange={handleChange}
                placeholder="예: 3500000"
              />
              {profile.monthlyIncome && (
                <p className="income-level">
                  📊 예상 소득분위: <strong>{getIncomeLevel(profile.monthlyIncome)}</strong>
                </p>
              )}
            </div>
          </div>

          {/* 자산 정보 */}
          <div className="section">
            <h3>🏦 자산 정보</h3>
            
            <div className="form-group">
              <label>총 자산 (부동산 제외, 원)</label>
              <input
                type="number"
                name="totalAssets"
                value={profile.totalAssets}
                onChange={handleChange}
                placeholder="예: 50000000"
              />
              {profile.totalAssets && (
                <p className="hint">입력값: {formatCurrency(profile.totalAssets)}원</p>
              )}
            </div>

            <div className="form-group">
              <label className="checkbox-label">
                <input
                  type="checkbox"
                  name="hasCar"
                  checked={profile.hasCar}
                  onChange={handleChange}
                />
                자동차 보유
              </label>
            </div>

            {profile.hasCar && (
              <div className="form-group">
                <label>자동차 가액 (원)</label>
                <input
                  type="number"
                  name="carValue"
                  value={profile.carValue}
                  onChange={handleChange}
                  placeholder="예: 15000000"
                />
                <p className="hint">※ 공공임대 신청 시 차량가액 기준이 있습니다 (보통 3,557만원 이하)</p>
              </div>
            )}
          </div>

          {/* 가구원 정보 */}
          <div className="section">
            <h3>👨‍👩‍👧‍👦 가구원 정보</h3>

            <div className="form-row-3">
              <div className="form-group">
                <label>총 가구원 수</label>
                <input
                  type="number"
                  name="householdCount"
                  value={profile.householdCount}
                  onChange={handleChange}
                  min="1"
                  max="10"
                />
              </div>

              <div className="form-group">
                <label>미성년 자녀 수</label>
                <input
                  type="number"
                  name="minorCount"
                  value={profile.minorCount}
                  onChange={handleChange}
                  min="0"
                  max="10"
                />
              </div>

              <div className="form-group">
                <label>만 65세 이상 부양</label>
                <input
                  type="number"
                  name="elderlyCount"
                  value={profile.elderlyCount}
                  onChange={handleChange}
                  min="0"
                  max="10"
                />
              </div>
            </div>
          </div>

          {/* 혼인 정보 */}
          <div className="section">
            <h3>💒 혼인 정보</h3>

            <div className="form-group">
              <label className="checkbox-label">
                <input
                  type="checkbox"
                  name="isMarried"
                  checked={profile.isMarried}
                  onChange={handleChange}
                />
                기혼 (혼인신고 완료)
              </label>
            </div>

            {profile.isMarried && (
              <div className="form-group">
                <label>혼인신고일</label>
                <input
                  type="date"
                  name="marriageDate"
                  value={profile.marriageDate}
                  onChange={handleChange}
                />
                <p className="hint">※ 신혼부부 특별공급은 혼인신고일 기준 7년 이내 신청 가능</p>
              </div>
            )}
          </div>

          {/* 주택 정보 */}
          <div className="section">
            <h3>🏠 주택 소유 정보</h3>
            <p className="section-desc">본인 및 세대원(배우자, 부모, 자녀 등) 전원의 주택 소유 여부를 확인해주세요.</p>

            <div className="form-group">
              <label className="checkbox-label">
                <input
                  type="checkbox"
                  name="isHomeless"
                  checked={profile.isHomeless}
                  onChange={handleChange}
                />
                현재 무주택 세대구성원입니다
              </label>
              <p className="hint">※ 무주택자: 본인과 세대원 모두 주택, 분양권, 입주권을 소유하지 않은 경우</p>
            </div>

            {profile.isHomeless && (
              <div className="form-group">
                <label>무주택 기간 (년)</label>
                <input
                  type="number"
                  name="homelessPeriodYears"
                  value={profile.homelessPeriodYears}
                  onChange={handleChange}
                  min="0"
                  placeholder="예: 5"
                />
                <p className="hint">※ 만 30세 이후 또는 결혼 시점부터 계산됩니다. 청약 가점제에서 최대 32점(15년 이상)</p>
              </div>
            )}

            {!profile.isHomeless && (
              <div className="info-box warning">
                ⚠️ 주택 소유자는 대부분의 공공임대 청약에 신청할 수 없습니다. 
                단, 소형주택(60㎡ 이하) 1채 소유 시 일부 청약은 가능합니다.
              </div>
            )}

            <div className="form-group">
              <label className="checkbox-label">
                <input
                  type="checkbox"
                  name="hasOwnedHouse"
                  checked={profile.hasOwnedHouse}
                  onChange={handleChange}
                />
                과거에 주택을 소유한 적이 있습니다
              </label>
              <p className="hint">※ 생애최초 특별공급은 과거 주택 소유 이력이 없어야 신청 가능합니다</p>
            </div>
          </div>

          {/* 청약통장 정보 */}
          <div className="section">
            <h3>📒 청약통장 정보</h3>

            <div className="form-group">
              <label className="checkbox-label">
                <input
                  type="checkbox"
                  name="hasSubscriptionAccount"
                  checked={profile.hasSubscriptionAccount}
                  onChange={handleChange}
                />
                청약통장 보유
              </label>
            </div>

            {profile.hasSubscriptionAccount && (
              <>
                <div className="form-group">
                  <label>청약통장 종류</label>
                  <select
                    name="subscriptionType"
                    value={profile.subscriptionType}
                    onChange={handleChange}
                  >
                    <option value="">선택하세요</option>
                    {subscriptionTypes.map(type => (
                      <option key={type.value} value={type.value}>{type.label}</option>
                    ))}
                  </select>
                </div>

                <div className="form-row-2">
                  <div className="form-group">
                    <label>가입일</label>
                    <input
                      type="date"
                      name="subscriptionStartDate"
                      value={profile.subscriptionStartDate}
                      onChange={handleChange}
                    />
                  </div>

                  <div className="form-group">
                    <label>납입 횟수</label>
                    <input
                      type="number"
                      name="subscriptionPaymentCount"
                      value={profile.subscriptionPaymentCount}
                      onChange={handleChange}
                      min="0"
                      placeholder="예: 24"
                    />
                  </div>
                </div>
              </>
            )}
          </div>

          {/* 희망 거주 지역 */}
          <div className="section">
            <h3>📍 희망 거주 지역</h3>
            <p className="hint">시/도와 시/군/구를 선택하여 추가하세요. 여러 지역을 추가할 수 있습니다.</p>
            
            <div className="location-selector">
              <select
                value={newLocation.sido}
                onChange={(e) => setNewLocation({ sido: e.target.value, sigungu: '' })}
              >
                <option value="">시/도 선택</option>
                {sidoList.map(sido => (
                  <option key={sido} value={sido}>{sido}</option>
                ))}
              </select>

              <select
                value={newLocation.sigungu}
                onChange={(e) => setNewLocation({ ...newLocation, sigungu: e.target.value })}
                disabled={!newLocation.sido}
              >
                <option value="">시/군/구 선택</option>
                {newLocation.sido && sigunguMap[newLocation.sido]?.map(sigungu => (
                  <option key={sigungu} value={sigungu}>{sigungu}</option>
                ))}
              </select>

              <button type="button" className="add-btn" onClick={handleAddLocation}>
                추가
              </button>
            </div>

            <div className="selected-locations">
              {profile.preferredLocations.map(location => (
                <span key={location} className="location-tag">
                  {location}
                  <button type="button" onClick={() => handleRemoveLocation(location)}>×</button>
                </span>
              ))}
              {profile.preferredLocations.length === 0 && (
                <p className="no-location">선택된 지역이 없습니다.</p>
              )}
            </div>
          </div>

          {/* 주소 정보 */}
          <div className="section">
            <h3>🏡 주소 정보</h3>

            <div className="form-group">
              <label>현재 거주지</label>
              <input
                type="text"
                name="currentAddress"
                value={profile.currentAddress}
                onChange={handleChange}
                placeholder="현재 거주지 주소"
              />
            </div>

            <div className="form-group">
              <label>직장 주소 (선택)</label>
              <input
                type="text"
                name="workplaceAddress"
                value={profile.workplaceAddress}
                onChange={handleChange}
                placeholder="직장 주소"
              />
              <p className="hint">※ 일부 청약은 직장 소재지 기준 자격이 있습니다. 출퇴근 거리 기반 추천에도 활용됩니다.</p>
            </div>
          </div>

          <button type="submit" className="save-btn" disabled={loading}>
            {loading ? '저장 중...' : '프로필 저장'}
          </button>
        </form>
      </div>
    </div>
  );
}

export default Profile;