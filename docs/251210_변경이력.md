# 변경 이력 (Changelog)

모든 주요 변경 사항을 기록합니다.

---

## [2025-12-07]

### 추가
- 프론트엔드 프로필 폼 확장
  - `ProfileFormExtended.jsx` 생성 (27KB, 다단계 폼)
  - 5단계 Step Form 구현:
    1. 기본 정보 (이름, 생년월일, 연락처, 주소)
    2. 소득/자산 정보 (소득분위, 월소득, 자산, 주택소유)
    3. 가구원 정보 (가구원수, 미성년자, 신혼부부, 노부모)
    4. 희망 지역 (17개 시도 선택, 통근시간)
    5. 특수 자격 (8개 카테고리)
  - TailwindCSS 다크 테마 적용
  - 반응형 디자인 (모바일/태블릿/데스크톱)

- 백엔드 스키마 확장
  - `profile_schema.py` 생성 (10KB)
  - `HouseholdMembers` 중첩 모델
  - `PreferredLocations` 중첩 모델
  - `ProfileSummaryForAI` AI 매칭용 요약 스키마
  - Pydantic v2 호환 (`from_attributes = True`)

### 변경사항
- profiles 테이블 32개 컬럼 대응
  - household_members (JSONB)
  - preferred_locations (JSONB)
  - special_categories (ARRAY)

---

## [2025-12-05]

### 추가
- LH 분양임대공고문 API 직접 연결
  - `LHDirectCrawler` 클래스 추가
  - 17개 시도 지역코드 매핑
  - 페이지네이션 지원 (최대 10페이지)

- SH 서울주택도시공사 웹 크롤러
  - `SHWebCrawler` 클래스 추가
  - HTML 테이블 파싱 (정규표현식)
  - 주택임대/분양 카테고리 지원

- 프로젝트 문서화
  - `docs/` 폴더 생성
  - PROJECT_STATUS.md
  - SETUP_GUIDE.md
  - NEXT_STEPS.md
  - CHANGELOG.md

### 변경
- `crawler.py` 전체 리팩토링 (841줄)
  - 3개 소스 통합 (마이홈포털 + LH + SH)
  - `crawl_and_save()` 함수 통합 결과 반환

### 테스트 결과
- 마이홈포털: HTTP 500 에러
- LH API: 응답 없음 (디버깅 필요)
- SH 크롤러: 30개 수집 성공

---

## [2025-12-04]

### 추가
- Anthropic Claude API 연결
  - `ai_service.py` 생성
  - 프로필 기반 AI 추천 로직

- AI 추천 페이지 (`/ai-recommend`)
  - 프로필 선택 UI
  - 추천 결과 표시
  - 매칭 점수 및 이유 표시

### 변경
- 지역 매칭 로직 개선
  - 시군구가 비어있는 공고도 시도 일치시 매칭
  - 전세임대 등 전국 공고 매칭 가능

- AI 프롬프트 개선
  - 임대유형별 자격 조건 명시
  - 자격 미충족 공고 필터링

### 수정
- 파주시 공고 누락 문제 해결
- 전세임대 17개 시도별 분리 문제 해결

---

## [2025-12-03]

### 추가
- Phase 2: React 프론트엔드
  - Vite + React 설정
  - TailwindCSS 스타일링
  - 페이지: 홈, 공고 목록, 공고 상세, 프로필

- 프로필 관리 기능
  - 프로필 생성/수정 페이지
  - Supabase 연동

### 변경
- 백엔드 API 라우터 정리
- CORS 설정 추가

---

## [2025-12-02]

### 추가
- Phase 1: 기본 크롤러
  - 마이홈포털 API 연결
  - FastAPI 백엔드 구조
  - SQLAlchemy 모델 정의

- Supabase 데이터베이스 연결
  - announcements 테이블
  - profiles 테이블

---

## 버전 규칙

- 날짜 기반 버전 관리
- 각 작업 세션마다 변경 사항 기록
- Claude 대화 종료 전 업데이트

---

## Git 자동 연동 안내

> **중요**: 다운로드한 파일은 `docs/` 폴더에 저장하세요!
> 
> Watchdog이 30초 내 변경 감지 → 자동 커밋 & 푸시
