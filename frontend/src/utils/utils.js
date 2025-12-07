/**
 * utils.js
 * 공통 유틸리티 함수
 * 
 * 생성일: 2025-12-07
 * 목적: 데이터 정제, 유효성 검사 등 재사용 가능한 함수 모음
 * 
 * 저장 경로: C:\Project\housing-agent\frontend\src\utils\utils.js
 */

// ========================================
// 데이터 정제 함수
// ========================================

/**
 * 빈 값을 null로 변환 (재귀적)
 * - 빈 문자열 "" → null
 * - undefined → null
 * - 공백만 있는 문자열 "   " → null
 * - 빈 배열은 유지 []
 * - 중첩 객체도 재귀적으로 처리
 * 
 * @param {any} obj - 정제할 데이터
 * @returns {any} - 정제된 데이터
 */
export const cleanData = (obj) => {
  // null, undefined 처리
  if (obj === null || obj === undefined) {
    return null;
  }
  
  // 문자열: 빈 문자열이면 null, 아니면 trim
  if (typeof obj === 'string') {
    const trimmed = obj.trim();
    return trimmed === '' ? null : trimmed;
  }
  
  // 숫자: 0은 유효한 값이므로 그대로 유지, NaN은 null
  if (typeof obj === 'number') {
    return isNaN(obj) ? null : obj;
  }
  
  // 불리언: 그대로 유지
  if (typeof obj === 'boolean') {
    return obj;
  }
  
  // 배열: 각 요소에 재귀 적용
  if (Array.isArray(obj)) {
    return obj.map(item => cleanData(item));
  }
  
  // Date 객체: 그대로 유지
  if (obj instanceof Date) {
    return obj;
  }
  
  // 객체: 각 속성에 재귀 적용
  if (typeof obj === 'object') {
    const cleaned = {};
    for (const [key, value] of Object.entries(obj)) {
      cleaned[key] = cleanData(value);
    }
    return cleaned;
  }
  
  // 기타: 그대로 반환
  return obj;
};


/**
 * API 요청용 데이터 준비
 * - cleanData 적용
 * - 날짜 형식 검증
 * - 이메일 형식 검증 (빈 값이면 null)
 * 
 * @param {object} formData - 폼 데이터
 * @returns {object} - API 요청용 정제된 데이터
 */
export const prepareForAPI = (formData) => {
  const cleaned = cleanData(formData);
  
  // 추가 검증이 필요한 필드들
  const dateFields = ['birth_date', 'marriage_date'];
  const emailFields = ['email'];
  
  // 날짜 필드: 빈 문자열이거나 유효하지 않으면 null
  dateFields.forEach(field => {
    if (cleaned[field]) {
      const date = new Date(cleaned[field]);
      if (isNaN(date.getTime())) {
        cleaned[field] = null;
      }
    }
  });
  
  // 이메일 필드: 기본적인 형식 검증
  emailFields.forEach(field => {
    if (cleaned[field] && !isValidEmail(cleaned[field])) {
      cleaned[field] = null;
    }
  });
  
  return cleaned;
};


// ========================================
// 유효성 검사 함수
// ========================================

/**
 * 이메일 형식 검증
 * @param {string} email 
 * @returns {boolean}
 */
export const isValidEmail = (email) => {
  if (!email) return false;
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  return emailRegex.test(email);
};


/**
 * 전화번호 형식 검증 (한국)
 * @param {string} phone 
 * @returns {boolean}
 */
export const isValidPhone = (phone) => {
  if (!phone) return false;
  // 010-1234-5678, 01012345678, 010 1234 5678 등 허용
  const phoneRegex = /^01[0-9][-\s]?[0-9]{3,4}[-\s]?[0-9]{4}$/;
  return phoneRegex.test(phone.replace(/\s/g, ''));
};


/**
 * 날짜 형식 검증
 * @param {string} dateStr - YYYY-MM-DD 형식
 * @returns {boolean}
 */
export const isValidDate = (dateStr) => {
  if (!dateStr) return false;
  const date = new Date(dateStr);
  return !isNaN(date.getTime());
};


// ========================================
// 포맷팅 함수
// ========================================

/**
 * 전화번호 포맷팅
 * @param {string} phone - 01012345678
 * @returns {string} - 010-1234-5678
 */
export const formatPhone = (phone) => {
  if (!phone) return '';
  const cleaned = phone.replace(/\D/g, '');
  if (cleaned.length === 11) {
    return `${cleaned.slice(0, 3)}-${cleaned.slice(3, 7)}-${cleaned.slice(7)}`;
  }
  if (cleaned.length === 10) {
    return `${cleaned.slice(0, 3)}-${cleaned.slice(3, 6)}-${cleaned.slice(6)}`;
  }
  return phone;
};


/**
 * 금액 포맷팅 (만원 단위)
 * @param {number} amount - 5000
 * @returns {string} - "5,000만원"
 */
export const formatMoney = (amount) => {
  if (amount === null || amount === undefined) return '';
  return `${amount.toLocaleString()}만원`;
};


/**
 * 날짜 포맷팅
 * @param {string} dateStr - 2025-12-07
 * @returns {string} - 2025년 12월 7일
 */
export const formatDate = (dateStr) => {
  if (!dateStr) return '';
  const date = new Date(dateStr);
  if (isNaN(date.getTime())) return '';
  return `${date.getFullYear()}년 ${date.getMonth() + 1}월 ${date.getDate()}일`;
};


// ========================================
// 소득분위 자동 계산
// ========================================

/**
 * 월소득 기준 소득분위 계산 (2024년 기준 중위소득)
 * 
 * @param {number} monthlyIncome - 월평균 소득 (만원)
 * @param {number} householdSize - 가구원 수
 * @returns {number} - 소득분위 (1~10)
 */
export const calculateIncomeLevel = (monthlyIncome, householdSize = 1) => {
  // 2024년 기준 중위소득 (만원/월)
  const medianIncome = {
    1: 222,   // 1인 가구
    2: 368,   // 2인 가구
    3: 471,   // 3인 가구
    4: 572,   // 4인 가구
    5: 669,   // 5인 가구
    6: 761,   // 6인 가구
    7: 851,   // 7인 가구 이상
  };
  
  const size = Math.min(householdSize, 7);
  const median = medianIncome[size] || medianIncome[1];
  
  // 소득 비율 계산
  const ratio = (monthlyIncome / median) * 100;
  
  // 소득분위 결정 (중위소득 대비 %)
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


/**
 * 소득분위 설명 반환
 * @param {number} level - 소득분위 (1~10)
 * @returns {string}
 */
export const getIncomeLevelDescription = (level) => {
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


// ========================================
// 지역 데이터
// ========================================

/**
 * 시/도 목록
 */
export const SIDO_LIST = [
  '서울특별시', '부산광역시', '대구광역시', '인천광역시', '광주광역시',
  '대전광역시', '울산광역시', '세종특별자치시', '경기도', '강원특별자치도',
  '충청북도', '충청남도', '전북특별자치도', '전라남도', '경상북도',
  '경상남도', '제주특별자치도'
];


/**
 * 시/군/구 목록 (시/도별)
 */
export const SIGUNGU_MAP = {
  '서울특별시': [
    '강남구', '강동구', '강북구', '강서구', '관악구', '광진구', '구로구', '금천구',
    '노원구', '도봉구', '동대문구', '동작구', '마포구', '서대문구', '서초구', '성동구',
    '성북구', '송파구', '양천구', '영등포구', '용산구', '은평구', '종로구', '중구', '중랑구'
  ],
  '부산광역시': [
    '강서구', '금정구', '기장군', '남구', '동구', '동래구', '부산진구', '북구',
    '사상구', '사하구', '서구', '수영구', '연제구', '영도구', '중구', '해운대구'
  ],
  '대구광역시': [
    '남구', '달서구', '달성군', '동구', '북구', '서구', '수성구', '중구', '군위군'
  ],
  '인천광역시': [
    '강화군', '계양구', '남동구', '동구', '미추홀구', '부평구', '서구', '연수구', '옹진군', '중구'
  ],
  '광주광역시': [
    '광산구', '남구', '동구', '북구', '서구'
  ],
  '대전광역시': [
    '대덕구', '동구', '서구', '유성구', '중구'
  ],
  '울산광역시': [
    '남구', '동구', '북구', '울주군', '중구'
  ],
  '세종특별자치시': [
    '세종시'
  ],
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
  '충청북도': [
    '괴산군', '단양군', '보은군', '영동군', '옥천군', '음성군', '제천시', '증평군', '진천군', '청주시', '충주시'
  ],
  '충청남도': [
    '계룡시', '공주시', '금산군', '논산시', '당진시', '보령시', '부여군', '서산시',
    '서천군', '아산시', '예산군', '천안시', '청양군', '태안군', '홍성군'
  ],
  '전북특별자치도': [
    '고창군', '군산시', '김제시', '남원시', '무주군', '부안군', '순창군', '완주군',
    '익산시', '임실군', '장수군', '전주시', '정읍시', '진안군'
  ],
  '전라남도': [
    '강진군', '고흥군', '곡성군', '광양시', '구례군', '나주시', '담양군', '목포시',
    '무안군', '보성군', '순천시', '신안군', '여수시', '영광군', '영암군', '완도군',
    '장성군', '장흥군', '진도군', '함평군', '해남군', '화순군'
  ],
  '경상북도': [
    '경산시', '경주시', '고령군', '구미시', '김천시', '문경시', '봉화군', '상주시',
    '성주군', '안동시', '영덕군', '영양군', '영주시', '영천시', '예천군', '울릉군',
    '울진군', '의성군', '청도군', '청송군', '칠곡군', '포항시'
  ],
  '경상남도': [
    '거제시', '거창군', '고성군', '김해시', '남해군', '밀양시', '사천시', '산청군',
    '양산시', '의령군', '진주시', '창녕군', '창원시', '통영시', '하동군', '함안군', '함양군', '합천군'
  ],
  '제주특별자치도': [
    '서귀포시', '제주시'
  ]
};


/**
 * 시/도 선택에 따른 시/군/구 목록 반환
 * @param {string[]} sidoList - 선택된 시/도 목록
 * @returns {string[]} - 해당하는 모든 시/군/구 목록
 */
export const getSigunguOptions = (sidoList) => {
  if (!sidoList || sidoList.length === 0) return [];
  
  const sigunguSet = new Set();
  sidoList.forEach(sido => {
    const sigungus = SIGUNGU_MAP[sido] || [];
    sigungus.forEach(sigungu => sigunguSet.add(sigungu));
  });
  
  return Array.from(sigunguSet).sort();
};


export default {
  cleanData,
  prepareForAPI,
  isValidEmail,
  isValidPhone,
  isValidDate,
  formatPhone,
  formatMoney,
  formatDate,
  calculateIncomeLevel,
  getIncomeLevelDescription,
  SIDO_LIST,
  SIGUNGU_MAP,
  getSigunguOptions,
};
