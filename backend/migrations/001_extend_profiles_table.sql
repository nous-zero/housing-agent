-- ============================================================
-- 프로필 테이블 확장 마이그레이션
-- 
-- 📄 파일명: 001_extend_profiles_table.sql
-- 📂 저장 경로: C:\Project\housing-agent\backend\migrations\
-- 📍 전체 경로: C:\Project\housing-agent\backend\migrations\001_extend_profiles_table.sql
--
-- 실행 방법: Supabase SQL Editor에서 실행
-- 작성일: 2025-12-06
-- ============================================================

-- 1. 기존 profiles 테이블이 없으면 생성
CREATE TABLE IF NOT EXISTS profiles (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    birth_date DATE NOT NULL,
    residence_region VARCHAR(50) NOT NULL,
    residence_district VARCHAR(50),
    household_members INTEGER DEFAULT 1,
    monthly_income INTEGER DEFAULT 0,
    total_assets INTEGER DEFAULT 0,
    car_value INTEGER DEFAULT 0,
    is_homeless BOOLEAN DEFAULT TRUE,
    marital_status VARCHAR(20) DEFAULT 'SINGLE',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE
);

-- ============================================================
-- 2. 신규 필드 추가 (기존 테이블 확장)
-- ============================================================

-- 2.1 거주 정보 확장
ALTER TABLE profiles 
ADD COLUMN IF NOT EXISTS residence_start_date DATE;

COMMENT ON COLUMN profiles.residence_start_date IS '현 주소 거주 시작일';

-- 2.2 무주택 정보 확장
ALTER TABLE profiles 
ADD COLUMN IF NOT EXISTS spouse_is_homeless BOOLEAN DEFAULT TRUE;

ALTER TABLE profiles 
ADD COLUMN IF NOT EXISTS homeless_start_date DATE;

COMMENT ON COLUMN profiles.spouse_is_homeless IS '배우자 무주택 여부';
COMMENT ON COLUMN profiles.homeless_start_date IS '무주택 시작일';

-- 2.3 세대주 정보
ALTER TABLE profiles 
ADD COLUMN IF NOT EXISTS is_householder BOOLEAN DEFAULT TRUE;

COMMENT ON COLUMN profiles.is_householder IS '세대주 여부';

-- 2.4 혼인 정보 확장
ALTER TABLE profiles 
ADD COLUMN IF NOT EXISTS marriage_date DATE;

COMMENT ON COLUMN profiles.marriage_date IS '혼인신고일';

-- 2.5 자녀 정보 (JSON)
ALTER TABLE profiles 
ADD COLUMN IF NOT EXISTS children_info JSONB DEFAULT '[]'::jsonb;

COMMENT ON COLUMN profiles.children_info IS '자녀 정보 [{birth_date, is_adopted}, ...]';

-- 2.6 노부모 부양 정보
ALTER TABLE profiles 
ADD COLUMN IF NOT EXISTS has_elderly_parent BOOLEAN DEFAULT FALSE;

ALTER TABLE profiles 
ADD COLUMN IF NOT EXISTS elderly_parent_care_start DATE;

COMMENT ON COLUMN profiles.has_elderly_parent IS '65세 이상 직계존속 부양 여부';
COMMENT ON COLUMN profiles.elderly_parent_care_start IS '부양 시작일';

-- 2.7 배우자 소득 및 맞벌이 정보
ALTER TABLE profiles 
ADD COLUMN IF NOT EXISTS spouse_monthly_income INTEGER DEFAULT 0;

ALTER TABLE profiles 
ADD COLUMN IF NOT EXISTS is_dual_income BOOLEAN DEFAULT FALSE;

COMMENT ON COLUMN profiles.spouse_monthly_income IS '배우자 월소득 (원)';
COMMENT ON COLUMN profiles.is_dual_income IS '맞벌이 여부';

-- 2.8 청약통장 정보
ALTER TABLE profiles 
ADD COLUMN IF NOT EXISTS subscription_start_date DATE;

ALTER TABLE profiles 
ADD COLUMN IF NOT EXISTS subscription_deposit_count INTEGER DEFAULT 0;

COMMENT ON COLUMN profiles.subscription_start_date IS '청약통장 가입일';
COMMENT ON COLUMN profiles.subscription_deposit_count IS '청약통장 납입 횟수';

-- 2.9 우선공급 자격
ALTER TABLE profiles 
ADD COLUMN IF NOT EXISTS is_welfare_recipient BOOLEAN DEFAULT FALSE;

ALTER TABLE profiles 
ADD COLUMN IF NOT EXISTS is_disabled BOOLEAN DEFAULT FALSE;

ALTER TABLE profiles 
ADD COLUMN IF NOT EXISTS disability_grade INTEGER;

COMMENT ON COLUMN profiles.is_welfare_recipient IS '기초생활수급자/차상위 여부';
COMMENT ON COLUMN profiles.is_disabled IS '장애인 등록 여부';
COMMENT ON COLUMN profiles.disability_grade IS '장애 등급 (1~6)';

-- 2.10 선호 조건
ALTER TABLE profiles 
ADD COLUMN IF NOT EXISTS preferred_housing_types JSONB DEFAULT '[]'::jsonb;

ALTER TABLE profiles 
ADD COLUMN IF NOT EXISTS preferred_regions JSONB DEFAULT '[]'::jsonb;

ALTER TABLE profiles 
ADD COLUMN IF NOT EXISTS max_deposit INTEGER DEFAULT 0;

ALTER TABLE profiles 
ADD COLUMN IF NOT EXISTS max_monthly_rent INTEGER DEFAULT 0;

COMMENT ON COLUMN profiles.preferred_housing_types IS '선호 임대유형';
COMMENT ON COLUMN profiles.preferred_regions IS '선호 지역';
COMMENT ON COLUMN profiles.max_deposit IS '최대 보증금 (원)';
COMMENT ON COLUMN profiles.max_monthly_rent IS '최대 월세 (원)';

-- ============================================================
-- 3. 인덱스 생성
-- ============================================================

-- 지역별 검색을 위한 인덱스
CREATE INDEX IF NOT EXISTS idx_profiles_region 
ON profiles(residence_region, residence_district);

-- 혼인상태별 검색
CREATE INDEX IF NOT EXISTS idx_profiles_marital 
ON profiles(marital_status);

-- 무주택 여부 검색
CREATE INDEX IF NOT EXISTS idx_profiles_homeless 
ON profiles(is_homeless);

-- ============================================================
-- 4. 기존 데이터 기본값 업데이트 (필요 시)
-- ============================================================

-- 기존 레코드에 spouse_is_homeless가 NULL인 경우 TRUE로 설정
UPDATE profiles 
SET spouse_is_homeless = TRUE 
WHERE spouse_is_homeless IS NULL;

-- 기존 레코드에 is_householder가 NULL인 경우 TRUE로 설정
UPDATE profiles 
SET is_householder = TRUE 
WHERE is_householder IS NULL;

-- children_info가 NULL인 경우 빈 배열로 설정
UPDATE profiles 
SET children_info = '[]'::jsonb 
WHERE children_info IS NULL;

-- ============================================================
-- 5. 확인 쿼리
-- ============================================================

-- 테이블 구조 확인
SELECT column_name, data_type, is_nullable, column_default
FROM information_schema.columns
WHERE table_name = 'profiles'
ORDER BY ordinal_position;
