/**
 * ProfileFormExtended.js
 * 공공임대주택 AI 매칭 서비스 - 확장 프로필 입력 폼
 * 
 * 버전: 5.0
 * 수정일: 2025-12-16
 * 
 * 개선사항 (v5.0):
 * - 9단계로 확장 (기존 5단계)
 * - 예산 범위 추가 (보증금, 월세)
 * - 자동차 가액 추가
 * - 현재 거주지/거주기간 추가
 * - 세대주 여부 추가
 * - 청약통장 상세 (납입횟수, 잔액)
 * - 직장 정보 추가
 * - 특수자격 확장 (장애인, 유공자 등)
 * 
 * 저장 경로: C:\Project\housing-agent\frontend\src\pages\ProfileFormExtended.js
 */

import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate, useParams } from 'react-router-dom';

// ========================================
// 유틸리티 함수
// ========================================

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

const calculateIncomeLevel = (monthlyIncome, householdSize = 1) => {
  if (!monthlyIncome || monthlyIncome <= 0) return null;
  const medianIncome = { 1: 222, 2: 368, 3: 471, 4: 572, 5: 669, 6: 761, 7: 851 };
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
    1: '1분위 (중위소득 30% 이하)',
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

const calculateHomelessPoints = (years) => {
  if (!years || years < 0) return 0;
  if (years < 1) return 2;
  if (years < 2) return 4;
  if (years < 3) return 6;
  if (years < 4) return 8;
  if (years < 5) return 10;
  if (years < 6) return 12;
  if (years < 7) return 14;
  if (years < 8) return 16;
  if (years < 9) return 18;
  if (years < 10) return 20;
  if (years < 11) return 22;
  if (years < 12) return 24;
  if (years < 13) return 26;
  if (years < 14) return 28;
  if (years < 15) return 30;
  return 32;
};

const calculateSubscriptionPoints = (months) => {
  if (!months || months < 0) return 0;
  const years = months / 12;
  if (years < 0.5) return 1;
  if (years < 1) return 2;
  if (years < 2) return 3;
  if (years < 3) return 4;
  if (years < 4) return 5;
  if (years < 5) return 6;
  if (years < 6) return 7;
  if (years < 7) return 8;
  if (years < 8) return 9;
  if (years < 9) return 10;
  if (years < 10) return 11;
  if (years < 11) return 12;
  if (years < 12) return 13;
  if (years < 13) return 14;
  if (years < 14) return 15;
  if (years < 15) return 16;
  return 17;
};

const calculateDependentPoints = (count) => {
  if (!count || count < 0) return 5;
  if (count === 0) return 5;
  if (count === 1) return 10;
  if (count === 2) return 15;
  if (count === 3) return 20;
  if (count === 4) return 25;
  if (count === 5) return 30;
  return 35;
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
  '서울특별시': ['강남구', '강동구', '강북구', '강서구', '관악구', '광진구', '구로구', '금천구', '노원구', '도봉구', '동대문구', '동작구', '마포구', '서대문구', '서초구', '성동구', '성북구', '송파구', '양천구', '영등포구', '용산구', '은평구', '종로구', '중구', '중랑구'],
  '부산광역시': ['강서구', '금정구', '기장군', '남구', '동구', '동래구', '부산진구', '북구', '사상구', '사하구', '서구', '수영구', '연제구', '영도구', '중구', '해운대구'],
  '대구광역시': ['남구', '달서구', '달성군', '동구', '북구', '서구', '수성구', '중구', '군위군'],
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
  '경상북도': ['경산시', '경주시', '고령군', '구미시', '김천시', '문경시', '봉화군', '상주시', '성주군', '안동시', '영덕군', '영양군', '영주시', '영천시', '예천군', '울릉군', '울진군', '의성군', '청도군', '청송군', '칠곡군', '포항시'],
  '경상남도': ['거제시', '거창군', '고성군', '김해시', '남해군', '밀양시', '사천시', '산청군', '양산시', '의령군', '진주시', '창녕군', '창원시', '통영시', '하동군', '함안군', '함양군', '합천군'],
  '제주특별자치도': ['서귀포시', '제주시']
};

const HOUSING_TYPES = [
  { value: 'homeless', label: '무주택자' },
  { value: 'owner', label: '주택 소유' },
  { value: 'renter', label: '임차인 (전세/월세)' },
];

const SUBSCRIPTION_TYPES = [
  { value: 'comprehensive', label: '주택청약종합저축' },
  { value: 'savings', label: '청약저축' },
  { value: 'deposit', label: '청약예금' },
  { value: 'housing', label: '청약부금' },
  { value: 'none', label: '미가입' },
];

const EMPLOYMENT_TYPES = [
  { value: 'employed', label: '재직자 (정규직)' },
  { value: 'contract', label: '재직자 (계약직)' },
  { value: 'self_employed', label: '자영업자' },
  { value: 'freelancer', label: '프리랜서' },
  { value: 'job_seeker', label: '취업준비생' },
  { value: 'student', label: '학생' },
  { value: 'homemaker', label: '주부/무직' },
  { value: 'retired', label: '은퇴자' },
];

const SPECIAL_CATEGORIES = [
  { id: 'newlywed', label: '신혼부부 (혼인 7년 이내)', icon: '💑' },
  { id: 'prospective_newlywed', label: '예비신혼부부 (6개월 내 혼인예정)', icon: '💍' },
  { id: 'single_parent', label: '한부모가족', icon: '👨‍👧' },
  { id: 'multi_child', label: '다자녀가구 (2자녀 이상)', icon: '👨‍👩‍👧‍👦' },
  { id: 'elderly_support', label: '노부모 부양 (65세 이상 3년 이상)', icon: '👴' },
  { id: 'disabled', label: '장애인', icon: '♿' },
  { id: 'veteran', label: '국가유공자', icon: '🎖️' },
  { id: 'multicultural', label: '다문화가정', icon: '🌏' },
  { id: 'north_defector', label: '북한이탈주민', icon: '🕊️' },
  { id: 'youth', label: '청년 (19~39세)', icon: '👨‍🎓' },
  { id: 'senior', label: '고령자 (65세 이상)', icon: '👵' },
  { id: 'first_time', label: '생애최초 주택구입', icon: '🏠' },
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
    active: "w-8 h-8 md:w-10 md:h-10 rounded-full bg-gradient-to-r from-emerald-500 to-teal-500 flex items-center justify-center text-white font-bold shadow-lg text-sm md:text-base",
    completed: "w-8 h-8 md:w-10 md:h-10 rounded-full bg-emerald-500 flex items-center justify-center text-white text-sm md:text-base",
    inactive: "w-8 h-8 md:w-10 md:h-10 rounded-full bg-white/10 flex items-center justify-center text-white/50 text-sm md:text-base",
  },
  checkbox: "w-5 h-5 rounded bg-white/10 border-white/30 text-emerald-500 focus:ring-emerald-500/50",
  select: "w-full px-4 py-3 bg-slate-800 border border-white/20 rounded-xl text-white focus:outline-none focus:ring-2 focus:ring-emerald-500/50 cursor-pointer",
  calculatedBox: "mt-2 p-3 bg-emerald-500/20 border border-emerald-500/50 rounded-lg text-emerald-300 text-sm",
  warningBox: "mt-2 p-3 bg-yellow-500/20 border border-yellow-500/50 rounded-lg text-yellow-300 text-sm",
  infoBox: "mt-2 p-3 bg-blue-500/20 border border-blue-500/50 rounded-lg text-blue-300 text-sm",
};

// ========================================
// Step 1: 기본 정보
// ========================================
const StepBasicInfo = ({ formData, setFormData, errors, onPhoneChange }) => (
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
        <label className={styles.label}>생년월일 *</label>
        <input
          type="date"
          className={`${styles.input} ${errors.birth_date ? 'border-red-500' : ''}`}
          value={formData.birth_date || ''}
          onChange={(e) => setFormData({...formData, birth_date: e.target.value})}
        />
        {errors.birth_date && <p className="mt-1 text-sm text-red-400">{errors.birth_date}</p>}
        <p className="mt-1 text-xs text-white/50">청년/고령자 자격 판단에 사용됩니다</p>
      </div>
      
      <div>
        <label className={styles.label}>연락처 *</label>
        <input
          type="tel"
          className={styles.input}
          placeholder="010-1234-5678"
          value={formData.phone || ''}
          onChange={(e) => onPhoneChange ? onPhoneChange(e.target.value) : setFormData({...formData, phone: e.target.value})}
        />
        <p className="mt-1 text-xs text-white/50">📌 동일 연락처로 등록된 프로필이 있으면 자동으로 불러옵니다</p>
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
  </div>
);

// ========================================
// Step 2: 가구원 정보 (세대주 여부 추가)
// ========================================
const StepHouseholdInfo = ({ formData, setFormData, errors = {} }) => {
  const updateHousehold = (field, value) => {
    const newHousehold = { ...formData.household_members, [field]: value };
    
    if (field === 'total_count' && formData.monthly_income) {
      const newLevel = calculateIncomeLevel(formData.monthly_income, value);
      setFormData({ ...formData, household_members: newHousehold, income_level: newLevel });
    } else {
      setFormData({ ...formData, household_members: newHousehold });
    }
  };
  
  const household = formData.household_members || {};
  
  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-white mb-6">
        <span className="text-emerald-400">02</span> 가구원 정보
      </h2>
      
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
      
      {/* 세대주 여부 (신규) */}
      <div>
        <label className={styles.label}>세대주 여부 *</label>
        <div className="grid grid-cols-2 gap-4 mt-2">
          <label className={`flex items-center p-4 rounded-xl cursor-pointer transition-all ${
            formData.is_household_head === true ? 'bg-emerald-500/20 border-emerald-500' : 'bg-white/5 border-white/20'
          } border`}>
            <input
              type="radio"
              name="is_household_head"
              checked={formData.is_household_head === true}
              onChange={() => setFormData({...formData, is_household_head: true})}
              className="sr-only"
            />
            <span className="text-white">세대주</span>
          </label>
          <label className={`flex items-center p-4 rounded-xl cursor-pointer transition-all ${
            formData.is_household_head === false ? 'bg-emerald-500/20 border-emerald-500' : 'bg-white/5 border-white/20'
          } border`}>
            <input
              type="radio"
              name="is_household_head"
              checked={formData.is_household_head === false}
              onChange={() => setFormData({...formData, is_household_head: false})}
              className="sr-only"
            />
            <span className="text-white">세대원</span>
          </label>
        </div>
        <p className="mt-1 text-xs text-white/50">많은 공고가 세대주 자격을 요구합니다</p>
      </div>
      
      {/* 가구 특성 */}
      <div className="space-y-4">
        <label className={styles.label}>가구 특성</label>
        
        <label className="flex items-center p-4 rounded-xl bg-white/5 border border-white/20 cursor-pointer hover:bg-white/10 transition-all">
          <input
            type="checkbox"
            className={styles.checkbox}
            checked={household.newlywed_status || false}
            onChange={(e) => {
              updateHousehold('newlywed_status', e.target.checked);
              if (!e.target.checked) {
                setFormData(prev => ({ ...prev, marriage_date: null, marital_status: 'single' }));
              } else {
                setFormData(prev => ({ ...prev, marital_status: 'married' }));
              }
            }}
          />
          <span className="ml-3 text-white">💑 신혼부부 (혼인 7년 이내)</span>
        </label>
        
        {household.newlywed_status && (
          <div className="ml-8">
            <label className={styles.label}>혼인 신고일 *</label>
            <input
              type="date"
              className={styles.input}
              value={formData.marriage_date || ''}
              onChange={(e) => setFormData({...formData, marriage_date: e.target.value})}
            />
          </div>
        )}
        
        <label className="flex items-center p-4 rounded-xl bg-white/5 border border-white/20 cursor-pointer hover:bg-white/10 transition-all">
          <input
            type="checkbox"
            className={styles.checkbox}
            checked={household.elderly_parent || false}
            onChange={(e) => updateHousehold('elderly_parent', e.target.checked)}
          />
          <span className="ml-3 text-white">👴 노령 부모 동거 (만 65세 이상)</span>
        </label>
        
        <label className="flex items-center p-4 rounded-xl bg-white/5 border border-white/20 cursor-pointer hover:bg-white/10 transition-all">
          <input
            type="checkbox"
            className={styles.checkbox}
            checked={household.single_parent || false}
            onChange={(e) => updateHousehold('single_parent', e.target.checked)}
          />
          <span className="ml-3 text-white">👨‍👧 한부모가정</span>
        </label>
        
        <label className="flex items-center p-4 rounded-xl bg-white/5 border border-white/20 cursor-pointer hover:bg-white/10 transition-all">
          <input
            type="checkbox"
            className={styles.checkbox}
            checked={household.has_disabled || false}
            onChange={(e) => updateHousehold('has_disabled', e.target.checked)}
          />
          <span className="ml-3 text-white">♿ 장애인 가구원 있음</span>
        </label>
      </div>
      
      {/* 세대원 전원 무주택 확인 */}
      <div>
        <label className={styles.label}>세대원 전원 무주택 여부 *</label>
        <div className="grid grid-cols-2 gap-4 mt-2">
          <label className={`flex items-center p-4 rounded-xl cursor-pointer transition-all ${
            formData.all_members_homeless === true ? 'bg-emerald-500/20 border-emerald-500' : 'bg-white/5 border-white/20'
          } border`}>
            <input
              type="radio"
              name="all_members_homeless"
              checked={formData.all_members_homeless === true}
              onChange={() => setFormData({...formData, all_members_homeless: true})}
              className="sr-only"
            />
            <span className="text-white">✅ 전원 무주택</span>
          </label>
          <label className={`flex items-center p-4 rounded-xl cursor-pointer transition-all ${
            formData.all_members_homeless === false ? 'bg-red-500/20 border-red-500' : 'bg-white/5 border-white/20'
          } border`}>
            <input
              type="radio"
              name="all_members_homeless"
              checked={formData.all_members_homeless === false}
              onChange={() => setFormData({...formData, all_members_homeless: false})}
              className="sr-only"
            />
            <span className="text-white">❌ 유주택자 있음</span>
          </label>
        </div>
        <p className="mt-1 text-xs text-white/50">배우자, 부모, 자녀 등 세대원 전원이 무주택이어야 합니다</p>
      </div>
    </div>
  );
};

// ========================================
// Step 3: 소득/자산 정보 (자동차 가액 추가)
// ========================================
const StepIncomeInfo = ({ formData, setFormData, errors = {} }) => {
  const householdCount = formData.household_members?.total_count || 1;
  const monthlyIncome = formData.monthly_income || 0;
  const calculatedLevel = calculateIncomeLevel(monthlyIncome, householdCount);
  
  const handleIncomeChange = (value) => {
    const income = parseInt(value) || 0;
    const newLevel = calculateIncomeLevel(income, householdCount);
    setFormData({ ...formData, monthly_income: income, income_level: newLevel });
  };
  
  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-white mb-6">
        <span className="text-emerald-400">03</span> 소득 및 자산 정보
      </h2>
      
      <div className={styles.infoBox}>
        👨‍👩‍👧‍👦 현재 가구원 수: <strong>{householdCount}인</strong>
      </div>
      
      <div>
        <label className={styles.label}>월평균 소득 (만원) *</label>
        <input
          type="number"
          className={`${styles.input} ${errors.monthly_income ? 'border-red-500' : ''}`}
          placeholder="300"
          value={formData.monthly_income || ''}
          onChange={(e) => handleIncomeChange(e.target.value)}
        />
        {errors.monthly_income && <p className="mt-1 text-sm text-red-400">{errors.monthly_income}</p>}
        <p className="mt-1 text-xs text-white/50">세전 기준, 가구 전체 합산</p>
        
        {calculatedLevel && (
          <div className={styles.calculatedBox}>
            <p className="font-semibold">📊 자동 계산된 소득분위: {calculatedLevel}분위</p>
            <p className="text-xs mt-1 opacity-80">{getIncomeLevelDescription(calculatedLevel)}</p>
          </div>
        )}
      </div>
      
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div>
          <label className={styles.label}>총 자산 (만원) *</label>
          <input
            type="number"
            className={`${styles.input} ${errors.total_assets ? 'border-red-500' : ''}`}
            placeholder="5000"
            value={formData.total_assets || ''}
            onChange={(e) => setFormData({...formData, total_assets: parseInt(e.target.value) || 0})}
          />
          {errors.total_assets && <p className="mt-1 text-sm text-red-400">{errors.total_assets}</p>}
          <p className="mt-1 text-xs text-white/50">부동산, 금융자산 등 합산 (자동차 제외)</p>
        </div>
        
        {/* 자동차 가액 (신규) */}
        <div>
          <label className={styles.label}>자동차 가액 (만원) *</label>
          <input
            type="number"
            className={`${styles.input} ${errors.car_value ? 'border-red-500' : ''}`}
            placeholder="0"
            value={formData.car_value || ''}
            onChange={(e) => setFormData({...formData, car_value: parseInt(e.target.value) || 0})}
          />
          <p className="mt-1 text-xs text-white/50">무소유 시 0 입력</p>
          
          {formData.car_value > 3757 && (
            <div className="mt-2 p-3 bg-red-500/20 border border-red-500/50 rounded-lg text-red-300 text-sm">
              ⚠️ 자동차 가액 기준 초과 (3,757만원 이하)
            </div>
          )}
        </div>
      </div>
      
      {/* 자산 기준 안내 */}
      <div className={styles.infoBox}>
        <p className="font-semibold mb-1">📌 2025년 자산 기준</p>
        <ul className="text-xs space-y-1 opacity-90">
          <li>• 총자산: 3억 6,100만원 이하</li>
          <li>• 자동차: 3,757만원 이하</li>
        </ul>
      </div>
    </div>
  );
};

// ========================================
// Step 4: 예산 범위 (신규)
// ========================================
const StepBudgetInfo = ({ formData, setFormData, errors = {} }) => {
  const budget = formData.budget || {};
  
  const updateBudget = (field, value) => {
    setFormData({
      ...formData,
      budget: { ...budget, [field]: value }
    });
  };
  
  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-white mb-6">
        <span className="text-emerald-400">04</span> 예산 범위
      </h2>
      
      <p className="text-white/70 text-sm">
        💰 예산에 맞는 공고만 추천받을 수 있습니다
      </p>
      
      {/* 보증금 범위 */}
      <div>
        <label className={styles.label}>보증금 범위 (만원) *</label>
        <div className="grid grid-cols-2 gap-4">
          <div>
            <input
              type="number"
              className={styles.input}
              placeholder="최소 1000"
              value={budget.deposit_min || ''}
              onChange={(e) => updateBudget('deposit_min', parseInt(e.target.value) || 0)}
            />
            <p className="mt-1 text-xs text-white/50">최소</p>
          </div>
          <div>
            <input
              type="number"
              className={styles.input}
              placeholder="최대 5000"
              value={budget.deposit_max || ''}
              onChange={(e) => updateBudget('deposit_max', parseInt(e.target.value) || 0)}
            />
            <p className="mt-1 text-xs text-white/50">최대</p>
          </div>
        </div>
      </div>
      
      {/* 월세 범위 */}
      <div>
        <label className={styles.label}>월세 최대 (만원)</label>
        <input
          type="number"
          className={styles.input}
          placeholder="30"
          value={budget.monthly_rent_max || ''}
          onChange={(e) => updateBudget('monthly_rent_max', parseInt(e.target.value) || 0)}
        />
        <p className="mt-1 text-xs text-white/50">전세(월세 0원)도 포함됩니다</p>
      </div>
      
      {/* 대출 포함 */}
      <div className="space-y-4">
        <label className="flex items-center p-4 rounded-xl bg-white/5 border border-white/20 cursor-pointer hover:bg-white/10 transition-all">
          <input
            type="checkbox"
            className={styles.checkbox}
            checked={budget.include_loan || false}
            onChange={(e) => updateBudget('include_loan', e.target.checked)}
          />
          <span className="ml-3 text-white">💳 전세자금 대출 가능</span>
        </label>
        
        {budget.include_loan && (
          <div className="ml-8">
            <label className={styles.label}>대출 포함 최대 예산 (만원)</label>
            <input
              type="number"
              className={styles.input}
              placeholder="10000"
              value={budget.total_with_loan || ''}
              onChange={(e) => updateBudget('total_with_loan', parseInt(e.target.value) || 0)}
            />
            <p className="mt-1 text-xs text-white/50">자기자금 + 대출 합계</p>
          </div>
        )}
        
        <label className="flex items-center p-4 rounded-xl bg-white/5 border border-white/20 cursor-pointer hover:bg-white/10 transition-all">
          <input
            type="checkbox"
            className={styles.checkbox}
            checked={budget.receive_rent_support || false}
            onChange={(e) => updateBudget('receive_rent_support', e.target.checked)}
          />
          <span className="ml-3 text-white">🏠 월세 지원금 수령 가능</span>
        </label>
        
        {budget.receive_rent_support && (
          <div className="ml-8">
            <label className={styles.label}>월세 지원금 (만원/월)</label>
            <input
              type="number"
              className={styles.input}
              placeholder="20"
              value={budget.rent_support_amount || ''}
              onChange={(e) => updateBudget('rent_support_amount', parseInt(e.target.value) || 0)}
            />
          </div>
        )}
      </div>
      
      {/* 예산 요약 */}
      {(budget.deposit_max || budget.monthly_rent_max) && (
        <div className={styles.calculatedBox}>
          <p className="font-semibold">💰 예산 요약</p>
          <p className="text-xs mt-1">
            보증금: {budget.deposit_min?.toLocaleString() || 0}만원 ~ {budget.deposit_max?.toLocaleString() || '무제한'}만원
          </p>
          <p className="text-xs">
            월세: 최대 {budget.monthly_rent_max?.toLocaleString() || 0}만원
          </p>
          {budget.include_loan && (
            <p className="text-xs">
              대출 포함 최대: {budget.total_with_loan?.toLocaleString() || 0}만원
            </p>
          )}
        </div>
      )}
    </div>
  );
};

// ========================================
// Step 5: 주택/청약 정보
// ========================================
const StepHousingInfo = ({ formData, setFormData, errors = {} }) => {
  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-white mb-6">
        <span className="text-emerald-400">05</span> 주택 및 청약 정보
      </h2>
      
      {/* 주택 소유 여부 */}
      <div>
        <label className={styles.label}>주택 소유 여부 *</label>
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
      
      {/* 무주택 기간 */}
      {formData.housing_status === 'homeless' && (
        <div>
          <label className={styles.label}>무주택 기간 (년) *</label>
          <input
            type="number"
            min="0"
            max="50"
            className={styles.input}
            placeholder="5"
            value={formData.homeless_period_years || ''}
            onChange={(e) => setFormData({...formData, homeless_period_years: parseInt(e.target.value) || 0})}
          />
          
          {formData.homeless_period_years > 0 && (
            <div className={styles.calculatedBox}>
              <p className="font-semibold">🏠 무주택 가점: {calculateHomelessPoints(formData.homeless_period_years)}점 / 32점</p>
            </div>
          )}
        </div>
      )}
      
      {/* 청약통장 유형 */}
      <div>
        <label className={styles.label}>청약통장 유형 *</label>
        <select
          className={styles.select}
          value={formData.subscription_type || 'none'}
          onChange={(e) => setFormData({...formData, subscription_type: e.target.value})}
        >
          {SUBSCRIPTION_TYPES.map((type) => (
            <option key={type.value} value={type.value}>{type.label}</option>
          ))}
        </select>
      </div>
      
      {formData.subscription_type && formData.subscription_type !== 'none' && (
        <>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <label className={styles.label}>청약통장 가입 기간 (개월) *</label>
              <input
                type="number"
                className={styles.input}
                placeholder="24"
                value={formData.subscription_months || ''}
                onChange={(e) => setFormData({...formData, subscription_months: parseInt(e.target.value) || 0})}
              />
              
              {formData.subscription_months > 0 && (
                <div className={styles.calculatedBox}>
                  <p className="font-semibold">📅 청약통장 가점: {calculateSubscriptionPoints(formData.subscription_months)}점 / 17점</p>
                </div>
              )}
            </div>
            
            <div>
              <label className={styles.label}>납입 횟수 (회)</label>
              <input
                type="number"
                className={styles.input}
                placeholder="24"
                value={formData.subscription_payment_count || ''}
                onChange={(e) => setFormData({...formData, subscription_payment_count: parseInt(e.target.value) || 0})}
              />
              <p className="mt-1 text-xs text-white/50">국민주택: 24회 이상 필요</p>
            </div>
          </div>
          
          <div>
            <label className={styles.label}>청약통장 잔액 (만원)</label>
            <input
              type="number"
              className={styles.input}
              placeholder="500"
              value={formData.subscription_balance || ''}
              onChange={(e) => setFormData({...formData, subscription_balance: parseInt(e.target.value) || 0})}
            />
            <p className="mt-1 text-xs text-white/50">민영주택: 지역별 예치금 기준 충족 필요</p>
          </div>
        </>
      )}
    </div>
  );
};

// ========================================
// Step 6: 현재 거주지 정보 (신규)
// ========================================
const StepResidenceInfo = ({ formData, setFormData, errors = {} }) => {
  const residence = formData.residence || {};
  
  const updateResidence = (field, value) => {
    setFormData(prev => ({
      ...prev,
      residence: { ...(prev.residence || {}), [field]: value }
    }));
  };
  
  // 시/도 변경 시 sigungu 초기화
  const handleSidoChange = (newSido) => {
    setFormData(prev => ({
      ...prev,
      residence: { ...(prev.residence || {}), sido: newSido, sigungu: '' }
    }));
  };
  
  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-white mb-6">
        <span className="text-emerald-400">06</span> 현재 거주지 정보
      </h2>
      
      <p className="text-white/70 text-sm">
        📍 거주지역 요건 판단에 사용됩니다 (예: "서울시 1년 이상 거주")
      </p>
      
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div>
          <label className={styles.label}>현재 거주 시/도 *</label>
          <select
            className={styles.select}
            value={residence.sido || ''}
            onChange={(e) => handleSidoChange(e.target.value)}
          >
            <option value="">선택하세요</option>
            {SIDO_LIST.map((sido) => (
              <option key={sido} value={sido}>{sido}</option>
            ))}
          </select>
        </div>
        
        <div>
          <label className={styles.label}>현재 거주 시/군/구</label>
          <select
            className={styles.select}
            value={residence.sigungu || ''}
            onChange={(e) => updateResidence('sigungu', e.target.value)}
            disabled={!residence.sido}
          >
            <option value="">선택하세요</option>
            {(SIGUNGU_MAP[residence.sido] || []).map((sigungu) => (
              <option key={sigungu} value={sigungu}>{sigungu}</option>
            ))}
          </select>
        </div>
      </div>
      
      <div>
        <label className={styles.label}>현재 주소 상세</label>
        <input
          type="text"
          className={styles.input}
          placeholder="OO동 OO아파트 101동 1001호"
          value={residence.address_detail || ''}
          onChange={(e) => updateResidence('address_detail', e.target.value)}
        />
      </div>
      
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div>
          <label className={styles.label}>현재 거주 기간 (개월) *</label>
          <input
            type="number"
            min="0"
            className={styles.input}
            placeholder="24"
            value={residence.duration_months || ''}
            onChange={(e) => updateResidence('duration_months', parseInt(e.target.value) || 0)}
          />
          <p className="mt-1 text-xs text-white/50">
            {residence.duration_months >= 12 
              ? `✅ ${Math.floor(residence.duration_months / 12)}년 ${residence.duration_months % 12}개월 거주`
              : '지역 거주 요건 확인용'}
          </p>
        </div>
        
        <div>
          <label className={styles.label}>전입신고일</label>
          <input
            type="date"
            className={styles.input}
            value={residence.move_in_date || ''}
            onChange={(e) => updateResidence('move_in_date', e.target.value)}
          />
        </div>
      </div>
    </div>
  );
};

// ========================================
// Step 7: 희망 지역
// ========================================
const StepLocationPreference = ({ formData, setFormData, errors = {} }) => {
  const locations = formData.preferred_locations || { sido_list: [], sigungu_list: [] };
  const selectedSidoList = locations.sido_list || [];
  const selectedSigunguList = locations.sigungu_list || [];
  
  const toggleSido = (sido) => {
    const currentList = locations.sido_list || [];
    let newSidoList;
    let newSigunguList = locations.sigungu_list || [];
    
    if (currentList.includes(sido)) {
      newSidoList = currentList.filter(s => s !== sido);
      const removedSigungus = SIGUNGU_MAP[sido] || [];
      newSigunguList = newSigunguList.filter(sg => !removedSigungus.includes(sg));
    } else {
      newSidoList = [...currentList, sido];
    }
    
    setFormData(prev => ({
      ...prev,
      preferred_locations: { ...(prev.preferred_locations || {}), sido_list: newSidoList, sigungu_list: newSigunguList }
    }));
  };
  
  const toggleSigungu = (sido, sigungu) => {
    const currentList = locations.sigungu_list || [];
    const newList = currentList.includes(sigungu)
      ? currentList.filter(s => s !== sigungu)
      : [...currentList, sigungu];
    
    setFormData(prev => ({
      ...prev,
      preferred_locations: { ...(prev.preferred_locations || {}), sigungu_list: newList }
    }));
  };
  
  // 시/도 짧은 이름
  const getShortName = (sido) => {
    return sido.replace('특별시', '').replace('광역시', '').replace('특별자치시', '').replace('특별자치도', '').replace('도', '');
  };
  
  // 해당 시/도에서 선택된 시/군/구 개수
  const getSelectedCountForSido = (sido) => {
    const sigungus = SIGUNGU_MAP[sido] || [];
    return selectedSigunguList.filter(sg => sigungus.includes(sg)).length;
  };
  
  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-white mb-6">
        <span className="text-emerald-400">07</span> 희망 지역
      </h2>
      
      {/* 시/도 선택 */}
      <div>
        <label className={styles.label}>희망 시/도 (복수 선택 가능) *</label>
        {errors.locations && <p className="mb-2 text-sm text-red-400">❌ {errors.locations}</p>}
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3 mt-3">
          {SIDO_LIST.map((sido) => (
            <label
              key={sido}
              className={`flex items-center justify-between p-3 rounded-xl cursor-pointer transition-all text-sm ${
                selectedSidoList.includes(sido)
                  ? 'bg-emerald-500/20 border-emerald-500 text-emerald-300'
                  : 'bg-white/5 border-white/20 text-white/80'
              } border hover:bg-white/10`}
            >
              <input
                type="checkbox"
                className="sr-only"
                checked={selectedSidoList.includes(sido)}
                onChange={() => toggleSido(sido)}
              />
              <span>{getShortName(sido)}</span>
              {selectedSidoList.includes(sido) && getSelectedCountForSido(sido) > 0 && (
                <span className="text-xs bg-teal-500 text-white px-1.5 py-0.5 rounded-full">
                  {getSelectedCountForSido(sido)}
                </span>
              )}
            </label>
          ))}
        </div>
      </div>
      
      {/* 선택된 시/도별 시/군/구 - 각각 별도 박스 */}
      {selectedSidoList.map((sido) => (
        <div key={sido} className="p-4 bg-slate-800/50 rounded-xl border border-emerald-500/30">
          <div className="flex items-center justify-between mb-3">
            <p className="text-emerald-400 font-semibold">📍 {sido}</p>
            <span className="text-xs text-white/50">
              {getSelectedCountForSido(sido) > 0 
                ? `${getSelectedCountForSido(sido)}개 선택됨` 
                : '전체 지역'}
            </span>
          </div>
          <div className="grid grid-cols-3 md:grid-cols-5 lg:grid-cols-6 gap-2">
            {(SIGUNGU_MAP[sido] || []).map((sigungu) => (
              <label
                key={`${sido}-${sigungu}`}
                className={`flex items-center justify-center p-2 rounded-lg cursor-pointer transition-all text-xs text-center ${
                  selectedSigunguList.includes(sigungu)
                    ? 'bg-teal-500 text-white font-semibold'
                    : 'bg-white/5 border border-white/10 text-white/70 hover:bg-white/10'
                }`}
              >
                <input
                  type="checkbox"
                  className="sr-only"
                  checked={selectedSigunguList.includes(sigungu)}
                  onChange={() => toggleSigungu(sido, sigungu)}
                />
                <span>{sigungu}</span>
              </label>
            ))}
          </div>
        </div>
      ))}
      
      {/* 선택 결과 요약 */}
      {selectedSidoList.length > 0 && (
        <div className={styles.calculatedBox}>
          <p className="font-semibold mb-2">✅ 선택된 희망 지역</p>
          {selectedSidoList.map(sido => {
            const selectedInSido = selectedSigunguList.filter(sg => 
              (SIGUNGU_MAP[sido] || []).includes(sg)
            );
            return (
              <p key={sido} className="text-sm">
                <span className="text-emerald-400">{getShortName(sido)}:</span>{' '}
                {selectedInSido.length > 0 ? selectedInSido.join(', ') : '전체'}
              </p>
            );
          })}
        </div>
      )}
    </div>
  );
};

// ========================================
// Step 8: 직장 정보 (신규)
// ========================================
const StepEmploymentInfo = ({ formData, setFormData, errors = {} }) => {
  const employment = formData.employment || {};
  
  const updateEmployment = (field, value) => {
    setFormData(prev => ({
      ...prev,
      employment: { ...(prev.employment || {}), [field]: value }
    }));
  };
  
  // 시/도 변경 시 sigungu 초기화
  const handleSidoChange = (newSido) => {
    setFormData(prev => ({
      ...prev,
      employment: { ...(prev.employment || {}), sido: newSido, sigungu: '' }
    }));
  };
  
  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-white mb-6">
        <span className="text-emerald-400">08</span> 직장 정보
      </h2>
      
      <p className="text-white/70 text-sm">
        💼 직장 소재지 요건 및 소득 증빙에 사용됩니다
      </p>
      
      {/* 고용 형태 */}
      <div>
        <label className={styles.label}>고용 형태 *</label>
        <select
          className={styles.select}
          value={employment.type || ''}
          onChange={(e) => updateEmployment('type', e.target.value)}
        >
          <option value="">선택하세요</option>
          {EMPLOYMENT_TYPES.map((type) => (
            <option key={type.value} value={type.value}>{type.label}</option>
          ))}
        </select>
      </div>
      
      {employment.type && !['job_seeker', 'student', 'homemaker', 'retired'].includes(employment.type) && (
        <>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <label className={styles.label}>직장 소재지 (시/도)</label>
              <select
                className={styles.select}
                value={employment.sido || ''}
                onChange={(e) => handleSidoChange(e.target.value)}
              >
                <option value="">선택하세요</option>
                {SIDO_LIST.map((sido) => (
                  <option key={sido} value={sido}>{sido}</option>
                ))}
              </select>
            </div>
            
            <div>
              <label className={styles.label}>직장 소재지 (시/군/구)</label>
              <select
                className={styles.select}
                value={employment.sigungu || ''}
                onChange={(e) => updateEmployment('sigungu', e.target.value)}
                disabled={!employment.sido}
              >
                <option value="">선택하세요</option>
                {(SIGUNGU_MAP[employment.sido] || []).map((sigungu) => (
                  <option key={sigungu} value={sigungu}>{sigungu}</option>
                ))}
              </select>
            </div>
          </div>
          
          <div>
            <label className={styles.label}>재직 기간 (개월)</label>
            <input
              type="number"
              min="0"
              className={styles.input}
              placeholder="24"
              value={employment.duration_months || ''}
              onChange={(e) => updateEmployment('duration_months', parseInt(e.target.value) || 0)}
            />
          </div>
        </>
      )}
    </div>
  );
};

// ========================================
// Step 9: 특수 자격 및 확인
// ========================================
const StepSpecialQualifications = ({ formData, setFormData }) => {
  const toggleCategory = (categoryId) => {
    const currentList = formData.special_categories || [];
    const newList = currentList.includes(categoryId)
      ? currentList.filter(c => c !== categoryId)
      : [...currentList, categoryId];
    setFormData({...formData, special_categories: newList});
  };
  
  const totalPoints = 
    calculateHomelessPoints(formData.homeless_period_years || 0) +
    calculateDependentPoints((formData.household_members?.total_count || 1) - 1) +
    calculateSubscriptionPoints(formData.subscription_months || 0);
  
  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-white mb-6">
        <span className="text-emerald-400">09</span> 특수 자격 및 최종 확인
      </h2>
      
      <p className="text-white/70">해당하는 특수 자격을 모두 선택하세요.</p>
      
      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        {SPECIAL_CATEGORIES.map((category) => (
          <label
            key={category.id}
            className={`flex items-center p-3 rounded-xl cursor-pointer transition-all ${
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
            <span className="ml-3 text-white text-sm">{category.icon} {category.label}</span>
          </label>
        ))}
      </div>
      
      {/* 메모 */}
      <div>
        <label className={styles.label}>추가 메모 (선택사항)</label>
        <textarea
          className={`${styles.input} min-h-[100px] resize-none`}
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
          <p>• 가구원: {formData.household_members?.total_count || 1}인 / 세대주: {formData.is_household_head ? '예' : '아니오'}</p>
          <p>• 월소득: {formData.monthly_income ? `${formData.monthly_income.toLocaleString()}만원` : '-'}</p>
          <p>• 총자산: {formData.total_assets ? `${formData.total_assets.toLocaleString()}만원` : '-'} / 자동차: {formData.car_value ? `${formData.car_value.toLocaleString()}만원` : '0만원'}</p>
          <p>• 예산: 보증금 {formData.budget?.deposit_max?.toLocaleString() || '-'}만원 / 월세 {formData.budget?.monthly_rent_max?.toLocaleString() || '-'}만원</p>
          <p>• 무주택: {formData.homeless_period_years || 0}년</p>
          <p>• 청약통장: {formData.subscription_months || 0}개월</p>
          <p>• 희망지역: {(formData.preferred_locations?.sido_list || []).join(', ') || '-'}</p>
          <p>• 특수자격: {(formData.special_categories || []).length}개 선택</p>
        </div>
        
        {/* 가점 합계 */}
        <div className="mt-4 p-3 bg-emerald-500/20 border border-emerald-500/50 rounded-lg">
          <p className="text-emerald-300 font-semibold">🎯 예상 청약 가점: {totalPoints}점 / 84점</p>
          <div className="text-xs text-emerald-300/80 mt-1">
            무주택 {calculateHomelessPoints(formData.homeless_period_years || 0)}점 + 
            부양가족 {calculateDependentPoints((formData.household_members?.total_count || 1) - 1)}점 + 
            청약통장 {calculateSubscriptionPoints(formData.subscription_months || 0)}점
          </div>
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
    // 기본 정보
    name: '',
    birth_date: '',
    phone: '',
    email: '',
    
    // 가구 정보
    is_household_head: true,
    all_members_homeless: true,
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
    marital_status: 'single',
    
    // 소득/자산
    income_level: null,
    monthly_income: null,
    total_assets: null,
    car_value: 0,
    
    // 예산 범위 (신규)
    budget: {
      deposit_min: null,
      deposit_max: null,
      monthly_rent_max: null,
      include_loan: false,
      total_with_loan: null,
      receive_rent_support: false,
      rent_support_amount: null,
    },
    
    // 주택/청약
    housing_status: 'homeless',
    homeless_period_years: null,
    subscription_type: 'none',
    subscription_months: null,
    subscription_payment_count: null,
    subscription_balance: null,
    
    // 현재 거주지 (신규)
    residence: {
      sido: '',
      sigungu: '',
      address_detail: '',
      duration_months: null,
      move_in_date: '',
    },
    
    // 희망 지역
    preferred_locations: {
      sido_list: [],
      sigungu_list: [],
    },
    
    // 직장 정보 (신규)
    employment: {
      type: '',
      sido: '',
      sigungu: '',
      duration_months: null,
    },
    
    // 특수 자격
    special_categories: [],
    notes: '',
  });
  const [errors, setErrors] = useState({});
  const [isLoading, setIsLoading] = useState(false);
  const [saveMessage, setSaveMessage] = useState('');
  
  const totalSteps = 9;
  const API_BASE = 'http://localhost:8000/api/v1';
  
  // 기존 프로필 로드
  const fetchProfile = useCallback(async () => {
    try {
      const response = await fetch(`${API_BASE}/profiles/${id}`);
      if (response.ok) {
        const data = await response.json();
        setFormData(prev => ({...prev, ...data}));
      }
    } catch (error) {
      console.error('프로필 로드 실패:', error);
    }
  }, [id]);
  
  const isLoggedIn = useCallback(() => {
    const token = localStorage.getItem('token');
    return !!token;
  }, []);
  
  const fetchMyProfile = useCallback(async () => {
    if (!isLoggedIn()) {
      console.log('로그인되지 않음');
      return;
    }
    
    try {
      const token = localStorage.getItem('token');
      if (token) {
        const response = await fetch(`${API_BASE}/profiles/me`, {
          headers: { 'Authorization': `Bearer ${token}` }
        });
        
        if (response.ok) {
          const profile = await response.json();
          console.log('프로필 로드됨:', profile.name);
          setFormData(prev => ({...prev, ...profile}));
          setSaveMessage('📋 기존 프로필을 불러왔습니다.');
        }
      }
    } catch (error) {
      console.error('프로필 자동 로드 실패:', error);
    }
  }, [isLoggedIn]);
  
  const handlePhoneChange = async (phone) => {
    setFormData(prev => ({...prev, phone}));
  };
  
  useEffect(() => {
    if (isEditMode) {
      fetchProfile();
    } else {
      fetchMyProfile();
    }
  }, [isEditMode, fetchProfile, fetchMyProfile]);
  
  // 유효성 검사
  const validateStep = (step) => {
    const newErrors = {};
    const household = formData.household_members || {};
    
    switch (step) {
      case 1:
        if (!formData.name?.trim()) newErrors.name = '이름을 입력해주세요';
        if (!formData.birth_date) newErrors.birth_date = '생년월일을 입력해주세요';
        break;
      case 2:
        if (!household.total_count || household.total_count < 1) {
          newErrors.household = '가구원 수를 입력해주세요';
        }
        break;
      case 3:
        if (!formData.monthly_income || formData.monthly_income <= 0) {
          newErrors.monthly_income = '월소득을 입력해주세요';
        }
        break;
      case 4:
        // 예산은 선택
        break;
      case 5:
        if (!formData.housing_status) {
          newErrors.housing_status = '주택 소유 여부를 선택해주세요';
        }
        break;
      case 6:
        // 거주지 선택
        break;
      case 7:
        if (!formData.preferred_locations?.sido_list?.length) {
          newErrors.locations = '희망 지역을 선택해주세요';
        }
        break;
      case 8:
        // 직장 선택
        break;
      case 9:
        // 특수자격 선택
        break;
      default:
        break;
    }
    
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };
  
  const handleNext = () => {
    if (validateStep(currentStep)) {
      setCurrentStep(prev => Math.min(prev + 1, totalSteps));
    }
  };
  
  const handlePrev = () => {
    setCurrentStep(prev => Math.max(prev - 1, 1));
  };
  
  const handleSubmit = async () => {
    if (!validateStep(currentStep)) return;
    
    setIsLoading(true);
    setSaveMessage('');
    
    const cleanedData = cleanData(formData);
    
    try {
      const url = isEditMode ? `${API_BASE}/profiles/${id}` : `${API_BASE}/profiles`;
      const token = localStorage.getItem('token');
      const headers = { 'Content-Type': 'application/json' };
      if (token) headers['Authorization'] = `Bearer ${token}`;
      
      const response = await fetch(url, {
        method: isEditMode ? 'PUT' : 'POST',
        headers: headers,
        body: JSON.stringify(cleanedData),
      });
      
      if (response.ok) {
        setSaveMessage('✅ 프로필이 저장되었습니다!');
        setTimeout(() => navigate('/recommendations'), 2000);
      } else {
        let errorMessage = '서버 오류';
        try {
          const errorData = await response.json();
          errorMessage = errorData.detail || JSON.stringify(errorData);
        } catch (e) {
          errorMessage = `HTTP ${response.status} 오류`;
        }
        setSaveMessage(`❌ 저장 실패: ${errorMessage}`);
      }
    } catch (error) {
      console.error('저장 에러:', error);
      setSaveMessage(`❌ 서버 연결 실패`);
    } finally {
      setIsLoading(false);
    }
  };
  
  const renderStepContent = () => {
    switch (currentStep) {
      case 1: return <StepBasicInfo formData={formData} setFormData={setFormData} errors={errors} onPhoneChange={handlePhoneChange} />;
      case 2: return <StepHouseholdInfo formData={formData} setFormData={setFormData} errors={errors} />;
      case 3: return <StepIncomeInfo formData={formData} setFormData={setFormData} errors={errors} />;
      case 4: return <StepBudgetInfo formData={formData} setFormData={setFormData} errors={errors} />;
      case 5: return <StepHousingInfo formData={formData} setFormData={setFormData} errors={errors} />;
      case 6: return <StepResidenceInfo formData={formData} setFormData={setFormData} errors={errors} />;
      case 7: return <StepLocationPreference formData={formData} setFormData={setFormData} errors={errors} />;
      case 8: return <StepEmploymentInfo formData={formData} setFormData={setFormData} errors={errors} />;
      case 9: return <StepSpecialQualifications formData={formData} setFormData={setFormData} />;
      default: return null;
    }
  };
  
  const stepNames = ['기본', '가구', '소득', '예산', '주택', '거주지', '희망', '직장', '확인'];
  
  return (
    <div className={styles.container}>
      <div className="max-w-3xl mx-auto px-4 py-8">
        <div className="text-center mb-8">
          <h1 className="text-3xl md:text-4xl font-bold text-white mb-2">
            프로필 {isEditMode ? '수정' : '등록'}
          </h1>
          <p className="text-white/60">AI가 맞춤 공고를 추천하기 위해 정보를 입력해주세요</p>
        </div>
        
        {/* 단계 표시기 (9단계) */}
        <div className="flex justify-center items-center mb-8 overflow-x-auto">
          {[1, 2, 3, 4, 5, 6, 7, 8, 9].map((step, index) => (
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
                title={stepNames[index]}
              >
                {step < currentStep ? '✓' : step}
              </button>
              {index < 8 && (
                <div className={`w-4 md:w-8 h-1 mx-0.5 rounded ${
                  step < currentStep ? 'bg-emerald-500' : 'bg-white/20'
                }`} />
              )}
            </React.Fragment>
          ))}
        </div>
        
        {/* 현재 단계 이름 */}
        <p className="text-center text-white/60 text-sm mb-4">
          {stepNames[currentStep - 1]} ({currentStep}/{totalSteps})
        </p>
        
        <div className={`${styles.card} p-6 md:p-8`}>
          {renderStepContent()}
          
          {saveMessage && (
            <div className={`mt-6 p-4 rounded-xl text-center ${
              saveMessage.includes('✅') ? 'bg-emerald-500/20 text-emerald-300' : 'bg-red-500/20 text-red-300'
            }`}>
              {saveMessage}
            </div>
          )}
          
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
        
        <p className="text-center text-white/40 text-sm mt-6">
          * 표시된 항목은 필수 입력입니다.
        </p>
      </div>
    </div>
  );
};

export default ProfileFormExtended;
