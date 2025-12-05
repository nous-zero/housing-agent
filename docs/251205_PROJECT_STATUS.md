# 프로젝트 현재 상태

> 마지막 업데이트: 2025-12-05

## 프로젝트 개요

**공공임대주택 AI 매칭 서비스** - 사용자 프로필 기반으로 적합한 공공임대주택 공고를 AI가 추천해주는 서비스

## 기술 스택

| 구분 | 기술 |
|------|------|
| 백엔드 | FastAPI + SQLAlchemy |
| 프론트엔드 | React + Vite + TailwindCSS |
| 데이터베이스 | Supabase (PostgreSQL) |
| AI | Anthropic Claude API |
| 크롤링 | aiohttp + 정규표현식 |

## 완료된 작업

### Phase 1: 크롤러 ✅
- [x] 마이홈포털 API 연결
- [x] LH 분양임대공고문 API 연결
- [x] SH 서울주택도시공사 웹 크롤링
- [x] 3개 소스 통합 크롤러
- [x] DB 저장 로직

### Phase 2: 프론트엔드 ✅
- [x] React 프로젝트 설정
- [x] 공고 목록 페이지
- [x] 공고 상세 페이지
- [x] 프로필 입력/수정 페이지
- [x] AI 추천 페이지
- [x] 반응형 디자인

### Phase 3: AI 매칭 ✅
- [x] Anthropic API 연결
- [x] 프로필 기반 추천 로직
- [x] 지역 매칭 개선 (시도만 일치해도 매칭)
- [x] 자격 조건 필터링

## 현재 이슈

### 크롤러 상태 (2025-12-05 테스트)
| 소스 | 상태 | 결과 |
|------|------|------|
| 마이홈포털 | ❌ HTTP 500 에러 | 0개 |
| LH API | ⚠️ 응답 없음 | 0개 |
| SH 크롤러 | ✅ 성공 | 30개 |

### 해결 필요
1. LH API 타임아웃/응답 확인
2. 마이홈포털 API 서버 에러 원인 파악

## 데이터베이스 현황

- announcements 테이블: 약 30개+ 공고
- profiles 테이블: 테스트 프로필 있음

## 파일 구조

```
C:\Project\housing-agent\
├── backend/
│   ├── app/
│   │   ├── api/           # API 라우터
│   │   ├── core/          # 설정 (config.py)
│   │   ├── models/        # DB 모델
│   │   ├── schemas/       # Pydantic 스키마
│   │   └── services/      # 비즈니스 로직
│   │       ├── crawler.py # 통합 크롤러
│   │       └── ai_service.py
│   ├── .env               # 환경변수
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   └── services/
│   └── package.json
└── docs/                  # 프로젝트 문서
```
