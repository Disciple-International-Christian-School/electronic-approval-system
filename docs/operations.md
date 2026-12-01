# Running the approval service · 실행과 운영

## Local rehearsal · 로컬 시연

Use Python 3.12, Tesseract 5 with Korean and English trained data, and a writable local disk. Linux packages include `tesseract-ocr`, `tesseract-ocr-kor` and `tesseract-ocr-eng`. / Python 3.12, 한국어·영어 언어팩이 있는 Tesseract 5, 쓰기 가능한 로컬 디스크를 준비한다. 아래 명령은 저장소 루트에서 실행한다.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
export DICS_DEMO=1
export DICS_DB="$PWD/data/demo.sqlite3"
python -m approval demo
python -m approval serve
```

For a first rehearsal in Windows PowerShell, run the following in the extracted project folder. The sample PDF exercises the full route for the fictional student. The demo command prints initial credentials once. On later runs, set the same environment variables and start the server. / Windows PowerShell에서는 압축을 푼 프로젝트 폴더에서 아래 명령으로 첫 시연을 시작한다. 처음 표시되는 가상 계정 비밀번호로 로그인하고 생성된 예시 PDF를 제출한다. 다음 실행부터는 동일한 환경 변수를 설정하고 서버만 시작한다.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:DICS_DEMO = "1"
$env:DICS_DB = "$PWD\data\demo.sqlite3"
.\.venv\Scripts\python.exe -m approval demo
.\.venv\Scripts\python.exe -m approval sample-scan sample-2601.pdf --student 2601
.\.venv\Scripts\python.exe -m approval serve
```

Open `http://127.0.0.1:8080`. On the first run with a fresh database, the demo prints random passwords for fictional accounts. The student logins are `2601` and `2602`. For student `2601` in class 2-1, `subject` handles mathematics and English, `science` handles science, `daehwan` is the coordinator, and `principal` makes the final decision. / 위 주소에서 시연한다. 빈 시연 DB를 만들 때 가상 계정의 임의 비밀번호를 터미널에 출력한다. 학생 학번은 `2601`·`2602`다. 2학년 1반 `2601`의 수학·영어 담당은 `subject`, 과학 담당은 `science`, 담당 선생님은 `daehwan`, 교장 선생님은 `principal`이다.

1. Sign in as a student, download the form, fill one subject bubble per handwritten line, and obtain the student leader’s signature. For an isolated rehearsal, the two commands below generate a blank activity form for a fictional student and a completed sample scan. / 학생으로 로그인해 양식을 내려받는다. 손글씨 한 줄마다 해당 과목 칸 하나를 채우고 학생리더의 서명을 받는다. 격리 시연에서는 아래 명령으로 가상 학생용 양식과 작성된 예시 스캔을 만들 수 있다.
2. Select the completed scan through file intake or use the lobby scanner described below. Keep the receipt. Subject teachers receive the form together. / 작성한 양식을 파일로 접수하거나 아래의 로비 스캐너로 제출하고 접수번호를 확인한다. 과목 선생님들께 동시에 전달된다.
3. Save a word-level strikethrough as a teacher. Before completion, the student’s scan should show the original word. Complete that subject, then reopen the student’s scan to see the confirmed mark. / 과목 선생님으로 단어에 취소선을 긋고 저장한다. 결재 완료 전 학생 화면에는 원문이 그대로 보여야 한다. 해당 과목의 결재를 완료한 뒤 학생 화면에서 확정된 취소선을 확인한다.
4. Complete all other subjects and have the coordinator pass the surviving activities to the principal. After the principal approves, check final use eligibility. On a separate application, reject all subjects and check that routing stops before the coordinator. / 나머지 과목의 결재를 모두 마치고 담당 선생님이 승인된 내용을 교장 선생님께 보낸다. 최종 승인 후 사용 가능 여부를 확인한다. 다른 신청으로 전 과목 거절 시 담당 선생님께 넘어가지 않는지도 확인한다.

```sh
python -m approval print-form form-2601.pdf --student 2601
python -m approval sample-scan sample-2601.pdf --student 2601
```

The application generates A4 sheets with eight activity lines and up to eight subject choices per sheet. Print the current form and scan upright with all four corner marks visible. Use one student identity throughout a multi-page submission and collect the student leader’s signature on the first submitted page. Upload one PDF (up to 12 pages), JPEG or PNG of up to 12 MiB. The signature check looks for visible handwritten marks in the designated area. The school verifies the signer in person. / 앱 양식은 A4 한 장에 활동 8줄과 최대 8개 과목 칸을 배치한다. 현재 양식으로 출력하고, 네 모서리 표시가 잘리지 않도록 정방향으로 스캔한다. 여러 쪽을 제출할 때는 모두 같은 학생으로 작성하고 제출 첫 장에 학생리더의 서명을 받는다. 파일은 12 MiB 이하 PDF(최대 12쪽)·JPEG·PNG를 지원한다. 시스템은 지정된 서명란의 필기 흔적을 확인하고, 서명자 본인 확인은 대면 서명 절차에서 이뤄진다.

## Production connections · 학교 환경 연결

Run one persistent application instance behind an HTTPS reverse proxy, with a local private data directory and a supervised restart. Route the entire origin to the app. The request Origin must match APP_ORIGIN. The built-in worker checks the durable queue every 30 seconds while the app runs. / 상시 가동하는 학교 서버에서 HTTPS 역방향 프록시 뒤에 한 인스턴스를 운영한다. 경로 전체를 앱으로 전달하고 프록시의 요청 크기 제한을 17 MiB 이상으로 설정한다. 앱 종료 중에는 발송이 중지되며 재시작 시 대기열을 이어 처리한다.

| Setting · 설정 | Use · 용도 |
|---|---|
| `APP_ORIGIN` | Exact public HTTPS origin for login and notification links. / 학교 접속 주소와 이메일 링크의 원점. |
| `DICS_DB` | Absolute local SQLite path outside the checkout. Use separate paths for school and demo. / 저장소 밖의 학교 DB 절대 경로. 시연 DB와 분리. |
| `CORE_SUPABASE_URL`, `CORE_PUBLISHABLE_KEY` | Approved CORE project and publishable key. Students use shared Auth and the existing self-only resolver; domain records retain the permanent UUID. Staff use shared Auth with a local role assignment. / CORE 운영 주소·공개 키. 학생 소유권은 영구 UUID로 연결하고 교직원은 학교 계정과 로컬 역할을 모두 확인한다. |
| `CORE_LOOKUP_KEY` | Server-only key for the proposed [single-record lookup](core-lookup.sql). This SQL requires school review in the CORE change process. Office intake uses this lookup to verify the student. Student self-submission uses the name and number already verified at CORE login. / 교직원이 대신 접수할 때는 단건 조회 권한으로 학생 신원을 확인한다. 학생 본인 접수에는 CORE 로그인으로 이미 확인한 이름과 학번을 사용한다. |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM`, optionally `SMTP_USER`, `SMTP_PASSWORD` | STARTTLS mail relay, default port 587. Each assigned staff member needs a mobile-accessible address. The message only links to the staff login page. / STARTTLS 이메일 릴레이와 담당자별 수신 주소. 이메일에는 로그인 링크만 포함한다. |
| `DICS_OCR_LANG`, optionally `TESSDATA_PREFIX` | Default `kor+eng`. Keep the trained-data directory available to worker processes. / 기본 한·영 인식. 문서 변환 프로세스도 해당 경로를 읽어야 한다. |
| `DICS_DELEGATION` | Disabled by default. Set to `1` only after the school's delegation rule is agreed. / 기본 비활성. 학교 규정과 지정 권한 확정 후 사용한다. |

In school mode, leave DICS_DEMO unset. Bootstrap an administrator with `python -m approval admin school-office@example.invalid` using the actual authorized staff email. Use “운영 설정” to register the staff accounts. School-mode accounts authenticate through CORE. Local passwords exist only in the isolated demo database. / 운영 모드에서는 DICS_DEMO를 해제하고 예시 대신 승인된 실제 이메일로 최초 관리자를 등록한다. 관리자 화면에서 결재자 계정을 등록한다. 실제 인증은 CORE로 처리한다.

Configure the school roster and class assignments before printing the paper forms. Use the actual staff login names from “운영 설정”. The fictional example assigns two subjects to teachers for class 2-1. / 양식을 출력하기 전에 명부와 학년·반별 과목 담당자를 설정한다. 교직원 값에는 관리자 화면에 등록한 로그인 ID를 쓴다. 다음은 2학년 1반 두 과목의 가상 설정이다.

```json
{
  "manager": "daehwan",
  "principal": "principal",
  "students": {"2601": "2-1", "2602": "2-1"},
  "classes": {"2-1": {"수학": "subject", "과학": "science"}}
}
```

```sh
python -m approval configure-school /private/path/school.json
```

Use `python -m approval serve --host 127.0.0.1 --port 8080` behind the proxy. Real credentials and actual pupil scans belong only in the school's protected environment. Configure disk/backup encryption, access controls, retention, kiosk browser profile, and mobile mail notifications with the school. A mobile mailbox or provider notification setting determines whether the phone makes an alert. / 서버·백업 암호화와 접근권한, 보존 기한, 공용 PC 프로필 및 휴대폰 메일 알림 수신은 학교 운영환경에서 설정한다. 이 작업에서는 실제 계정 접속, 운영 마이그레이션, 실제 휴대폰 발송을 수행하지 않았다.

## Database and recovery · DB 관리와 복구

| Records · 레코드 | Invariant · 관리 규칙 |
|---|---|
| users / sessions | Staff role bindings, cached verified student UUID, hashed opaque session tokens. Renumbering preserves ownership. / 교직원 역할·확인된 학생 UUID·해시 세션. 학번 변경 후에도 소유권 유지. |
| routes / route_steps / steps | Sequential routes and frozen steps for earlier filings. / 기존 접수 건의 순차 결재선과 건별 단계 기록. |
| approval_tasks / approval_lines | Subject and later-stage decisions, per-line subject assignments and scan coordinates. Confirmed marks remain tied to their decision. / 과목별·후속 단계 결재, 줄별 과목과 스캔 좌표. 각각의 확정 취소선은 해당 결재에 연결된다. |
| docs / versions | Latest normalized PDF and SHA-256 per revision. Historical rows contain no earlier file blobs. / 최신 PDF 1개와 개정별 해시·작성자·시각. 과거 버전의 파일 자체는 재출력할 수 없다. |
| events / admin_log / delegates | Append-only document/administrative actions; grants identify principal and deputy with dates and authorizing reference. / 문서·관리 이벤트 변경 방지. 대리 지정에 원 담당자·기간·근거를 기록. |
| outbox | Unique logical delivery per version, step, recipient, kind; retry backoff and expiring lease. / 개정·단계·수신자·종류별 예약 중복 방지, 재시도와 작업 점유 만료. |

Submit, record a new version or decision, move to the next stage and create the corresponding delivery in the same write transaction. Concurrent clicks present a version conflict or lose access after the first decision. A relay that accepted mail before a worker crash may see a duplicate on retry. A stale message can only lead to a fresh access check. / 승인·상태 변경·알림 예약을 한 번에 커밋한다. 중복 클릭은 한 번만 반영한다. 메일 서버 수락 직후 앱이 종료되면 재시도에서 같은 메일을 받을 수 있다. 늦게 도착한 메일도 현재 권한으로 문서 열람을 다시 확인한다.

Use `python -m approval backup /secure-backups/approved-YYYYMMDD.sqlite3` with a new filename. It takes a consistent SQLite online backup and checks integrity and foreign keys. To restore, stop the app, preserve the existing DB directory including WAL files, verify the backup, and start against a separate restored copy using DICS_DB. Perform an isolated rehearsal with mail disabled before reconnecting delivery. A backup taken before a correction can still contain that older scan. / 새 파일명으로 온라인 백업을 생성한다. 복구 시 서비스를 정지하고 WAL을 포함한 기존 디렉터리를 보존한다. 별도 복사본의 무결성을 확인하고 DICS_DB를 복원 경로로 지정한다. 메일 발송을 차단한 격리 환경에서 먼저 확인한다. 이전 시점 백업에는 당시 파일이 포함될 수 있다.

## Acceptance checks · 검증 명령

```sh
python -m unittest discover -v
python scripts/check_docs.py
git diff --check
python -m pip install -r requirements-browser.txt
python -m playwright install chromium --only-shell
python -m tests.browser_smoke
```

The browser suite creates its own temporary DB, accounts and local HTTP endpoint. Set CHROMIUM_BIN for an existing Chromium executable. For the separate Korean raster OCR check, install the Korean model and Noto CJK font and run the OCR test in [the acceptance suite](../tests/test_ocr.py). / 브라우저 검사는 가상 계정·임시 DB·로컬 HTTP 서버를 생성한다. 설치된 Chromium을 지정하려면 CHROMIUM_BIN을 사용한다. 한글 이미지 OCR 검사는 한글 언어팩과 Noto CJK 글꼴을 설치하면 실행된다.

## Lobby scanner · 로비 스캐너

On the lobby Windows PC, install the manufacturer's WIA driver and connect one scanner. With Python 3 installed, run the following from the project directory while the student station is in service. Replace the example with the exact school site origin. / Windows 로비 PC에 제조사 WIA 드라이버를 설치하고 스캐너 한 대를 연결한다. Python 3을 설치한 뒤 운영 중에는 프로젝트 폴더에서 아래 명령을 실행한다. 예시 주소를 실제 학교 사이트 주소로 바꾼다.

```powershell
py -3 scripts/lobby_scanner.py --origin https://approval.school.example
```

Open the school site in Edge or Chrome and allow local network access if prompted. Log in as a student, place one page on the scanner, select **스캔 시작**, inspect the image, then choose **다시 스캔** or **확인 후 제출**. You can also select a scan of the printed form through file intake. / Edge 또는 Chrome에서 학교 사이트를 열고 로컬 네트워크 접근을 묻는 경우 허용한다. 학생으로 로그인해 원고 한 장을 올리고 **스캔 시작**을 누른다. 미리보기를 확인하고 **다시 스캔** 또는 **확인 후 제출**을 누른다. 인쇄 양식을 미리 스캔한 파일은 **기존 파일로 접수**에서 선택한다.

The adapter listens on 127.0.0.1:17653 and returns the scanned page to the browser in memory. After setup, verify preview orientation, legibility and successful submission using a fictional form on the actual device. / 연결 프로그램은 로비 PC 내부 주소에서만 수신하며, 스캔 이미지를 메모리에서 브라우저로 전달한다. 설치 후 실제 기기에서 가상 기안서로 미리보기 방향·판독성·접수를 확인한다.
