"""
Git 자동 감지 스크립트 (Watchdog)
- docs/ 폴더 변경 감지
- 30초 내 자동 커밋 & 푸시
- 별도 명령어 불필요

사용법:
    python git-watch.py

종료: Ctrl + C
"""

import os
import sys
import time
import subprocess
from datetime import datetime

# 설정
WATCH_FOLDER = "docs"
CHECK_INTERVAL = 30  # 초
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))

def run_git_command(command):
    """Git 명령어 실행"""
    try:
        result = subprocess.run(
            command,
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            shell=True
        )
        return result.returncode == 0, result.stdout, result.stderr
    except Exception as e:
        return False, "", str(e)

def get_git_status():
    """변경된 파일 목록 확인"""
    success, stdout, stderr = run_git_command("git status --porcelain")
    if success:
        return [line.strip() for line in stdout.strip().split('\n') if line.strip()]
    return []

def auto_commit_and_push():
    """자동 커밋 및 푸시"""
    changes = get_git_status()
    
    if not changes:
        return False, "변경사항 없음"
    
    # docs/ 폴더 변경만 필터링
    docs_changes = [c for c in changes if WATCH_FOLDER in c or c.startswith('?? ' + WATCH_FOLDER)]
    
    if not docs_changes:
        return False, "docs/ 폴더 변경 없음"
    
    # 변경된 파일 추가
    success, _, stderr = run_git_command(f"git add {WATCH_FOLDER}/")
    if not success:
        return False, f"git add 실패: {stderr}"
    
    # 커밋 메시지 생성
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    file_count = len(docs_changes)
    commit_msg = f"[Auto] docs 업데이트 ({file_count}개 파일) - {timestamp}"
    
    # 커밋
    success, _, stderr = run_git_command(f'git commit -m "{commit_msg}"')
    if not success:
        if "nothing to commit" in stderr:
            return False, "커밋할 변경사항 없음"
        return False, f"git commit 실패: {stderr}"
    
    # 푸시
    success, _, stderr = run_git_command("git push")
    if not success:
        return False, f"git push 실패: {stderr}"
    
    return True, f"✅ 성공! {file_count}개 파일 푸시 완료"

def main():
    print("=" * 60)
    print("🔄 Git 자동 감지 스크립트 (Watchdog)")
    print("=" * 60)
    print(f"📁 감시 폴더: {os.path.join(PROJECT_ROOT, WATCH_FOLDER)}")
    print(f"⏱️  체크 간격: {CHECK_INTERVAL}초")
    print("-" * 60)
    print("📌 docs/ 폴더에 파일 저장 시 자동으로 Git에 푸시됩니다.")
    print("📌 종료하려면 Ctrl + C 를 누르세요.")
    print("-" * 60)
    
    # docs 폴더 확인
    docs_path = os.path.join(PROJECT_ROOT, WATCH_FOLDER)
    if not os.path.exists(docs_path):
        print(f"⚠️  {WATCH_FOLDER}/ 폴더가 없습니다. 생성합니다...")
        os.makedirs(docs_path)
        print(f"✅ {WATCH_FOLDER}/ 폴더 생성 완료")
    
    print(f"\n🚀 감시 시작... ({datetime.now().strftime('%H:%M:%S')})")
    
    try:
        while True:
            success, message = auto_commit_and_push()
            
            if success:
                print(f"\n[{datetime.now().strftime('%H:%M:%S')}] {message}")
            
            time.sleep(CHECK_INTERVAL)
            
    except KeyboardInterrupt:
        print("\n\n👋 스크립트 종료")
        sys.exit(0)

if __name__ == "__main__":
    main()
