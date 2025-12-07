/**
 * ProfileFormExtended.js
 * 공공임대주택 AI 매칭 서비스 - 확장 프로필 입력 폼
 * 
 * 버전: 4.0
 * 수정일: 2025-12-07
 * 
 * 개선사항 (v4.0):
 * - Step 순서 변경: 가구원(2) → 소득(3) (소득분위 계산에 가구원수 필요)
 * - 소득분위 자동 계산 개선 (가구원 수 반영)
 * - Step 3에 가구원 수 표시 추가
 * 
 * 이전 버전 (v3.0):
 * - 범용 데이터 정제 함수 적용 (빈 값 → null 자동 변환)
 * - 소득분위 자동 계산 (월소득 + 가구원수 기준)
 * - 시/군/구 드롭다운 선택 (텍스트 입력 오류 방지)
 * 
 * 저장 경로: C:\Project\housing-agent\frontend\src\pages\ProfileFormExtended.js
 */

import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate, useParams } from 'react-router-dom';

// ========================================
// 유틸리티 함수 (인라인 - 나중에 utils.js로 분리 가능)
// ========================================

/**
 * 빈 값을 null로 변환 (재귀적)
 */
const cleanData = (obj) => {
  if (obj === null || obj === undefined) return null;
  if (typeof obj === 'string') {
    const trimmed = obj.trim();
    return trimmed === '' ? null : trimmed;
  }
  if (typeof obj === 'number') return isNaN(obj) ? null : obj;
  if (typeof obj === 'boolean') return obj;
  if (Array.isArray(obj)) return obj.map(item => cleanData(item));
  if (obj instanceof Date) return obj;
  if (typeof obj === 'object') {
    const cleaned = {};
    for (const [key, value] of Object.entries(obj)) {
      cleaned[key] = cleanData(value);
    }
    return cleaned;
  }
  return obj;
};

/**
 * 소득분위 자동 계산 (2024년 기준 중위소득)
 */
const calculateIncomeLevel = (monthlyIncome, householdSize = 1) => {
  if (!monthlyIncome || monthlyIncome <= 0) return null;
  
  const medianIncome = {
    1: 222, 2: 368, 3: 471, 4: 572, 5: 669, 6: 761, 7: 851
  };
  
  const size = Math.min(Math.max(householdSize, 1), 7);
  const median = medianIncome[size];
  const ratio = (monthlyIncome / median) * 100;
  
  if (ratio <= 30) return 1;
  if (ratio <= 40) return 2;
  if (ratio <= 50) return 3;
  if (ratio <= 60) return 4;
  if (ratio <= 70) return 5;
  if (ratio <= 80) return 6;
  if (ratio <= 100) return 7;
  if (ratio <= 120) return 8;
  if (ratio <= 150) return 9;
  return 10;
};

const getIncomeLevelDescription = (level) => {
  const descriptions = {
    1: '1분위 (중위소득 30% 이하) - 기초생활수급자',
    2: '2분위 (중위소득 31~40%)',
    3: '3분위 (중위소득 41~50%)',
    4: '4분위 (중위소득 51~60%)',
    5: '5분위 (중위소득 61~70%)',
    6: '6분위 (중위소득 71~80%)',
    7: '7분위 (중위소득 81~100%)',
    8: '8분위 (중위소득 101~120%)',
    9: '9분위 (중위소득 121~150%)',
    10: '10분위 (중위소득 150% 초과)',
  };
  return descriptions[level] || '';
};

// ========================================
// 상수 정의
// ========================================
const SIDO_LIST = [
  '서울특별시', '부산광역시', '대구광역시', '인천광역시', '광주광역시',
  '대전광역시', '울산광역시', '세종특별자치시', '경기도', '강원특별자치도',
  '충청북도', '충청남도', '전북특별자치도', '전라남도', '경상북도',
  '경상남도', '제주특별자치도'
];

const SIGUNGU_MAP = {
  '서울특별시': [
    '강남구', '강동구', '강북구', '강서구', '관악구', '광진구', '구로구', '금천구',
    '노원구', '도봉구', '동대문구', '동작구', '마포구', '서대문구', '서초구', '성동구',
    '성북구', '송파구', '양천구', '영등포구', '용산구', '은평구', '종로구', '중구', '중랑구'
  ],
  '부산광역시': [
    '강서구', '금정구', '기장군', '남구', '동구', '동래구', '부산진구', '북구',
    '사상구', '사하구', '서구', '수영구', '연제구', '영도구', '중구', '해운대구'
  ],
  '대구광역시': ['남구', '달서구', '달성군', '동구', '북구', '서구', '수성구', '중구', '군위군'],
  '인천광역시': ['강화군', '계양구', '남동구', '동구', '미추홀구', '부평구', '서구', '연수구', '옹진군', '중구'],
  '광주광역시': ['광산구', '남구', '동구', '북구', '서구'],
  '대전광역시': ['대덕구', '동구', '서구', '유성구', '중구'],
  '울산광역시': ['남구', '동구', '북구', '울주군', '중구'],
  '세종특별자치시': ['세종시'],
  '경기도': [
    '가평군', '고양시', '과천시', '광명시', '광주시', '구리시', '군포시', '김포시',
    '남양주시', '동두천시', '부천시', '성남시', '수원시', '시흥시', '안산시', '안성시',
    '안양시', '양주시', '양평군', '여주시', '연천군', '오산시', '용인시', '의왕시',
    '의정부시', '이천시', '파주시', '평택시', '포천시', '하남시', '화성시'
  ],
  '강원특별자치도': [
    '강릉시', '고성군', '동해시', '삼척시', '속초시', '양구군', '양양군', '영월군',
    '원주시', '인제군', '정선군', '철원군', '춘천시', '태백시', '평창군', '홍천군', '화천군', '횡성군'
  ],
  '충청북도': ['괴산군', '단양군', '보은군', '영동군', '옥천군', '음성군', '제천시', '증평군', '진천군', '청주시', '충주시'],
  '충청남도': ['계룡시', '공주시', '금산군', '논산시', '당진시', '보령시', '부여군', '서산시', '서천군', '아산시', '예산군', '천안시', '청양군', '태안군', '홍성군'],
  '전북특별자치도': ['고창군', '군산시', '김제시', '남원시', '무주군', '부안군', '순창군', '완주군', '익산시', '임실군', '장수군', '전주시', '정읍시', '진안군'],
  '전라남도': ['강진군', '고흥군', '곡성군', '광양시', '구례군', '나주시', '담양군', '목포시', '무안군', '보성군', '순천시', '신안군', '여수시', '영광군', '영암군', '완도군', '장성군', '장흥군', '진도군', '함평군', '해남군', '화순군'],
  '경상북도': ['경산시', '경주시', '고령군', '구미시', '김천시', '문경시', '봉화군', '상주시', '성주군', '안동시', '영덕군', '영양군', '영주시', '영천시', '예천군', '울릉군', '울진군', '의성군', '청도군', '청송군', '칠곡군', '포항시'],
  '경상남도': ['거제시', '거창군', '고성군', '김해시', '남해군', '밀양시', '사천시', '산청군', '양산시', '의령군', '진주시', '창녕군', '창원시', '통영시', '하동군', '함안군', '함양군', '합천군'],
  '제주특별자치도': ['서귀포시', '제주시']
};

const HOUSING_TYPES = [
  { value: 'homeless', label: '무주택자' },
  { value: 'owner', label: '주택 소유' },
  { value: 'renter', label: '임차인 (전세/월세)' },
];

const SPECIAL_CATEGORIES = [
  { id: 'newlywed', label: '신혼부부 (혼인 7년 이내)' },
  { id: 'single_parent', label: '한부모가족' },
  { id: 'multi_child', label: '다자녀가구 (3자녀 이상)' },
  { id: 'elderly_support', label: '노부모 부양' },
  { id: 'disabled', label: '장애인' },
  { id: 'veteran', label: '국가유공자' },
  { id: 'youth', label: '청년 (19~39세)' },
  { id: 'senior', label: '고령자 (65세 이상)' },
];

// ========================================
// 스타일 정의
// ========================================
const styles = {
  container: "min-h-screen bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900",
  card: "bg-white/10 backdrop-blur-lg rounded-2xl shadow-2xl border border-white/20",
  input: "w-full px-4 py-3 bg-white/5 border border-white/20 rounded-xl text-white placeholder-white/50 focus:outline-none focus:ring-2 focus:ring-emerald-500/50 focus:border-emerald-500 transition-all",
  label: "block text-sm font-medium text-emerald-300 mb-2",
  button: {
    primary: "px-6 py-3 bg-gradient-to-r from-emerald-500 to-teal-500 text-white font-semibold rounded-xl hover:from-emerald-600 hover:to-teal-600 transition-all shadow-lg hover:shadow-emerald-500/25",
    secondary: "px-6 py-3 bg-white/10 text-white font-semibold rounded-xl hover:bg-white/20 transition-all border border-white/20",
  },
  stepIndicator: {
    active: "w-10 h-10 rounded-full bg-gradient-to-r from-emerald-500 to-teal-500 flex items-center justify-center text-white font-bold shadow-lg",
    completed: "w-10 h-10 rounded-full bg-emerald-500 flex items-center justify-center text-white",
    inactive: "w-10 h-10 rounded-full bg-white/10 flex items-center justify-center text-white/50",
  },
  checkbox: "w-5 h-5 rounded bg-white/10 border-white/30 text-emerald-500 focus:ring-emerald-500/50",
  select: "w-full px-4 py-3 bg-slate-800 border border-white/20 rounded-xl text-white focus:outline-none focus:ring-2 focus:ring-emerald-500/50 cursor-pointer",
  calculatedBox: "mt-2 p-3 bg-emerald-500/20 border border-emerald-500/50 rounded-lg text-emerald-300 text-sm",
};

// ========================================
// 단계별 컴포넌트
// ========================================

// Step 1: 기본 정보
const StepBasicInfo = ({ formData, setFormData, errors }) => (
  <div className="space-y-6">
    <h2 className="text-2xl font-bold text-white mb-6">
      <span className="text-emerald-400">01</span> 기본 정보
    </h2>
    
    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
      <div>
        <label className={styles.label}>이름 *</label>
        <input
          type="text"
          className={`${styles.input} ${errors.name ? 'border-red-500' : ''}`}
          placeholder="홍길동"
          value={formData.name || ''}
          onChange={(e) => setFormData({...formData, name: e.target.value})}
        />
        {errors.name && <p className="mt-1 text-sm text-red-400">{errors.name}</p>}
      </div>
      
      <div>
        <label className={styles.label}>생년월일</label>
        <input
          type="date"
          className={styles.input}
          value={formData.birth_date || ''}
          onChange={(e) => setFormData({...formData, birth_date: e.target.value})}
        />
      </div>
      
      <div>
        <label className={styles.label}>연락처</label>
        <input
          type="tel"
          className={styles.input}
          placeholder="010-1234-5678"
          value={formData.phone || ''}
          onChange={(e) => setFormData({...formData, phone: e.target.value})}
        />
      </div>
      
      <div>
        <label className={styles.label}>이메일</label>
        <input
          type="email"
          className={styles.input}
          placeholder="example@email.com"
          value={formData.email || ''}
          onChange={(e) => setFormData({...formData, email: e.target.value})}
        />
      </div>
    </div>
    
    <div>
      <label className={styles.label}>현재 거주지 주소</label>
      <input
        type="text"
        className={styles.input}
        placeholder="서울특별시 강남구 테헤란로 123"
        value={formData.current_address || ''}
        onChange={(e) => setFormData({...formData, current_address: e.target.value})}
      />
    </div>
    
    <div>
      <label className={styles.label}>직장/학교 주소 (통근거리 계산용)</label>
      <input
        type="text"
        className={styles.input}
        placeholder="서울특별시 종로구 세종대로 209"
        value={formData.workplace_address || ''}
        onChange={(e) => setFormData({...formData, workplace_address: e.target.value})}
      />
    </div>
  </div>
);

// Step 2: 가구원 정보 (순서 변경: 소득분위 계산에 필요)
const StepHouseholdInfo = ({ formData, setFormData }) => {
  const updateHousehold = (field, value) => {
    const newHousehold = {
      ...formData.household_members,
      [field]: value
    };
    
    // 가구원 수 변경 시 소득분위 재계산
    if (field === 'total_count' && formData.monthly_income) {
      const newLevel = calculateIncomeLevel(formData.monthly_income, value);
      setFormData({
        ...formData,
        household_members: newHousehold,
        income_level: newLevel
      });
    } else {
      setFormData({
        ...formData,
        household_members: newHousehold
      });
    }
  };
  
  const household = formData.household_members || {};
  
  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-white mb-6">
        <span className="text-emerald-400">02</span> 가구원 정보
      </h2>
      <p className="text-white/60 text-sm -mt-4 mb-6">
        💡 가구원 수에 따라 소득분위가 자동 계산됩니다
      </p>
      
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div>
          <label className={styles.label}>총 가구원 수 (본인 포함) *</label>
          <input
            type="number"
            min="1"
            max="20"
            className={styles.input}
            placeholder="3"
            value={household.total_count || ''}
            onChange={(e) => updateHousehold('total_count', parseInt(e.target.value) || 1)}
          />
          <p className="mt-1 text-xs text-white/50">소득분위 계산에 반영됩니다</p>
        </div>
        
        <div>
          <label className={styles.label}>미성년자 수 (만 19세 미만)</label>
          <input
            type="number"
            min="0"
            max="20"
            className={styles.input}
            placeholder="2"
            value={household.minor_count || ''}
            onChange={(e) => updateHousehold('minor_count', parseInt(e.target.value) || 0)}
          />
        </div>
        
        <div>
          <label className={styles.label}>임신 중 태아 수</label>
          <input
            type="number"
            min="0"
            max="5"
            className={styles.input}
            placeholder="0"
            value={household.pregnant_count || ''}
            onChange={(e) => updateHousehold('pregnant_count', parseInt(e.target.value) || 0)}
          />
        </div>
      </div>
      
      <div className="space-y-4">
        <label className={styles.label}>가구 특성</label>
        
        <label className="flex items-center p-4 rounded-xl bg-white/5 border border-white/20 cursor-pointer hover:bg-white/10 transition-all">
          <input
            type="checkbox"
            className={styles.checkbox}
            checked={household.newlywed_status || false}
            onChange={(e) => updateHousehold('newlywed_status', e.target.checked)}
          />
          <span className="ml-3 text-white">신혼부부 (혼인 7년 이내)</span>
        </label>
        
        <label className="flex items-center p-4 rounded-xl bg-white/5 border border-white/20 cursor-pointer hover:bg-white/10 transition-all">
          <input
            type="checkbox"
            className={styles.checkbox}
            checked={household.elderly_parent || false}
            onChange={(e) => updateHousehold('elderly_parent', e.target.checked)}
          />
          <span className="ml-3 text-white">노령 부모 동거 (만 65세 이상)</span>
        </label>
        
        <label className="flex items-center p-4 rounded-xl bg-white/5 border border-white/20 cursor-pointer hover:bg-white/10 transition-all">
          <input
            type="checkbox"
            className={styles.checkbox}
            checked={household.single_parent || false}
            onChange={(e) => updateHousehold('single_parent', e.target.checked)}
          />
          <span className="ml-3 text-white">한부모가정</span>
        </label>
        
        <label className="flex items-center p-4 rounded-xl bg-white/5 border border-white/20 cursor-pointer hover:bg-white/10 transition-all">
          <input
            type="checkbox"
            className={styles.checkbox}
            checked={household.has_disabled || false}
            onChange={(e) => updateHousehold('has_disabled', e.target.checked)}
          />
          <span className="ml-3 text-white">장애인 가구원 있음</span>
        </label>
      </div>
      
      {/* 혼인 날짜 (신혼부부 선택 시) */}
      {household.newlywed_status && (
        <div>
          <label className={styles.label}>혼인 신고일</label>
          <input
            type="date"
            className={styles.input}
            value={formData.marriage_date || ''}
            onChange={(e) => setFormData({...formData, marriage_date: e.target.value})}
          />
        </div>
      )}
    </div>
  );
};

// Step 3: 소득/자산 정보 (순서 변경됨)
const StepIncomeInfo = ({ formData, setFormData }) => {
  const householdCount = formData.household_members?.total_count || 1;
  const monthlyIncome = formData.monthly_income || 0;
  
  // 소득분위 자동 계산
  const calculatedLevel = calculateIncomeLevel(monthlyIncome, householdCount);
  
  // 월소득 변경 시 소득분위 자동 업데이트
  const handleIncomeChange = (value) => {
    const income = parseInt(value) || 0;
    const newLevel = calculateIncomeLevel(income, householdCount);
    setFormData({
      ...formData, 
      monthly_income: income,
      income_level: newLevel
    });
  };
  
  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-white mb-6">
        <span className="text-emerald-400">03</span> 소득 및 자산 정보
      </h2>
      
      {/* 가구원 수 표시 */}
      <div className="p-3 bg-blue-500/20 border border-blue-500/50 rounded-lg text-blue-300 text-sm mb-4">
        👨‍👩‍👧‍👦 현재 가구원 수: <strong>{householdCount}인</strong> (이전 단계에서 입력됨)
      </div>
      
      {/* 월소득 입력 → 자동 계산 */}
      <div>
        <label className={styles.label}>월평균 소득 (만원) *</label>
        <input
          type="number"
          className={styles.input}
          placeholder="300"
          value={formData.monthly_income || ''}
          onChange={(e) => handleIncomeChange(e.target.value)}
        />
        <p className="mt-1 text-xs text-white/50">세전 기준, 가구 전체 합산 (배우자 소득 포함)</p>
        
        {/* 자동 계산된 소득분위 표시 */}
        {calculatedLevel && (
          <div className={styles.calculatedBox}>
            <p className="font-semibold">📊 자동 계산된 소득분위: {calculatedLevel}분위</p>
            <p className="text-xs mt-1 opacity-80">{getIncomeLevelDescription(calculatedLevel)}</p>
            <p className="text-xs mt-1 opacity-60">
              * 가구원 {householdCount}인 기준 중위소득 대비 계산됨
            </p>
          </div>
        )}
      </div>
      
      <div>
        <label className={styles.label}>총 자산 (만원)</label>
        <input
          type="number"
          className={styles.input}
          placeholder="5000"
          value={formData.total_assets || ''}
          onChange={(e) => setFormData({...formData, total_assets: parseInt(e.target.value) || 0})}
        />
        <p className="mt-1 text-xs text-white/50">부동산, 금융자산, 자동차 등 합산</p>
      </div>
      
      <div>
        <label className={styles.label}>주택 소유 여부</label>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mt-3">
          {HOUSING_TYPES.map((type) => (
            <label
              key={type.value}
              className={`flex items-center p-4 rounded-xl cursor-pointer transition-all ${
                formData.housing_status === type.value
                  ? 'bg-emerald-500/20 border-emerald-500'
                  : 'bg-white/5 border-white/20'
              } border`}
            >
              <input
                type="radio"
                name="housing_status"
                value={type.value}
                checked={formData.housing_status === type.value}
                onChange={(e) => setFormData({...formData, housing_status: e.target.value})}
                className="sr-only"
              />
              <span className="text-white">{type.label}</span>
            </label>
          ))}
        </div>
      </div>
      
      <div>
        <label className={styles.label}>청약통장 가입 기간 (개월)</label>
        <input
          type="number"
          className={styles.input}
          placeholder="24"
          value={formData.subscription_months || ''}
          onChange={(e) => setFormData({...formData, subscription_months: parseInt(e.target.value) || 0})}
        />
      </div>
    </div>
  );
};

// Step 4: 희망 지역 (드롭다운 선택)
const StepLocationPreference = ({ formData, setFormData }) => {
  const locations = formData.preferred_locations || { sido_list: [], sigungu_list: [] };
  
  // 선택된 시도에 해당하는 시군구 목록
  const availableSigungu = React.useMemo(() => {
    const selected = locations.sido_list || [];
    const sigunguSet = new Set();
    selected.forEach(sido => {
      const list = SIGUNGU_MAP[sido] || [];
      list.forEach(sg => sigunguSet.add(sg));
    });
    return Array.from(sigunguSet).sort();
  }, [locations.sido_list]);
  
  const toggleSido = (sido) => {
    const currentList = locations.sido_list || [];
    let newSidoList;
    let newSigunguList = locations.sigungu_list || [];
    
    if (currentList.includes(sido)) {
      // 시도 제거 시 해당 시도의 시군구도 제거
      newSidoList = currentList.filter(s => s !== sido);
      const removedSigungus = SIGUNGU_MAP[sido] || [];
      newSigunguList = newSigunguList.filter(sg => !removedSigungus.includes(sg));
    } else {
      newSidoList = [...currentList, sido];
    }
    
    setFormData({
      ...formData,
      preferred_locations: {
        ...locations,
        sido_list: newSidoList,
        sigungu_list: newSigunguList
      }
    });
  };
  
  const toggleSigungu = (sigungu) => {
    const currentList = locations.sigungu_list || [];
    const newList = currentList.includes(sigungu)
      ? currentList.filter(s => s !== sigungu)
      : [...currentList, sigungu];
    
    setFormData({
      ...formData,
      preferred_locations: {
        ...locations,
        sigungu_list: newList
      }
    });
  };
  
  const updateLocation = (field, value) => {
    setFormData({
      ...formData,
      preferred_locations: {
        ...locations,
        [field]: value
      }
    });
  };
  
  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-white mb-6">
        <span className="text-emerald-400">04</span> 희망 지역
      </h2>
      
      {/* 시/도 선택 */}
      <div>
        <label className={styles.label}>희망 시/도 (복수 선택 가능) *</label>
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3 mt-3">
          {SIDO_LIST.map((sido) => (
            <label
              key={sido}
              className={`flex items-center p-3 rounded-xl cursor-pointer transition-all text-sm ${
                (locations.sido_list || []).includes(sido)
                  ? 'bg-emerald-500/20 border-emerald-500 text-emerald-300'
                  : 'bg-white/5 border-white/20 text-white/80'
              } border hover:bg-white/10`}
            >
              <input
                type="checkbox"
                className="sr-only"
                checked={(locations.sido_list || []).includes(sido)}
                onChange={() => toggleSido(sido)}
              />
              <span>{sido.replace('특별시', '').replace('광역시', '').replace('특별자치시', '').replace('특별자치도', '').replace('도', '')}</span>
            </label>
          ))}
        </div>
      </div>
      
      {/* 시/군/구 선택 (선택된 시도가 있을 때만 표시) */}
      {availableSigungu.length > 0 && (
        <div>
          <label className={styles.label}>
            선호 시/군/구 (선택사항)
            <span className="ml-2 text-white/50 text-xs">선택하지 않으면 해당 시/도 전체</span>
          </label>
          <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-5 gap-2 mt-3 max-h-60 overflow-y-auto p-2 bg-white/5 rounded-xl">
            {availableSigungu.map((sigungu) => (
              <label
                key={sigungu}
                className={`flex items-center p-2 rounded-lg cursor-pointer transition-all text-xs ${
                  (locations.sigungu_list || []).includes(sigungu)
                    ? 'bg-teal-500/20 border-teal-500 text-teal-300'
                    : 'bg-white/5 border-white/10 text-white/70'
                } border hover:bg-white/10`}
              >
                <input
                  type="checkbox"
                  className="sr-only"
                  checked={(locations.sigungu_list || []).includes(sigungu)}
                  onChange={() => toggleSigungu(sigungu)}
                />
                <span>{sigungu}</span>
              </label>
            ))}
          </div>
          
          {/* 선택된 시군구 표시 */}
          {(locations.sigungu_list || []).length > 0 && (
            <div className="mt-2 text-xs text-teal-300">
              선택됨: {locations.sigungu_list.join(', ')}
            </div>
          )}
        </div>
      )}
      
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div>
          <label className={styles.label}>최대 통근 시간 (분)</label>
          <input
            type="number"
            className={styles.input}
            placeholder="60"
            value={locations.max_commute_time || ''}
            onChange={(e) => updateLocation('max_commute_time', parseInt(e.target.value) || 0)}
          />
        </div>
        
        <div className="flex items-end">
          <label className="flex items-center p-4 rounded-xl bg-white/5 border border-white/20 cursor-pointer hover:bg-white/10 transition-all w-full">
            <input
              type="checkbox"
              className={styles.checkbox}
              checked={locations.prefer_subway || false}
              onChange={(e) => updateLocation('prefer_subway', e.target.checked)}
            />
            <span className="ml-3 text-white">지하철역 인근 선호</span>
          </label>
        </div>
      </div>
    </div>
  );
};

// Step 5: 특수 자격
const StepSpecialQualifications = ({ formData, setFormData }) => {
  const toggleCategory = (categoryId) => {
    const currentList = formData.special_categories || [];
    const newList = currentList.includes(categoryId)
      ? currentList.filter(c => c !== categoryId)
      : [...currentList, categoryId];
    
    setFormData({...formData, special_categories: newList});
  };
  
  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-white mb-6">
        <span className="text-emerald-400">05</span> 특수 자격 및 우선순위
      </h2>
      
      <p className="text-white/70">
        해당하는 특수 자격을 모두 선택하세요. AI가 맞춤 공고를 추천할 때 활용됩니다.
      </p>
      
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {SPECIAL_CATEGORIES.map((category) => (
          <label
            key={category.id}
            className={`flex items-center p-4 rounded-xl cursor-pointer transition-all ${
              (formData.special_categories || []).includes(category.id)
                ? 'bg-emerald-500/20 border-emerald-500'
                : 'bg-white/5 border-white/20'
            } border hover:bg-white/10`}
          >
            <input
              type="checkbox"
              className={styles.checkbox}
              checked={(formData.special_categories || []).includes(category.id)}
              onChange={() => toggleCategory(category.id)}
            />
            <span className="ml-3 text-white">{category.label}</span>
          </label>
        ))}
      </div>
      
      <div>
        <label className={styles.label}>추가 메모 (선택사항)</label>
        <textarea
          className={`${styles.input} min-h-[120px] resize-none`}
          placeholder="AI가 참고할 추가 정보가 있다면 입력해주세요."
          value={formData.notes || ''}
          onChange={(e) => setFormData({...formData, notes: e.target.value})}
        />
      </div>
      
      {/* 최종 요약 */}
      <div className="p-4 bg-white/5 rounded-xl border border-white/10">
        <h3 className="text-lg font-semibold text-white mb-3">📋 입력 정보 요약</h3>
        <div className="text-sm text-white/70 space-y-1">
          <p>• 이름: {formData.name || '-'}</p>
          <p>• 가구원: {formData.household_members?.total_count || 1}인</p>
          <p>• 월소득: {formData.monthly_income ? `${formData.monthly_income.toLocaleString()}만원` : '-'}</p>
          <p>• 소득분위: {formData.income_level ? `${formData.income_level}분위` : '자동 계산됨'}</p>
          <p>• 희망지역: {(formData.preferred_locations?.sido_list || []).join(', ') || '-'}</p>
          <p>• 특수자격: {(formData.special_categories || []).length}개 선택</p>
        </div>
      </div>
    </div>
  );
};

// ========================================
// 메인 컴포넌트
// ========================================
const ProfileFormExtended = () => {
  const navigate = useNavigate();
  const { id } = useParams();
  const isEditMode = !!id;
  
  const [currentStep, setCurrentStep] = useState(1);
  const [formData, setFormData] = useState({
    name: '',
    birth_date: '',
    phone: '',
    email: '',
    current_address: '',
    workplace_address: '',
    income_level: null,
    monthly_income: null,
    total_assets: null,
    housing_status: 'homeless',
    subscription_months: null,
    household_members: {
      total_count: 1,
      minor_count: 0,
      pregnant_count: 0,
      newlywed_status: false,
      elderly_parent: false,
      single_parent: false,
      has_disabled: false,
    },
    marriage_date: '',
    preferred_locations: {
      sido_list: [],
      sigungu_list: [],
      max_commute_time: 60,
      prefer_subway: false,
      exclude_areas: [],
    },
    special_categories: [],
    notes: '',
  });
  const [errors, setErrors] = useState({});
  const [isLoading, setIsLoading] = useState(false);
  const [saveMessage, setSaveMessage] = useState('');
  
  const totalSteps = 5;
  const API_BASE = 'http://localhost:8000/api/v1';
  
  // 기존 프로필 로드 (수정 모드)
  const fetchProfile = useCallback(async () => {
    try {
      const response = await fetch(`${API_BASE}/profiles/${id}`);
      if (response.ok) {
        const data = await response.json();
        setFormData(data);
      }
    } catch (error) {
      console.error('프로필 로드 실패:', error);
    }
  }, [id]);
  
  useEffect(() => {
    if (isEditMode) {
      fetchProfile();
    }
  }, [isEditMode, fetchProfile]);
  
  // 유효성 검사
  const validateStep = (step) => {
    const newErrors = {};
    
    switch (step) {
      case 1:
        if (!formData.name?.trim()) {
          newErrors.name = '이름을 입력해주세요';
        }
        break;
      case 4:
        if (!formData.preferred_locations?.sido_list?.length) {
          newErrors.locations = '최소 1개 지역을 선택해주세요';
        }
        break;
      default:
        break;
    }
    
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };
  
  // 다음 단계
  const handleNext = () => {
    if (validateStep(currentStep)) {
      setCurrentStep(prev => Math.min(prev + 1, totalSteps));
    }
  };
  
  // 이전 단계
  const handlePrev = () => {
    setCurrentStep(prev => Math.max(prev - 1, 1));
  };
  
  // 저장
  const handleSubmit = async () => {
    if (!validateStep(currentStep)) return;
    
    setIsLoading(true);
    setSaveMessage('');
    
    // ✅ 범용 데이터 정제 함수 적용 (모든 빈 값 → null)
    const cleanedData = cleanData(formData);
    
    try {
      const url = isEditMode 
        ? `${API_BASE}/profiles/${id}`
        : `${API_BASE}/profiles`;
      
      console.log('저장 요청:', url, cleanedData);
      
      const response = await fetch(url, {
        method: isEditMode ? 'PUT' : 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(cleanedData),
      });
      
      console.log('응답 상태:', response.status);
      
      if (response.ok) {
        setSaveMessage('✅ 프로필이 저장되었습니다!');
        
        setTimeout(() => {
          navigate('/profile');
        }, 2000);
      } else {
        let errorMessage = '서버 오류';
        try {
          const errorData = await response.json();
          // 상세 에러 메시지 추출
          if (errorData.detail && Array.isArray(errorData.detail)) {
            errorMessage = errorData.detail.map(e => `${e.loc?.join('.')}: ${e.msg}`).join('\n');
          } else {
            errorMessage = errorData.detail || JSON.stringify(errorData);
          }
        } catch (e) {
          errorMessage = `HTTP ${response.status} 오류`;
        }
        setSaveMessage(`❌ 저장 실패:\n${errorMessage}`);
      }
    } catch (error) {
      console.error('저장 에러:', error);
      setSaveMessage(`❌ 서버 연결 실패: 백엔드 서버가 실행 중인지 확인하세요`);
    } finally {
      setIsLoading(false);
    }
  };
  
  // 단계별 컴포넌트 렌더링 (순서 변경: 가구원 → 소득)
  const renderStepContent = () => {
    switch (currentStep) {
      case 1:
        return <StepBasicInfo formData={formData} setFormData={setFormData} errors={errors} />;
      case 2:
        return <StepHouseholdInfo formData={formData} setFormData={setFormData} />;
      case 3:
        return <StepIncomeInfo formData={formData} setFormData={setFormData} />;
      case 4:
        return <StepLocationPreference formData={formData} setFormData={setFormData} />;
      case 5:
        return <StepSpecialQualifications formData={formData} setFormData={setFormData} />;
      default:
        return null;
    }
  };
  
  return (
    <div className={styles.container}>
      <div className="max-w-3xl mx-auto px-4 py-8">
        {/* 헤더 */}
        <div className="text-center mb-8">
          <h1 className="text-3xl md:text-4xl font-bold text-white mb-2">
            프로필 {isEditMode ? '수정' : '등록'}
          </h1>
          <p className="text-white/60">
            AI가 맞춤 공고를 추천하기 위해 정보를 입력해주세요
          </p>
        </div>
        
        {/* 단계 표시기 */}
        <div className="flex justify-center items-center mb-8">
          {[1, 2, 3, 4, 5].map((step, index) => (
            <React.Fragment key={step}>
              <button
                onClick={() => step < currentStep && setCurrentStep(step)}
                className={
                  step === currentStep
                    ? styles.stepIndicator.active
                    : step < currentStep
                    ? styles.stepIndicator.completed
                    : styles.stepIndicator.inactive
                }
              >
                {step < currentStep ? '✓' : step}
              </button>
              {index < 4 && (
                <div className={`w-8 md:w-16 h-1 mx-1 rounded ${
                  step < currentStep ? 'bg-emerald-500' : 'bg-white/20'
                }`} />
              )}
            </React.Fragment>
          ))}
        </div>
        
        {/* 폼 카드 */}
        <div className={`${styles.card} p-6 md:p-8`}>
          {renderStepContent()}
          
          {/* 저장 메시지 */}
          {saveMessage && (
            <div className={`mt-6 p-4 rounded-xl text-center whitespace-pre-line ${
              saveMessage.includes('✅') ? 'bg-emerald-500/20 text-emerald-300' : 'bg-red-500/20 text-red-300'
            }`}>
              {saveMessage}
            </div>
          )}
          
          {/* 버튼 영역 */}
          <div className="flex justify-between mt-8 pt-6 border-t border-white/10">
            <button
              onClick={handlePrev}
              disabled={currentStep === 1}
              className={`${styles.button.secondary} ${currentStep === 1 ? 'opacity-50 cursor-not-allowed' : ''}`}
            >
              ← 이전
            </button>
            
            {currentStep < totalSteps ? (
              <button onClick={handleNext} className={styles.button.primary}>
                다음 →
              </button>
            ) : (
              <button
                onClick={handleSubmit}
                disabled={isLoading}
                className={`${styles.button.primary} ${isLoading ? 'opacity-50 cursor-not-allowed' : ''}`}
              >
                {isLoading ? '저장 중...' : '프로필 저장'}
              </button>
            )}
          </div>
        </div>
        
        {/* 하단 안내 */}
        <p className="text-center text-white/40 text-sm mt-6">
          * 표시된 항목은 필수 입력입니다. 정확한 정보를 입력할수록 더 정확한 추천을 받을 수 있습니다.
        </p>
      </div>
    </div>
  );
};

export default ProfileFormExtended;
