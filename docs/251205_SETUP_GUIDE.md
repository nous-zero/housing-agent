# 환경 설정 가이드

## 필수 환경 변수

### 백엔드 (.env)

경로: `C:\Project\housing-agent\backend\.env`

```env
# 데이터베이스 (Supabase)
DATABASE_URL=postgresql+asyncpg://postgres.kpfdoaflzgufsgswwsgj:Hosun2010*!@aws-0-ap-northeast-2.pooler.supabase.com:6543/postgres

# 공공데이터포털 API
DATA_GO_KR_API_KEY=a1769b3a1d0d544aaa860303b6513bcc45ca122269356b4b1cfd8b62783f074c

# Anthropic AI
ANTHROPIC_API_KEY=sk-ant-api03-... (실제 키로 교체)
```

## 서버 실행 방법

### 백엔드

```cmd
cd C:\Project\housing-agent\backend
uvicorn app.main:app --reload
```
- 주소: http://localhost:8000
- API 문서: http://localhost:8000/docs

### 프론트엔드

```cmd
cd C:\Project\housing-agent\frontend
npm run dev
```
- 주소: http://localhost:5173

## API 엔드포인트

### 공고 (Announcements)
| 메서드 | 경로 | 설명 |
|--------|------|------|
| GET | /api/v1/announcements | 공고 목록 |
| GET | /api/v1/announcements/{id} | 공고 상세 |
| POST | /api/v1/announcements/crawl | 크롤링 실행 |

### 프로필 (Profiles)
| 메서드 | 경로 | 설명 |
|--------|------|------|
| GET | /api/v1/profiles | 프로필 조회 |
| POST | /api/v1/profiles | 프로필 생성 |
| PUT | /api/v1/profiles/{id} | 프로필 수정 |

### AI 추천
| 메서드 | 경로 | 설명 |
|--------|------|------|
| POST | /api/v1/ai/recommend | AI 추천 요청 |

## 외부 API 정보

### 1. 마이홈포털 API
- 엔드포인트: http://apis.data.go.kr/1613000/OpenAnnouncementApi
- 용도: 전국 공공임대/분양 공고

### 2. LH 분양임대공고문 API
- 엔드포인트: http://apis.data.go.kr/B552555/lhLeaseNoticeInfo1/lhLeaseNoticeInfo1
- 용도: LH 직접 공급 공고
- 트래픽: 10,000건/일

### 3. SH 서울주택도시공사
- URL: https://www.i-sh.co.kr/app/lay2/program/S48T1581C563/www/brd/m_247/list.do
- 용도: 서울 지역 SH 공고
- 방식: 웹 크롤링 (API 없음)

## Supabase 정보

- 프로젝트 URL: https://kpfdoaflzgufsgswwsgj.supabase.co
- 리전: ap-northeast-2 (서울)

## 트러블슈팅

### 백엔드 서버 안 켜질 때
```cmd
pip install -r requirements.txt
```

### 프론트엔드 안 될 때
```cmd
npm install
```

### DB 연결 안 될 때
- .env 파일 DATABASE_URL 확인
- Supabase 대시보드에서 프로젝트 상태 확인
