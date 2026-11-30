# Run and verify · 실행과 검증

Use Python 3.11+ on a single host with persistent storage. Install the packages and use the local-only demo for a fictional walkthrough. / 영구 디스크가 있는 단일 서버에서 Python 3.11 이상을 사용한다. 패키지 설치 후 가상 데이터로 로컬 데모를 실행한다.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m approval.app demo
```

Open `http://127.0.0.1:8080/staff` for staff or `http://127.0.0.1:8080/` for the lobby. Demo staff accounts are `admin@example.test`, `first@example.test` and `final@example.test` with password `demo-only`. The fictional student uses `9901` and `123456`. The demo stores its data in `var/demo.sqlite3` and sends no email. / 위 주소에서 교직원과 로비 화면을 연다. 데모 교직원은 위 세 계정과 공통 데모 비밀번호를, 가상 학생은 위 학번과 PIN을 사용한다. 데모 전용 DB를 사용하며 메일 발송은 꺼져 있다.

**Walkthrough · 체험 순서.** As admin, upload a fictional PDF or photo. For manual matching, select the fictional student and the computer-lab route, then give the receipt to the student. As the first reviewer request a correction. At the lobby sign in, read the reason, mark the scan and submit it. End the session. Approve as both reviewers in order and download the final PDF. / 관리자로 가상 파일을 접수한다. 수동 매칭이면 학생과 컴퓨터실 결재선을 선택한 뒤 접수번호를 학생에게 알려 준다. 첫 담당자가 수정을 요청하고 학생은 로비에서 로그인해 사유를 읽고 스캔을 수정·제출한 뒤 확인을 종료한다. 두 담당자가 차례로 새 버전을 승인하고 최종 PDF를 내려받는다.

## School installation · 학교 설치

| Component · 구성 | Setup · 설정 |
|---|---|
| Server · 서버 | Run one `python -m approval.app serve` process behind an HTTPS reverse proxy. It listens on loopback. Set `APPROVAL_DB` to a private persistent path. Sessions are in memory and expire on restart. / 단일 프로세스를 HTTPS 프록시 뒤에서 실행한다. 서버는 루프백에 바인딩한다. DB 경로는 외부 공개가 되지 않는 영구 디스크로 지정한다. 재시작하면 다시 로그인해야 한다. |
| Auth · 인증 | Supply `CORE_URL` and `CORE_PUBLISHABLE_KEY` for the school's Supabase Auth project. Bootstrap once with `python -m approval.app bootstrap --id <Core-admin-UUID> --email <staff-email>`. In the admin desk, register the verified Core UUID, name and student number or staff notification address. The school maintains this mapping. / 학교 Core URL과 공개용 키를 설정한다. Core 관리자 UUID·메일로 최초 관리자를 1회 등록한다. 관리자 화면에서 확인된 Core UUID·이름과 학번 또는 교직원 알림 메일을 등록한다. 명부 변경은 학교가 관리한다. |
| Student identity · 학생 식별 | Core authenticates the four-digit number as its student email with the six-digit PIN. The server requires the returned verified email, immutable Core UUID, local role and matching roster number. PINs and Core tokens are not stored in the approval DB. / Core 학번 이메일과 6자리 PIN으로 인증한 뒤 검증된 이메일·Core UUID·역할·명부 학번을 대조한다. 결재 DB에는 PIN이나 Core 토큰을 저장하지 않는다. |
| Routing & OCR · 배정·문자인식 | Enter each approved route in order. Install Tesseract and Korean/English trained data (`OCR_LANG=kor+eng`). On the first page use separate labeled lines such as `학번: 9901`, `성명: 가상 학생`, `문서명: 컴퓨터실 사용`. Raster recognition reads visible content. Unreadable, missing or conflicting matches go to manual matching. Try the school's blank form and representative handwriting before rollout. / 결재 순서를 등록하고 Tesseract 및 한국어·영어 언어 자료를 설치한다. 첫 페이지에 예시처럼 항목을 줄별로 적는다. 화면에 보이는 글자를 인식하며 누락·모호·불일치는 관리자가 확인한다. 실제 배포 전 학교 서식과 필체로 확인한다. |
| Notifications · 알림 | Set `PUBLIC_URL` to the staff-accessible HTTPS origin. Configure `SMTP_HOST`, `SMTP_PORT` (default 587), `SMTP_FROM`, and, if required, `SMTP_USER` and `SMTP_PASSWORD`. Use a STARTTLS relay. While the server is running, the worker checks every 30 seconds. Each assignment and reminder has a unique DB key. Failed attempts retry with backoff. A process crash between SMTP acceptance and DB commit can duplicate an email. / 교직원이 접속할 HTTPS 주소와 STARTTLS 메일 서버 정보를 설정한다. 작업자는 30초마다 배정과 지연 건을 확인하고 실패 시 간격을 늘려 재시도한다. 메일 서버 접수 직후 DB 기록 전에 프로세스가 종료되면 메일이 중복될 수 있다. |
| Lobby · 로비 | Open the root URL in a dedicated kiosk browser with password saving disabled. The board and open private cases refresh every five seconds. Exit, hiding the student tab, or 90 seconds of inactivity clears the private view. Students view page images. Staff can download or print private documents on staff devices. / 자동 암호 저장을 끈 로비 전용 브라우저에서 루트 주소를 연다. 공개판과 열린 기안은 5초마다 갱신한다. 확인 종료·학생 탭 숨김·90초 무입력 시 비공개 화면이 닫힌다. 학생은 페이지 이미지로 확인하고 교직원 기기에서 파일을 내려받거나 출력한다. |
| Recovery · 복구 | Use SQLite's online backup API or stop the service before copying the DB. Restrict backup access and set a school retention period, since a pre-revision backup contains the earlier file. Test restoring to a separate location before rollout. / SQLite 온라인 백업 또는 서비스 중지 후 복사 방식으로 백업한다. 백업 시점의 이전 파일이 남을 수 있어 학교가 열람 권한·보관 기간을 정한다. 운영 전 별도 경로로 복구를 시험한다. |

## Reproduce verification · 검증 재현

```sh
python -m unittest discover -s tests -v
python scripts/check_docs.py
node --check approval/static/app.js
git diff --check
```

For the browser walkthrough, install Playwright and its Chromium build, then run the following. Set `CHROMIUM_PATH` to use another installed Chromium. The script starts a temporary server/DB and exercises the phone and desktop layouts. / 브라우저 검증은 Playwright와 Chromium을 설치한 뒤 실행한다. 이미 설치한 Chromium은 환경 변수로 지정할 수 있다. 임시 서버와 DB에서 휴대폰 폭·데스크톱 화면을 시험한다.

```sh
python -m pip install playwright
python -m playwright install chromium
python -m tests.browser_walkthrough
```
