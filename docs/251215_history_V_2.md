# 공공임대주택 AI 매칭 서비스 - 개발 히스토리 V2

> 작성일: 2025-12-15
> 기간: 2025-12-05 ~ 2025-12-15
> 이전 히스토리: 251205_history_V_1.txt

---

## 📅 2025-12-07

### 완료된 작업

#### 1. DB 스키마 확장 (Supabase)
- profiles 테이블 32개 컬럼으로 확장
- 소득정보, 가구정보, 지역정보 등 상세 필드 추가

#### 2. 백엔드 API 수정
- `profiles` 라우터 추가 완료
- `/api/v1/profiles` 엔드포인트 활성화
- Swagger UI에서 "프로필" 태그 확인

#### 3. 파일 변경 목록
| 파일 | 변경 내용 |
|------|-----------|
| `backend/app/api/v1/router.py` | profiles 라우터 import 및 등록 추가 |
| `backend/app/api/v1/endpoints/profiles.py` | 프로필 CRUD API 구현 |
| `backend/app/schemas/profile_schema.py` | 32개 필드 Pydantic 스키마 |

---

## 📅 2025-12-10

### 완료된 작업

#### 1. 프론트엔드 폼 확장
- 다단계 입력 폼 (Step Form) 구현
- 기본정보, 소득정보, 가구정보, 지역정보 단계별 입력

#### 2. 크롤러 디버깅
- 테스트 스크립트 작성 (`test_crawler.py`)
- 이모지 인코딩 에러 해결 (cp949 → utf-8)

---

## 📅 2025-12-12 ~ 2025-12-15

### 주요 이슈 및 해결

#### 1. AI 추천 시스템 지역 매칭 오류

**문제점:**
- 사용자 희망지역: "경기도 파주시"
- 잘못 추천됨: 양주시, 창원가포 등 다른 지역
- 누락됨: 다자녀 전세임대 (매칭되어야 할 공고)

**원인 분석:**
1. 지역 매칭 로직이 시도 전체를 매칭 (시군구 무시)
2. DB 쿼리 limit으로 관련 공고 제외
3. 프로필 정보가 AI 분석에 제대로 전달 안 됨

**해결:**
- 5가지 공고 지역 유형 분류 로직 추가:
  - `nationwide`: 전국 공고
  - `jeonse`: 전세임대 (시도만 일치해도 OK)
  - `jeonse_nationwide`: "OO시 외" 형태의 전세임대
  - `multi_region`: 여러 지역 대상
  - `specific_district`: 특정 시군구 대상
- 제목에서 실제 지역 파싱 로직 추가

#### 2. analyze_eligibility 함수 인자 불일치 에러

**에러 메시지:**
```
TypeError: AIMatcherService.analyze_eligibility() got an unexpected keyword argument 'announcement'
```

**원인:**
- `ai.py`에서 호출: `announcement=announcement_dict`
- `ai_matcher.py` 정의: `announcement_id: int`

**해결 방향:**
- `ai_matcher.py`의 `analyze_eligibility` 함수가 두 가지 방식 모두 지원하도록 수정:
```python
async def analyze_eligibility(
    self, 
    db: AsyncSession, 
    user_profile: dict, 
    announcement_id: int = None, 
    announcement: dict = None
) -> dict:
```

#### 3. 신혼부부 오인식 문제

**문제점:**
```
[프로필 분석] is_married: True  ← 잘못됨 (미혼인데 기혼으로 인식)
[프로필 분석] → 청년: True, 신혼부부: True  ← 둘 다 True
```

**원인:**
- `marriage_date` 필드가 있으면 자동으로 신혼부부로 판단
- `marital_status` 필드를 확인하지 않음

**해결:**
- 신혼부부 조건 강화:
  1. `newlywed_status`가 True이거나
  2. `marital_status == 'married'` AND 혼인 7년 이내

#### 4. 크롤링 개선

**이전:**
- LH 수집: 6개
- 신규 생성: 25개

**개선 후:**
- LH 수집: 64개 (+967%)
- 신규 생성: 50개 (+100%)

**변경 사항:**
- 접수중 + 공고중 모두 조회
- APScheduler로 자동 크롤링 (1일 2회)

---

## 📁 현재 파일 구조

```
C:\Project\housing-agent\
├── backend/
│   ├── app/
│   │   ├── api/v1/
│   │   │   ├── endpoints/
│   │   │   │   ├── ai.py           ← AI 추천/분석 API
│   │   │   │   ├── announcements.py
│   │   │   │   ├── auth.py
│   │   │   │   └── profiles.py
│   │   │   └── router.py
│   │   ├── models/
│   │   │   ├── announcement.py
│   │   │   └── extended_profile.py
│   │   ├── schemas/
│   │   │   └── profile_schema.py
│   │   ├── services/
│   │   │   ├── ai_matcher.py       ← AI 매칭 핵심 로직
│   │   │   └── crawler.py          ← 통합 크롤러
│   │   └── core/
│   │       ├── config.py
│   │       └── database.py
│   ├── .env
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── pages/
│   │   │   ├── AnnouncementDetail.js
│   │   │   ├── Recommendations.js
│   │   │   └── ProfileFormExtended.jsx
│   │   ├── components/
│   │   └── services/
│   └── package.json
└── docs/
    ├── 251205_CHANGELOG.md
    ├── 251205_PROJECT_STATUS.md
    ├── 251205_NEXT_STEPS.md
    ├── 251205_SETUP_GUIDE.md
    └── 251215_history_V_2.md      ← 현재 파일
```

---

## 🔧 핵심 파일 시그니처 정리

### ai.py (API 엔드포인트)

```python
# /api/v1/recommendations/analyze 엔드포인트
@router.post("/analyze", summary="자격 분석")
async def analyze_eligibility(request: AnalyzeRequest, db: AsyncSession):
    # 공고 조회
    announcement = result.scalar_one_or_none()
    
    # dict로 변환
    announcement_dict = {
        "id": announcement.id,
        "title": announcement.title,
        # ...
    }
    
    # AI 분석 호출
    analysis_result = await ai_service.analyze_eligibility(
        user_profile=request.profile.model_dump(),
        announcement=announcement_dict  # ← announcement 객체로 전달
    )
```

### ai_matcher.py (AI 서비스)

```python
class AIMatcherService:
    async def analyze_eligibility(
        self,
        user_profile: dict,
        announcement: dict  # ← announcement 객체 받음
    ) -> dict:
        """사용자 프로필과 공고를 분석하여 자격 여부 판단"""
        # ...
    
    async def get_recommendations(
        self,
        db: AsyncSession,
        user_profile: dict,
        limit: int = 5
    ) -> dict:
        """맞춤 공고 추천"""
        # ...
    
    def _build_profile_summary(self, user_profile: dict) -> Tuple[str, dict]:
        """프로필 정보를 요약 문자열로 변환"""
        # 나이 계산, 신혼부부 판단 등
```

---

## ⚠️ 현재 미해결 이슈

### 1. ai.py와 ai_matcher.py 호출 방식 불일치

**현재 상태:**
- `ai.py`에서 `announcement=announcement_dict`로 호출
- `ai_matcher.py`에서 파라미터를 `announcement`로 받도록 수정 필요

**필요 작업:**
1. 두 파일 모두 업로드 받아 현재 코드 확인
2. 함수 시그니처 일치시키기
3. 테스트 후 적용

### 2. 가점제 분석 기능 추가

**사용자 요청:**
- 프로필에 소득/자산 정보가 있으니 가점 점수 계산
- 선정 확률 표시

**구현 방향:**
- AI 프롬프트에 가점 계산 지침 추가
- 무주택기간, 부양가족수, 청약통장 가입기간 등 반영

---

## 📌 다음 단계 (NEXT STEPS)

1. **ai.py, ai_matcher.py 파일 확인 및 수정**
   - 함수 시그니처 일치시키기
   - TypeError 해결

2. **가점제 분석 로직 추가**
   - AI 프롬프트 개선
   - 선정 확률 계산 및 표시

3. **프로젝트 문서 업데이트**
   - CHANGELOG.md 업데이트 (251215)
   - PROJECT_STATUS.md 업데이트 (251215)

---

## 📁 Git 연동 안내

> 다운로드한 파일은 `docs/` 폴더에 저장하면 자동으로 Git에 연동됩니다.
> - Watchdog이 30초 내 변경 감지
> - 자동 커밋 & 푸시
> - 별도 명령어 불필요

---

## 📝 새 대화 시작 시 입력 템플릿

```
20251215 개발 이어서 진행

현재 이슈:
- ai.py 파일의 호출 방식과 ai_matcher.py의 함수 시그니처 불일치
- TypeError: got an unexpected keyword argument 'announcement'

필요 작업:
1. ai.py, ai_matcher.py 파일 업로드
2. 함수 시그니처 수정
3. 테스트 및 적용
```
