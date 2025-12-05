# Git 자동화 설정 가이드

> **작성일:** 2025-12-05  
> **프로젝트:** 주거 에이전트 (Housing Agent)  
> **목적:** VS Code에서 Git 자동 커밋/푸시 설정

---

## 1. 개요

코드 수정 시 **자동으로 GitHub에 저장**되도록 설정하는 가이드입니다.

### 자동화 흐름
```
코드 수정 → 저장 (Ctrl+S) → 30초 대기 → 자동 커밋 → 자동 Push → GitHub 반영
```

---

## 2. 사전 요구사항

### 2.1 필수 설치 프로그램

| 프로그램 | 다운로드 링크 | 용도 |
|----------|---------------|------|
| **Git** | https://git-scm.com/download/win | 버전 관리 |
| **VS Code** | https://code.visualstudio.com/download | 코드 편집기 |

### 2.2 VS Code 설치 시 주의사항

- **Windows x64 버전** 선택 (ARM64 아님!)
- 설치 시 **"PATH에 추가"** 옵션 반드시 체크

---

## 3. Git 초기 연결 (최초 1회)

### 3.1 GitHub 레포지토리 확인

```bash
# Git Bash에서 프로젝트 폴더로 이동
cd /c/Project/housing-agent

# Git 상태 확인
git status

# 원격 저장소 연결 확인
git remote -v
```

### 3.2 이미 연결된 경우 (정상 출력)

```
origin  https://github.com/10joentrepreneur-blip/housing-agent.git (fetch)
origin  https://github.com/10joentrepreneur-blip/housing-agent.git (push)
```

### 3.3 연결 안 된 경우 (새로 연결)

```bash
# Git 초기화
git init

# 원격 저장소 연결
git remote add origin https://github.com/10joentrepreneur-blip/housing-agent.git

# 첫 커밋 & 푸시
git add .
git commit -m "Initial commit"
git branch -M main
git push -u origin main
```

---

## 4. VS Code 확장 프로그램 설치

### 4.1 VS Code 열기

```bash
# Git Bash에서 프로젝트와 함께 VS Code 열기
code /c/Project/housing-agent
```

또는:
- 파일 탐색기에서 `C:\Project\housing-agent` 폴더
- 우클릭 → **"Code로 열기"**

### 4.2 확장 프로그램 설치

**단축키:** `Ctrl + Shift + X`

#### 필수 확장 프로그램

| 확장 프로그램 | 제작자 | 용도 |
|---------------|--------|------|
| **GitDoc** | Jonathan Carter | 자동 커밋/푸시 |
| **auto-git** | Zeitner GmbH | 추가 자동화 (선택) |
| **Python** | Microsoft | Python 개발 지원 |

#### 설치 방법
1. `Ctrl + Shift + X` 눌러 확장 프로그램 열기
2. 검색창에 `GitDoc` 입력
3. **Install** 클릭
4. 신뢰 확인 팝업 시 **"Trust Publisher & Install"** 클릭

---

## 5. GitDoc 설정

### 5.1 설정 열기

**단축키:** `Ctrl + ,`

### 5.2 검색 및 설정 변경

검색창에 `gitdoc` 입력 후 아래 항목 설정:

| 설정 항목 | 값 | 설명 |
|-----------|-----|------|
| **GitDoc: Push Mode** | `push` | 일반 푸시 (forcePush 아님!) |
| **GitDoc: Auto Push** | `onCommit` | 커밋 시 자동 푸시 |
| **GitDoc: Auto Push Delay** | `30000` | 30초 후 자동 푸시 (밀리초) |

### 5.3 설정 스크린샷 예시

```
Gitdoc: Push Mode
┌─────────────────────┐
│ push            ▼   │  ← 'push' 선택
└─────────────────────┘

Gitdoc: Auto Push
┌─────────────────────┐
│ onCommit        ▼   │  ← 'onCommit' 선택
└─────────────────────┘

Gitdoc: Auto Push Delay
┌─────────────────────┐
│ 30000               │  ← 30000 입력 (30초)
└─────────────────────┘
```

---

## 6. Git 기본 설정 (추가)

### 6.1 설정 열기

`Ctrl + ,` 후 `git` 검색

### 6.2 권장 설정

| 설정 항목 | 값 | 설명 |
|-----------|-----|------|
| **Git: Autofetch** | `true` | 자동으로 원격 변경사항 가져오기 |
| **Git: Autofetch Period** | `600` | 10분마다 가져오기 (초 단위) |
| **Git: Autorefresh** | ☑️ 체크 | 자동 새로고침 |

---

## 7. GitDoc 활성화

### 7.1 명령 팔레트 열기

**단축키:** `Ctrl + Shift + P`

### 7.2 GitDoc 활성화

입력: `GitDoc: Enable`

선택하여 실행

### 7.3 활성화 확인

VS Code 하단 상태바에 GitDoc 아이콘 또는 표시 확인

---

## 8. 테스트

### 8.1 테스트 순서

1. **파일 열기:** `backend/app/main.py`
2. **수정:** 파일 맨 아래에 주석 추가
   ```python
   # 테스트 주석 - 자동 push 테스트
   ```
3. **저장:** `Ctrl + S`
4. **대기:** 30초 기다리기
5. **확인:** GitHub에서 변경사항 확인

### 8.2 확인 방법

#### 방법 1: GitHub 웹사이트
```
https://github.com/[사용자명]/[레포지토리명]
```
→ 해당 파일에서 변경사항 확인

#### 방법 2: VS Code Git 패널
`Ctrl + Shift + G` → GRAPH 섹션에서 새 커밋 확인

#### 방법 3: Git Bash
```bash
git log --oneline -3
```

---

## 9. 문제 해결

### 9.1 "code: command not found" 오류

**원인:** VS Code PATH 미등록

**해결:**
1. Git Bash 완전히 닫기
2. Git Bash 다시 열기
3. 다시 시도: `code .`

### 9.2 자동 커밋이 안 됨

**원인:** GitDoc 비활성화 상태

**해결:**
1. `Ctrl + Shift + P`
2. `GitDoc: Enable` 입력 및 실행

### 9.3 Push 실패

**원인:** 원격 저장소와 충돌

**해결:**
```bash
git pull origin main
git push origin main
```

### 9.4 "nothing to commit" 메시지

**원인:** 변경사항 없음 (정상)

**해결:** 파일 수정 후 다시 시도

---

## 10. 수동 Git 명령어 (참고)

자동화가 작동하지 않을 때 수동으로 실행:

```bash
# 상태 확인
git status

# 모든 변경사항 추가
git add .

# 커밋
git commit -m "커밋 메시지"

# 푸시
git push origin main

# 한 번에 실행
git add . && git commit -m "업데이트" && git push origin main
```

---

## 11. .gitignore 설정

민감한 정보가 GitHub에 올라가지 않도록 설정:

```gitignore
# 환경변수 (API 키, DB 비밀번호)
.env
.env.local
.env.*.local

# Python
__pycache__/
*.pyc
venv/
.venv/

# Node.js
node_modules/
dist/

# IDE
.vscode/
.idea/

# OS
.DS_Store
Thumbs.db

# Build
build/
.next/
out/

# Logs
*.log
logs/

# Testing
coverage/
.coverage
.pytest_cache/
```

---

## 12. 요약

### 설치 순서
1. Git 설치
2. VS Code 설치 (x64 버전)
3. GitDoc 확장 프로그램 설치
4. GitDoc 설정 (Push Mode, Auto Push, Delay)
5. GitDoc 활성화 (`Ctrl+Shift+P` → `GitDoc: Enable`)

### 사용 방법
1. 코드 수정
2. 저장 (`Ctrl + S`)
3. 30초 후 자동으로 GitHub에 반영됨

### 핵심 설정값
| 설정 | 값 |
|------|-----|
| Push Mode | `push` |
| Auto Push | `onCommit` |
| Auto Push Delay | `30000` (30초) |

---

## 버전 히스토리

| 버전 | 날짜 | 변경 내용 |
|------|------|-----------|
| v1.0 | 2025-12-05 | 최초 작성 |

---

*문서 끝*
