# 🏠 Housing Agent (주거 에이전트)

공공임대주택 맞춤 추천 서비스

## 📋 프로젝트 개요

공공임대주택 청약 정보를 자동으로 수집·분석하고, 사용자 조건에 맞는 맞춤형 추천 서비스를 제공합니다.

### 주요 기능
- 🔍 **공고 자동 수집**: LH/SH 등 공공기관 공고 실시간 크롤링
- 🎯 **맞춤 추천**: 사용자 조건 기반 적합 주택 자동 매칭
- ✅ **자격요건 검증**: 소득, 자산, 가구원 등 자격요건 자동 체크
- 🔔 **일정 알림**: 청약 일정 및 마감일 푸시 알림
- ⚠️ **위험도 분석**: 전세사기 예방을 위한 등기/시세 분석

## 🛠 기술 스택

### Backend
- **Framework**: FastAPI + Python 3.11
- **Database**: PostgreSQL
- **ORM**: SQLAlchemy + Alembic
- **Authentication**: JWT

### Frontend
- **Framework**: Next.js 14 + TypeScript
- **Styling**: Tailwind CSS
- **UI Components**: shadcn/ui

### AI Services
- **Document Parsing**: Claude API (Anthropic)
- **Alternative**: Upstage Document AI

### Infrastructure
- **Frontend**: Vercel
- **Backend**: Railway / AWS EC2
- **Database**: Supabase / Railway PostgreSQL

## 📁 프로젝트 구조

```
housing-agent/
├── backend/                 # FastAPI 백엔드
│   ├── app/
│   │   ├── api/            # API 엔드포인트
│   │   ├── core/           # 설정, DB, 보안
│   │   ├── models/         # SQLAlchemy 모델
│   │   ├── schemas/        # Pydantic 스키마
│   │   ├── services/       # 비즈니스 로직
│   │   ├── crawlers/       # 공고 수집 크롤러
│   │   ├── parsers/        # 문서 파싱
│   │   └── utils/          # 유틸리티
│   ├── tests/              # 테스트
│   ├── alembic/            # DB 마이그레이션
│   └── requirements.txt
│
├── frontend/               # Next.js 프론트엔드
│   ├── src/
│   │   ├── app/           # App Router
│   │   ├── components/    # React 컴포넌트
│   │   ├── lib/           # 유틸리티
│   │   └── styles/        # 스타일
│   └── package.json
│
└── README.md
```

## 🚀 시작하기

### Backend

```bash
cd backend

# 가상환경 생성 및 활성화
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 의존성 설치
pip install -r requirements.txt

# 환경변수 설정
cp .env.example .env
# .env 파일 수정

# 서버 실행
uvicorn app.main:app --reload
```

API 문서: http://localhost:8000/docs

### Frontend

```bash
cd frontend

# 의존성 설치
npm install

# 개발 서버 실행
npm run dev
```

http://localhost:3000

## 📅 개발 로드맵

- [x] Phase 1: MVP 기반 구축 (6주)
  - [x] 프로젝트 구조 설정
  - [ ] DB 스키마 구축
  - [ ] 사용자 인증
  - [ ] 공고 수집 크롤러
- [ ] Phase 2: 핵심 기능 개발 (8주)
- [ ] Phase 3: 고도화 및 베타 (6주)
- [ ] Phase 4: 런칭 준비 (4주)

## 📝 라이선스

MIT License

## 👨‍💻 개발자

1인 개발 프로젝트 (AI 도구 활용)
