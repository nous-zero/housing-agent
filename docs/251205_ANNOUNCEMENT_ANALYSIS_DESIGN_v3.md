# 공고문 분석 시스템 설계서 v3.0

> **공공임대주택 AI 매칭 서비스**  
> 버전 3.0 | 2025.12.05 | PDF 분석 테스트 결과 반영

---

## 1. 개요

### 1.1 문서 목적

본 문서는 공공임대주택 AI 매칭 서비스의 핵심 기능인 **'공고문 자동 분석 시스템'**의 설계를 정의합니다.

PDF 형식의 공고문을 Claude API로 분석하여 구조화된 데이터로 변환하고, 사용자 매칭에 활용하는 전체 프로세스를 설명합니다.

### 1.2 변경 이력

| 버전 | 날짜 | 변경 내용 |
|------|------|----------|
| v1.0 | 2025.12.05 | 초기 설계 |
| v2.0 | 2025.12.05 | PDF + Claude API 방식 확정 |
| **v3.0** | **2025.12.05** | **6개 PDF 테스트 완료, 모델 선정 (Sonnet 4)** |

---

## 2. 테스트 결과 요약

### 2.1 PDF 분석 테스트 (6건)

| 출처 | 공고명 | 크기 | 시간 | 토큰 | 비용 | 정확도 |
|------|--------|------|------|------|------|--------|
| LH | 청년 전세임대 | 0.24MB | 21초 | 27K | $0.10 | ✅ 100% |
| LH | 다자녀 전세임대 | 0.32MB | 24초 | 42K | $0.14 | ✅ 100% |
| LH | 든든전세주택 | 0.52MB | 22초 | 47K | $0.15 | ✅ 100% |
| 마이홈 | 50년 공공임대 | 0.61MB | 22초 | 41K | $0.14 | ✅ 100% |
| SH | 장기전세(안내문) | 0.08MB | 9초 | 4K | $0.01 | ✅ 100% |
| SH | 장기미임대 매입임대 | 1.32MB | 26초 | 101K | $0.32 | ✅ 100% |

**결론:** LH, SH, 마이홈 3개 사이트 모두 분석 성공

### 2.2 모델 비교 테스트

동일 PDF (SH 장기미임대 1.32MB)로 3개 모델 비교:

| 항목 | Haiku 3.5 | **Sonnet 4** | Opus 4 |
|------|-----------|--------------|--------|
| 처리 시간 | 25.98초 | **26.30초** | 32.65초 |
| 입력 토큰 | 101,506 | 101,038 | 101,038 |
| 출력 토큰 | 417 | **930** | 630 |
| 비용 | $0.10 (130원) | **$0.32 (416원)** | $1.56 (2,030원) |
| 정확도 | 85% | **100%** | 100% |

---

## 3. 모델 선정

### 3.1 최종 선정: Claude Sonnet 4

```
모델 ID: claude-sonnet-4-20250514
```

### 3.2 선정 이유

| 기준 | Sonnet 4 평가 |
|------|---------------|
| **정확도** | 100% - 모든 필수 정보 완벽 추출 |
| **상세도** | 930 토큰 - 가장 상세한 JSON 생성 |
| **가성비** | Haiku 대비 정확도 15%↑, Opus 대비 비용 80%↓ |
| **속도** | 26초 - Haiku와 동일, Opus보다 빠름 |

### 3.3 모델별 정확도 상세 비교

| 추출 항목 | Haiku | Sonnet | Opus |
|----------|-------|--------|------|
| 공고명, 임대유형 | ✅ | ✅ | ✅ |
| 소득 기준 (1순위/2순위) | ✅ | ✅ | ✅ |
| 신혼부부 가점 (1점) | ❌ 누락 | ✅ | ✅ |
| 전세/월세 전환 이율 | ❌ 누락 | ✅ (6.7%, 2.5%) | ⚠️ 이율 누락 |
| 전체 일정 (7단계) | ⚠️ 2단계만 | ✅ 전체 | ⚠️ 2단계만 |

**결론:** Sonnet이 가장 상세하고 정확

---

## 4. 시스템 아키텍처

### 4.1 전체 흐름

```
[크롤러] → [PDF 다운로드] → [Claude API 분석] → [DB 저장] → [사용자 매칭]
```

### 4.2 핵심 설계 원칙

#### 4.2.1 사전 분석 + DB 캐싱 (속도 문제 해결)

**문제:** API 분석 20~30초 → 사용자 대기 불가

**해결:** 백그라운드 사전 분석 → DB 캐싱 → 사용자는 1~2초 내 조회

```
[기존] 사용자 요청 → API 분석(20초) → 결과
[개선] 스케줄러 분석 → DB 저장 → 사용자 조회(1초)
```

#### 4.2.2 중복 분석 방지 (비용 절감 핵심)

**문제:** 동일 공고 100명 조회 시 100번 분석 → 41,600원

**해결:** 해시 기반 중복 체크 → 1번만 분석 → 416원 (99% 절감)

```python
def get_analysis(announcement_id):
    # 1. 캐시 확인
    cached = db.get_cached_analysis(announcement_id)
    if cached:
        return cached  # 비용 0원
    
    # 2. 신규 분석
    result = claude_api.analyze(pdf)
    db.save_analysis(announcement_id, result)
    return result
```

---

## 5. 데이터 구조

### 5.1 API 응답 JSON 스키마

Claude API가 반환하는 표준화된 JSON 구조:

```json
{
  "공고명": "string",
  "임대유형": "string (전세임대/매입임대/행복주택 등)",
  "신청자격": {
    "연령": "string (연령 조건 및 예외사항)",
    "소득": "string (도시근로자 월평균소득 %)",
    "혼인여부": "string"
  },
  "우선순위조건": {
    "1순위": "string",
    "2순위": "string",
    "3순위": "string (해당시)",
    "가점항목": {
      "신혼부부": "string",
      "다자녀": "string",
      "기타": "string"
    }
  },
  "보증금_월세": {
    "임대조건": "string",
    "상호전환": {
      "전세전환": "string (이율 포함)",
      "월세전환": "string (이율 포함)"
    },
    "지원한도": "object (지역별/유형별)"
  },
  "신청기간": {
    "인터넷청약": "string",
    "방문청약": "string",
    "서류제출": "string",
    "당첨자발표": "string"
  }
}
```

### 5.2 DB 스키마 확장

`announcements` 테이블에 추가할 컬럼:

| 컬럼명 | 타입 | 설명 |
|--------|------|------|
| `pdf_hash` | VARCHAR(64) | PDF 파일 SHA-256 해시 (중복 방지) |
| `analysis_status` | ENUM | 'pending', 'completed', 'failed' |
| `analysis_result` | JSON | Claude API 분석 결과 전체 |
| `analyzed_at` | TIMESTAMP | 분석 완료 시간 |
| `input_tokens` | INT | API 입력 토큰 수 |
| `output_tokens` | INT | API 출력 토큰 수 |
| `analysis_cost` | DECIMAL(10,4) | 분석 비용 (USD) |

### 5.3 분석 결과 매핑

| API 응답 필드 | DB 컬럼 | 매칭 활용 |
|--------------|---------|----------|
| 신청자격.연령 | eligibility_age | 사용자 나이 비교 |
| 신청자격.소득 | eligibility_income | 사용자 소득 비교 |
| 우선순위조건 | priority_conditions | 순위 계산 |
| 가점항목 | bonus_points | 가점 계산 |
| 신청기간 | application_period | 마감 알림 |

---

## 6. 비용 분석

### 6.1 PDF 크기별 예상 비용

| PDF 크기 | 예상 토큰 | 비용 (USD) | 비용 (원) |
|----------|----------|-----------|----------|
| ~0.3MB (소형) | ~30K | $0.10 | 130원 |
| 0.3~0.6MB (중형) | 40~50K | $0.15 | 195원 |
| 0.6~1.0MB (대형) | 50~80K | $0.25 | 325원 |
| 1.0MB~ (초대형) | 100K+ | $0.35 | 455원 |

### 6.2 월간 운영 비용 예상

| 시나리오 | 일일 신규 공고 | 월 비용 (USD) | 월 비용 (원) |
|----------|--------------|--------------|-------------|
| 최소 | 5건 | $15 | ~2만원 |
| 보통 | 10건 | $30 | ~4만원 |
| 최대 | 20건 | $60 | ~8만원 |

> ※ 중복 분석 방지 적용 시 비용. 미적용 시 사용자 수에 비례하여 급증

### 6.3 비용 최적화 효과

| 항목 | 중복 방지 미적용 | 중복 방지 적용 | 절감율 |
|------|----------------|---------------|--------|
| 동일 공고 100회 조회 | 41,600원 | 416원 | **99%** |
| 월간 (1만 조회 가정) | 416만원 | 4만원 | **99%** |

---

## 7. API 통합 설계

### 7.1 분석 엔드포인트

```python
# POST /api/announcements/{id}/analyze
async def analyze_announcement(id: int):
    announcement = get_announcement(id)
    
    # 중복 체크
    if announcement.analysis_status == 'completed':
        return announcement.analysis_result
    
    # PDF 다운로드
    pdf_data = download_pdf(announcement.pdf_url)
    pdf_hash = hashlib.sha256(pdf_data).hexdigest()
    
    # 해시 기반 중복 체크
    existing = find_by_hash(pdf_hash)
    if existing:
        return existing.analysis_result
    
    # Claude API 분석
    result = await claude_analyze(pdf_data)
    
    # 저장
    save_analysis(announcement, result, pdf_hash)
    
    return result
```

### 7.2 Claude API 호출

```python
import anthropic
import base64

async def claude_analyze(pdf_data: bytes) -> dict:
    client = anthropic.Anthropic()
    
    pdf_base64 = base64.standard_b64encode(pdf_data).decode("utf-8")
    
    message = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=2048,
        messages=[{
            "role": "user",
            "content": [
                {
                    "type": "document",
                    "source": {
                        "type": "base64",
                        "media_type": "application/pdf",
                        "data": pdf_base64,
                    },
                },
                {
                    "type": "text",
                    "text": ANALYSIS_PROMPT
                }
            ],
        }],
    )
    
    return {
        "result": parse_json(message.content[0].text),
        "input_tokens": message.usage.input_tokens,
        "output_tokens": message.usage.output_tokens,
        "cost": calculate_cost(message.usage)
    }
```

### 7.3 분석 프롬프트

```python
ANALYSIS_PROMPT = """이 공공임대주택 공고문을 분석해서 다음 정보를 JSON으로 추출해주세요:

1. 공고명
2. 임대유형 (전세임대, 매입임대, 행복주택 등)
3. 신청자격 (연령, 소득, 혼인여부 등)
4. 우선순위 조건 (1순위, 2순위, 3순위 및 가점항목)
5. 보증금/월세 조건 (임대조건, 전환조건, 지원한도)
6. 신청기간 (인터넷/방문 접수, 서류제출, 당첨발표)

만약 이 문서가 공고문이 아니라면:
{"is_announcement": false, "document_type": "문서유형"}

JSON 형식으로만 응답해주세요."""
```

---

## 8. 스케줄러 설계

### 8.1 백그라운드 분석 스케줄러

```python
# 1시간마다 실행
@scheduler.scheduled_job('interval', hours=1)
async def analyze_pending_announcements():
    # 미분석 공고 조회
    pending = get_pending_announcements()
    
    for announcement in pending:
        try:
            await analyze_announcement(announcement.id)
            logger.info(f"분석 완료: {announcement.id}")
        except Exception as e:
            mark_as_failed(announcement.id, str(e))
            logger.error(f"분석 실패: {announcement.id} - {e}")
```

### 8.2 실시간 크롤링 연동

```python
# 새 공고 등록 시 즉시 분석 트리거
async def on_new_announcement(announcement):
    # DB 저장 (status: pending)
    save_announcement(announcement)
    
    # 비동기 분석 시작
    asyncio.create_task(analyze_announcement(announcement.id))
```

---

## 9. 구현 로드맵

| 주차 | 작업 내용 | 산출물 |
|------|----------|--------|
| **1주차** | PDF 분석 API 통합 | 분석 엔드포인트, DB 스키마 확장 |
| **2주차** | 스케줄러 + 캐싱 구현 | 백그라운드 분석, 중복 방지 로직 |
| **3주차** | 매칭 알고리즘 연동 | 분석 결과 기반 사용자 매칭 |

### 9.1 1주차 상세

- [ ] DB 스키마 마이그레이션
- [ ] Claude API 통합 서비스 구현
- [ ] `/api/announcements/{id}/analyze` 엔드포인트
- [ ] 분석 결과 저장 로직

### 9.2 2주차 상세

- [ ] PDF 해시 기반 중복 체크
- [ ] APScheduler 백그라운드 스케줄러
- [ ] 분석 상태 관리 (pending/completed/failed)
- [ ] 에러 핸들링 및 재시도 로직

### 9.3 3주차 상세

- [ ] 분석 결과 → 매칭 조건 매핑
- [ ] 사용자 프로필 기반 적격 여부 판단
- [ ] 순위 및 가점 자동 계산
- [ ] 매칭 결과 API

---

## 10. 결론

6개 PDF 테스트와 3개 모델 비교를 통해 **Claude Sonnet 4**가 공고문 분석에 최적임을 확인하였습니다.

| 항목 | 결과 |
|------|------|
| **정확도** | 100% (모든 필수 정보 추출) |
| **비용** | 건당 평균 $0.18 (약 234원) |
| **속도** | 20~30초 (사전 분석으로 해결) |
| **월 운영비** | 약 4만원 (10건/일 기준) |

### 핵심 설계 결정

1. **모델**: Claude Sonnet 4 (`claude-sonnet-4-20250514`)
2. **방식**: PDF Base64 → Claude API → JSON
3. **최적화**: 사전 분석 + DB 캐싱 + 해시 중복 방지
4. **비용 절감**: 99% (중복 분석 방지)

---

## 부록: 테스트 코드

### test_pdf.py

```python
import anthropic
import base64
import time
import os

pdf_path = "공고문.pdf"

with open(pdf_path, "rb") as f:
    pdf_data = base64.standard_b64encode(f.read()).decode("utf-8")

file_size = os.path.getsize(pdf_path) / (1024 * 1024)
print(f"PDF 크기: {file_size:.2f} MB")

client = anthropic.Anthropic()
start_time = time.time()

message = client.messages.create(
    model="claude-sonnet-4-20250514",
    max_tokens=2048,
    messages=[{
        "role": "user",
        "content": [
            {
                "type": "document",
                "source": {
                    "type": "base64",
                    "media_type": "application/pdf",
                    "data": pdf_data,
                },
            },
            {
                "type": "text",
                "text": """이 공공임대주택 공고문을 분석해서 다음 정보를 JSON으로 추출해주세요:
1. 공고명
2. 임대유형
3. 신청자격 (연령, 소득, 혼인여부)
4. 우선순위 조건
5. 보증금/월세 조건
6. 신청기간"""
            }
        ],
    }],
)

end_time = time.time()

print(f"분석 소요시간: {end_time - start_time:.2f}초")
print(f"입력 토큰: {message.usage.input_tokens:,}")
print(f"출력 토큰: {message.usage.output_tokens:,}")

# Sonnet 4 비용 계산 (입력: $3/M, 출력: $15/M)
input_cost = (message.usage.input_tokens / 1_000_000) * 3.00
output_cost = (message.usage.output_tokens / 1_000_000) * 15.00
total_cost = input_cost + output_cost
print(f"예상 비용: ${total_cost:.4f}")

print("분석 결과:")
print(message.content[0].text)
```
