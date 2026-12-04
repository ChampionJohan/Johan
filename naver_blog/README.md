# 네이버 블로그 자동 게시 (Playwright)

`world-issues/` 원고를 네이버 블로그에 자동으로 올린다.
네이버 블로그에는 공식 글쓰기 API가 없어서, Playwright 가 브라우저로 스마트에디터를 직접 조작한다.

## 전체 흐름

```
[클라우드] 매일 06:37  세계 이슈 원고 작성 → GitHub 저장
[클라우드] 금요일 07:23 「2027 달라지는 것」 원고 작성 → GitHub 저장
      │
      ▼
[내 PC]   매일 08:30  git pull → 오늘 세계 이슈 발행
[내 PC]   금요일 13:00 git pull → 오늘 2027 기사 발행        (시간은 모두 한국 시간)
```

**왜 내 PC에서 돌리나:** 네이버 로그인은 해외 서버(GitHub Actions 등)에서 하면 보안 차단·추가 인증이 걸린다.
평소 쓰는 PC에서 한 번 로그인해 두고 그 상태로 올리는 것이 가장 안정적이다. 게시 시각에 PC가 켜져 있어야 한다.

## 처음 한 번만 하는 설정 (약 10분)

1. **Python 3.9 이상 설치**: https://www.python.org/downloads/ (설치 화면에서 "Add python.exe to PATH" 체크)
2. **저장소 내려받기** (명령 프롬프트 cmd 에서):
   ```
   git clone -b claude/intelligent-planck-asjpwp https://github.com/ChampionJohan/Johan.git
   cd Johan
   ```
3. **Playwright 설치**:
   ```
   pip install -r naver_blog/requirements.txt
   python -m playwright install chromium
   ```
4. **네이버 로그인 저장** (브라우저 창이 뜨면 직접 로그인 → '로그인 상태 유지' 체크 → cmd 창에서 Enter):
   ```
   python naver_blog/login.py
   ```
   - 비밀번호는 프로그램이 받지 않는다. 로그인 상태만 `naver_blog/.profile` 폴더에 남고 git 에는 올라가지 않는다.
   - 블로그 아이디는 자동으로 찾아 `naver_blog/config.json` 에 저장된다.
5. **(선택) 카테고리 지정**: `naver_blog/config.json` 을 메모장으로 열어 블로그에 있는 카테고리 이름을 적는다.
   ```json
   { "blog_id": "내아이디", "category": { "world": "세계 이슈", "policy": "2027 달라지는 것" } }
   ```

## 첫 시험 (꼭 임시저장으로 먼저)

```
python naver_blog/post_naver.py --kind world --dry-run              # 변환 결과만 확인
python naver_blog/post_naver.py --kind world --keep-open            # 임시저장만 하고 창 유지 → 눈으로 확인
```
블로그 글쓰기 → **저장글** 에서 제목·본문·굵은 소제목·링크가 제대로 들어갔는지 본다. 문제가 없으면 발행으로:
```
python naver_blog/post_naver.py --kind world --publish
```

## 자동 실행 예약 (Windows 작업 스케줄러, cmd 에서 입력)

`C:\경로\Johan` 은 실제 저장소 위치로 바꾼다. 아래 시각은 **PC 의 현지 시간**이다.
한국 08:30 = 말레이시아·필리핀 07:30 = 태국 06:30, 한국 13:00 = 말레이시아·필리핀 12:00 = 태국 11:00.

```
schtasks /create /tn "네이버블로그_세계이슈" /sc daily /st 07:30 /tr "cmd /c cd /d C:\경로\Johan && python naver_blog\post_naver.py --kind world --pull --publish >> naver_blog\run.log 2>&1"
```
```
schtasks /create /tn "네이버블로그_2027달라지는것" /sc weekly /d FRI /st 12:00 /tr "cmd /c cd /d C:\경로\Johan && python naver_blog\post_naver.py --kind policy --pull --publish >> naver_blog\run.log 2>&1"
```
- 예약 확인: `schtasks /query /tn "네이버블로그_세계이슈"` · 지금 한 번 실행: `schtasks /run /tn "네이버블로그_세계이슈"` · 삭제: `schtasks /delete /tn "네이버블로그_세계이슈"`
- Mac 은 `crontab -e` 에 `30 7 * * * cd ~/Johan && python3 naver_blog/post_naver.py --kind world --pull --publish >> naver_blog/run.log 2>&1`

## 안전장치

| 상황 | 동작 |
|---|---|
| 같은 원고를 두 번 발행하려 함 | `posted.json` 에 기록돼 있으면 건너뜀 (`--force` 로 강제) |
| 오늘 원고가 아직 없음 | 아무것도 안 하고 끝냄 |
| 로그인이 풀림 | 게시하지 않고 "login.py 다시 실행" 안내 |
| 화면 요소를 못 찾음 | 실패 화면을 `naver_blog/shots/` 에 저장하고 다음 글로 넘어감 |
| 카테고리·태그 입력 실패 | 경고만 남기고 기본 카테고리/태그 없이 발행 |

## 문제가 생기면

- **네이버가 편집기 화면을 바꾼 경우**: `post_naver.py` 맨 위의 `SEL` (화면 요소 이름표)만 고치면 된다. `shots/` 캡처와 `run.log` 를 Claude 에게 보여 주면 고쳐 준다.
- **로그인 차단·캡차가 자주 뜨는 경우**: `--chrome` 을 붙여 PC 에 설치된 Chrome 으로 실행한다 (`login.py --chrome` 으로 다시 로그인).
- **본문 서식이 깨지는 경우**: 클립보드 붙여넣기가 막히면 자동으로 한 줄씩 입력으로 바뀐다 (서식 없이 글자만 들어감).

## 주의

- 네이버 운영정책은 과도한 자동 게시를 제한한다. 하루 1~2편 수준의 본인 글 게시는 일반적이지만, 계정 제한 가능성이 0은 아니다. 처음 2주는 임시저장 모드(`--publish` 없이)로 돌리며 확인하는 것을 권한다.
- 이 코드는 실제 네이버 화면이 아닌 **모의 편집기 화면으로만 검증**했다. 첫 실행 때 `--keep-open` 으로 눈으로 확인할 것.
