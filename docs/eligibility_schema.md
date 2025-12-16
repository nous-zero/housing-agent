# 공고 자격 기준 데이터 구조

## 1. 소득 기준 테이블 (income_standards)

```sql
CREATE TABLE income_standards (
    id SERIAL PRIMARY KEY,
    year INT NOT NULL,                    -- 적용 연도
    category VARCHAR(50) NOT NULL,        -- 유형 (도시근로자, 기준중위소득 등)
    household_size INT NOT NULL,          -- 가구원 수
    percentile INT NOT NULL,              -- 분위 (50, 70, 100, 120, 150 등)
    monthly_income INT NOT NULL,          -- 월 소득 기준 (원)
    region VARCHAR(50) DEFAULT 'all',     -- 지역 (all, seoul, metro, local)
    updated_at TIMESTAMP DEFAULT NOW()
);

-- 2025년 도시근로자 월평균 소득 예시
INSERT INTO income_standards (year, category, household_size, percentile, monthly_income) VALUES
(2025, 'urban_worker', 1, 50, 1944429),
(2025, 'urban_worker', 1, 70, 2722201),
(2025, 'urban_worker', 1, 100, 3888858),
(2025, 'urban_worker', 2, 50, 2896768),
(2025, 'urban_worker', 2, 70, 4055475),
(2025, 'urban_worker', 2, 100, 5793536),
(2025, 'urban_worker', 3, 50, 3866157),
(2025, 'urban_worker', 3, 70, 5412620),
(2025, 'urban_worker', 3, 100, 7732314),
(2025, 'urban_worker', 4, 50, 4355322),
(2025, 'urban_worker', 4, 70, 6097451),
(2025, 'urban_worker', 4, 100, 8710644);
```

## 2. 자산 기준 테이블 (asset_standards)

```sql
CREATE TABLE asset_standards (
    id SERIAL PRIMARY KEY,
    year INT NOT NULL,
    supply_type VARCHAR(50) NOT NULL,     -- 공급유형
    asset_type VARCHAR(30) NOT NULL,      -- 총자산, 자동차가액 등
    max_amount BIGINT NOT NULL,           -- 기준 금액 (원)
    updated_at TIMESTAMP DEFAULT NOW()
);

-- 2025년 자산 기준 예시
INSERT INTO asset_standards (year, supply_type, asset_type, max_amount) VALUES
(2025, 'public_rental', 'total_asset', 361000000),
(2025, 'public_rental', 'car', 37570000),
(2025, 'newlywed', 'total_asset', 361000000),
(2025, 'multi_child', 'total_asset', 361000000);
```

## 3. 공급유형별 자격 조건 테이블 (eligibility_rules)

```sql
CREATE TABLE eligibility_rules (
    id SERIAL PRIMARY KEY,
    supply_type VARCHAR(50) NOT NULL,     -- 신혼부부, 다자녀, 청년 등
    rule_type VARCHAR(30) NOT NULL,       -- age, income, homeless, marriage 등
    operator VARCHAR(10) NOT NULL,        -- >=, <=, ==, between, in
    value_min INT,
    value_max INT,
    value_list TEXT,                      -- JSON array for 'in' operator
    is_required BOOLEAN DEFAULT true,
    priority INT DEFAULT 0,
    description TEXT,
    updated_at TIMESTAMP DEFAULT NOW()
);

-- 신혼부부 자격 조건 예시
INSERT INTO eligibility_rules (supply_type, rule_type, operator, value_min, value_max, description) VALUES
('newlywed', 'marriage_years', '<=', 0, 7, '혼인기간 7년 이내'),
('newlywed', 'homeless', '==', 1, 1, '무주택세대구성원'),
('newlywed', 'income_percentile', '<=', 0, 130, '도시근로자 월평균소득 130% 이하'),
('newlywed', 'asset', '<=', 0, 361000000, '총자산 3.61억 이하');

-- 청년 자격 조건 예시
INSERT INTO eligibility_rules (supply_type, rule_type, operator, value_min, value_max, description) VALUES
('youth', 'age', 'between', 19, 39, '만 19세~39세'),
('youth', 'homeless', '==', 1, 1, '무주택자'),
('youth', 'income_percentile', '<=', 0, 100, '도시근로자 월평균소득 100% 이하');

-- 다자녀 자격 조건 예시
INSERT INTO eligibility_rules (supply_type, rule_type, operator, value_min, value_max, description) VALUES
('multi_child', 'minor_count', '>=', 2, NULL, '미성년 자녀 2명 이상'),
('multi_child', 'homeless', '==', 1, 1, '무주택세대구성원'),
('multi_child', 'income_percentile', '<=', 0, 120, '도시근로자 월평균소득 120% 이하');
```

## 4. 공고별 자격 조건 테이블 (announcement_eligibility)

```sql
CREATE TABLE announcement_eligibility (
    id SERIAL PRIMARY KEY,
    announcement_id INT REFERENCES announcements(id),
    supply_type VARCHAR(50) NOT NULL,     -- 해당 공고의 공급유형
    rule_type VARCHAR(30) NOT NULL,
    operator VARCHAR(10) NOT NULL,
    value_min INT,
    value_max INT,
    value_text TEXT,                      -- 원문 조건 텍스트
    is_parsed BOOLEAN DEFAULT false,      -- AI 파싱 완료 여부
    confidence FLOAT,                     -- 파싱 신뢰도 (0~1)
    created_at TIMESTAMP DEFAULT NOW()
);
```

## 5. 자격 판단 결과 캐싱 (eligibility_cache)

```sql
CREATE TABLE eligibility_cache (
    id SERIAL PRIMARY KEY,
    profile_id INT REFERENCES profiles(id),
    announcement_id INT REFERENCES announcements(id),
    is_eligible BOOLEAN,
    match_score INT,                      -- 0~100
    reasons JSONB,                        -- 판단 근거
    checked_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(profile_id, announcement_id)
);
```
