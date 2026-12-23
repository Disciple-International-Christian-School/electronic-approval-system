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

In demo mode, sign in as `office` and select **내 비밀번호 변경** on the dashboard or under **운영 설정**. A demo approver has the same control in their inbox. Enter the current password, then the new password twice (12–256 characters). This signs the account out on all devices and preserves its filings and decisions. At school, staff use their registered Google account and students use their CORE PIN. / 데모에서는 `office`로 로그인해 첫 화면 또는 **운영 설정 → 내 비밀번호 변경**을 연다. 데모 결재자는 결재함에서 같은 버튼을 사용한다. 현재 비밀번호를 입력하고 새 비밀번호(12~256자)를 두 번 입력하면 모든 기기에서 해당 계정이 로그아웃된다. 기존 기안서와 이력은 보존된다. 학교에서는 교직원이 등록된 Google 계정으로, 학생이 CORE PIN으로 로그인한다.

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
3. As a reviewer, open a filing, confirm that the scan is read-only, and select **과목 승인** or **과목 거절**. For a rejection, check the subject name before confirming. Verify the student can see the decision and start a new filing. / 과목 선생님으로 기안서를 열어 스캔이 읽기 전용인지 확인하고 **과목 승인** 또는 **과목 거절**을 선택한다. 거절 시 과목명을 확인하고 확정한다. 학생 화면에서 결과를 확인하고 새 기안서 등록을 열어 본다.
4. Complete all other subjects and have the coordinator pass the surviving activities to the principal. After the principal approves, check final use eligibility. On a separate application, reject all subjects and check that routing stops before the coordinator. / 나머지 과목의 결재를 모두 마치고 담당 선생님이 승인된 내용을 교장 선생님께 보낸다. 최종 승인 후 사용 가능 여부를 확인한다. 다른 신청으로 전 과목 거절 시 담당 선생님께 넘어가지 않는지도 확인한다.

```sh
python -m approval print-form form-2601.pdf --student 2601
python -m approval sample-scan sample-2601.pdf --student 2601
```

The application generates A4 sheets with eight activity lines and up to eight subject choices per sheet. Print the current form and scan upright with all four corner marks visible. Use one student identity throughout a multi-page submission and collect the student leader’s signature on the first submitted page. Upload one PDF (up to 12 pages), JPEG or PNG of up to 12 MiB. The signature check looks for visible handwritten marks in the designated area. The school verifies the signer in person. / 앱 양식은 A4 한 장에 활동 8줄과 최대 8개 과목 칸을 배치한다. 현재 양식으로 출력하고, 네 모서리 표시가 잘리지 않도록 정방향으로 스캔한다. 여러 쪽을 제출할 때는 모두 같은 학생으로 작성하고 제출 첫 장에 학생리더의 서명을 받는다. 파일은 12 MiB 이하 PDF(최대 12쪽)·JPEG·PNG를 지원한다. 시스템은 지정된 서명란의 필기 흔적을 확인하고, 서명자 본인 확인은 대면 서명 절차에서 이뤄진다.

## Scan a three- or four-block form · 3칸·4칸 과목별 작성 양식 스캔

Choose **3과목 양식 (PDF)** or **4과목 양식 (PDF)** on the intake screen. Student copies include the student number and name. The paired lobby and administrator issue blank copies. Both [three-block](../approval/forms/subject-blocks.pdf) and [four-block](../approval/forms/subject-blocks-4.pdf) blanks are also available to print directly. Upload normally, even when one PDF contains both versions. / 접수 화면에서 3과목 또는 4과목 양식을 선택한다. 학생용에는 학번과 이름이 미리 기입되고 로비·관리자용은 빈 양식이다. 두 원본 링크에서 직접 출력할 수도 있다. 한 PDF에 두 양식을 섞어 제출해도 각 쪽을 자동으로 구분한다.

With the CLI, run `python -m approval print-form school-blocks.pdf --layout blocks` for three blocks or use `--layout blocks-4` for four. Use the numbered form for subjects outside the 12 printed choices. / 명령줄에서 3칸은 `--layout blocks`, 4칸은 `--layout blocks-4`로 출력한다. 12개 선택지에 없는 학교 등록 과목은 번호형 양식을 사용한다.

Fill one circle per used block and write the activity in its right-hand area. Use the site field for the website if applicable. Scan the whole page upright and in focus as PDF, JPG or PNG. The teacher sees the site and activity in the student’s handwriting. Empty blocks are skipped. Missing, faint or multiple subject selections on a written block are held for administrator review. Missing activities or signatures require a rescan. / 사용하는 칸마다 동그라미 하나를 칠하고 오른쪽에 활동을 작성한다. 사용할 사이트가 있으면 사이트명 칸에 적는다. 종이 전체가 보이도록 정방향으로 선명하게 스캔한 PDF·JPG·PNG를 제출한다. 과목 선생님은 사이트명과 활동을 원래 필체로 확인한다. 빈칸은 건너뛰고, 작성한 칸의 과목이 누락·흐림·중복이면 관리자가 원본을 확인한다. 활동이나 서명이 빠지면 다시 스캔한다.

## Offline scan rehearsal · 결재 없는 스캔 실험

1. Print each [three-block](../approval/forms/subject-blocks.pdf) and [four-block](../approval/forms/subject-blocks-4.pdf) blank on A4 at actual size. Write **2601 / 가상학생 가** on both. Use a fictional signature. Fill the first math bubble on the three-block sheet and the fourth block’s science bubble on the other. Write a site and activity in each used block. / 3칸·4칸 빈 양식을 A4 실제 크기로 한 장씩 출력한다. 두 장 모두 학번 **2601**, 이름 **가상학생 가**를 쓰고 학생리더 칸에는 테스트용 서명을 한다. 3칸은 첫째 칸에 수학, 4칸은 넷째 칸에 과학을 하나씩 칠하고 해당 칸에 사이트명과 활동을 적는다.
2. Start at 300 dpi, keeping all four edges visible. Save separate upright PDF, JPG or PNG files under 12 MiB. For an optional error test, use a third fictional sheet with **261 / 가상학생 가**. / 300dpi를 권장한다. 네 모서리를 모두 포함해 정방향으로 스캔하고 한 장씩 12MB 이하 PDF·JPG·PNG로 저장한다. 학번 누락을 재현하려면 별도 연습지에 **261 / 가상학생 가**를 쓴다.
3. Use the Python environment and Tesseract language packs described above. Windows users can drag one file onto [check-scan.cmd](../check-scan.cmd) after the first two PowerShell setup commands. Or run the command below. No login, server, school database or CORE connection is needed. Use fictional information only. / 위에서 설명한 Python과 Tesseract 한글·영어 언어팩이 필요하다. Windows에서는 위 PowerShell 명령 중 가상환경 생성과 패키지 설치 두 줄만 실행한 뒤 스캔 파일 하나를 `check-scan.cmd` 위로 끌어 놓는다. 또는 아래 명령을 쓴다. 로그인·서버 실행·학교 DB·CORE 연결은 필요 없다. 가상 정보만 사용한다.

```sh
python -m approval check-scan scan.pdf
```

Expect a signature mark, the correct block number and subject, and a fictional roster match. The optional three-digit case should suggest 2601 when the name reads exactly. The tool uses a temporary demo database, never files or notifies, and does not grade handwriting. Record the expected and observed values for each sheet. / 서명 흔적, 칸 번호·과목, 학번·이름을 종이와 대조한다. 세 자리 실험은 이름이 정확히 읽히면 2601이 후보로 나온다. 임시 데모 DB만 사용하며 접수나 알림은 발생하지 않는다. 손글씨 내용을 채점하지 않는다. 각 장의 실제 기입값과 판독값을 함께 기록한다.

For a full rehearsal, use a fresh demo server and sign in as `office`. Upload under **기안서 접수**. Review held scans in **운영 설정 → 스캔 확인 대기 → 인식 확인·보정**. Compare both fields on the paper. If a partial number has no listed candidate, look up the four digits from the paper. Never approve an unreadable or conflicting paper. / 전체 흐름을 보려면 별도 데모 서버에서 `office`로 로그인하고 기안서 접수에서 파일을 올린다. 운영 설정의 스캔 확인 대기에서 인식 확인·보정을 연다. 학번과 이름을 모두 대조한다. 학번 일부가 누락됐고 후보가 없으면 원본의 네 자리로 조회한다. 원본이 다르거나 읽히지 않으면 재스캔 처리한다. 학번을 일부러 생략한 연습지는 후보 표시까지만 확인한다.

## Print for in-person review · 대면 결재용 인쇄

1. Print the [three-block](../approval/forms/subject-blocks.pdf) or [four-block](../approval/forms/subject-blocks-4.pdf) form. One block anywhere is enough. For a test, use just the second block on the first form and the fourth block on the second. / 3칸 또는 4칸 양식을 출력한다. 어느 한 칸만 작성해도 된다. 예를 들어 3칸은 둘째 칸만, 4칸은 넷째 칸만 작성한다.
2. As a reviewer, open **내 결재 서명**. Draw or choose a tightly cropped JPG/PNG up to 5 MB on white. Check consent and save before approving. Change or remove the signature here for future approvals. Re-register if an older subject-only signature should also apply to coordinator and principal approvals. / 결재자 계정에서 **내 결재 서명**을 열고 직접 그리거나 흰 배경에 서명만 있는 5MB 이하 JPG·PNG를 선택한다. 사용 동의 후 승인 전에 저장한다. 변경과 삭제는 이후 승인에 적용한다. 과목 전용으로 등록한 기존 서명을 담당교사·교장 승인에도 사용하려면 다시 등록한다.
3. Open the filing and choose **결재 현황 인쇄**. In the print dialog select A4 portrait. Verify one upper-right cell per requested subject on the page, then one coordinator and one principal cell. Check the receipt number and print time. Pending or rejected blocks have space for an in-person signature. Confirm the final outcome with the school before use. / 기안서 상세에서 **결재 현황 인쇄**를 눌러 A4 세로로 인쇄한다. 각 쪽 오른쪽 위에 실제 과목 수만큼 과목담당 칸이 있고 이어서 담당교사·교장 칸이 각각 하나인지 확인한다. 접수번호와 출력 시각도 확인한다. 대기·거절된 과목은 빈칸에 직접 서명받을 수 있다. 사용 전 학교의 최종 승인 여부를 확인한다.
4. Back up the database before upgrading. Schema v5 preserves the consent scope for teacher signatures. Protect backups like the originals. No change to CORE is needed. / 배포 전에 DB를 백업한다. 버전 5는 기존 교사 서명의 사용 동의 범위를 보존한다. 백업도 원본과 같이 보호한다. CORE 변경은 없다.

## Production connections · 학교 환경 연결

Run one persistent application instance behind an HTTPS reverse proxy, with a local private data directory and a supervised restart. Route the entire origin to the app. The request Origin must match APP_ORIGIN. The built-in worker checks the durable queue every 30 seconds while the app runs. / 상시 가동하는 학교 서버에서 HTTPS 역방향 프록시 뒤에 한 인스턴스를 운영한다. 경로 전체를 앱으로 전달하고 프록시의 요청 크기 제한을 17 MiB 이상으로 설정한다. 앱 종료 중에는 발송이 중지되며 재시작 시 대기열을 이어 처리한다.

| Setting · 설정 | Use · 용도 |
|---|---|
| `APP_ORIGIN` | Public HTTPS origin used by Google sign-in and the web app. Register `APP_ORIGIN/api/google/callback` as an authorized Google redirect URI. / 학교 HTTPS 원점을 지정하고 해당 원점의 `/api/google/callback`을 Google 승인 리디렉션 URI로 등록한다. |
| `DICS_DB` | Absolute SQLite path on private local storage. Use a different path for the demo. / 운영 DB를 비공개 로컬 경로에 보관하고 시연 DB 경로를 분리한다. |
| `DICS_BACKUP_DIR` | Private backup directory. Use a separate protected disk for recovery after a disk failure. Defaults to `backups` beside the database. / 백업 전용 디렉터리를 지정한다. 디스크 고장에도 복구하려면 별도 보호 저장장치를 연결한다. 기본값은 DB 디렉터리 아래의 `backups`다. |
| `CORE_SUPABASE_URL`, `CORE_PUBLISHABLE_KEY`, `CORE_LOOKUP_KEY` | Students sign in through CORE. The server-only lookup key verifies the active student's identity and current-term class during form issue and intake. The school must provision the [single-student lookup · 학생 단건 조회](core-lookup.sql) on the corresponding CORE schema. / 학생 인증은 CORE에서 처리한다. 운영 학교의 CORE 스키마에서 단건 조회 함수를 준비하고 서버 전용 키로 양식 출력·접수 시 재학 정보와 현 학기 학급을 확인한다. |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | Google OAuth web client. Authorized staff and administrators sign in with their preregistered, verified personal Gmail accounts. / Google 웹 애플리케이션 클라이언트 설정. 교직원·관리자는 미리 등록한 본인의 인증된 Gmail을 사용한다. |
| `DICS_VAPID_PUBLIC_KEY`, `DICS_VAPID_PRIVATE_KEY`, `DICS_VAPID_SUBJECT` | Web Push VAPID key pair and operator contact (e.g. a `mailto:` URI). Keep the private key on the server. Staff must grant notifications on their own device. In-app notices work independently. / 웹 푸시용 VAPID 키 쌍과 운영자 연락처를 설정하고 비밀 키는 서버에만 보관한다. 휴대폰에서 알림 수신을 허용한다. 사이트 알림함은 별도로 이용 가능하다. |
| `DICS_OCR_LANG`, optionally `TESSDATA_PREFIX` | Default `kor+eng`. Keep both trained-data files available to worker processes. / 기본 언어는 한·영이며 변환 프로세스에서도 언어팩을 읽을 수 있어야 한다. |

In school mode leave DICS_DEMO unset. Run `python -m approval admin YOUR_ACCOUNT@gmail.com` with the authorized administrator’s personal Gmail address, then register active staff accounts under 운영 설정. The production flow uses Google for staff, CORE for students, and local roles for authorization. Previous SMTP and delegation settings apply only to older sequential filings. For a staff change on a school form the administrator updates the class/subject assignment. / 운영 모드에서는 DICS_DEMO를 해제한다. 위 명령의 예시 주소를 학교에서 승인한 관리자의 개인 Gmail로 바꾸어 등록한 뒤 운영 설정에서 교직원 계정을 등록한다. 교직원은 Google, 학생은 CORE로 인증하고 앱이 역할별 권한을 확인한다. 이전 SMTP·대리 결재 설정은 종전 순차 결재용이다. 학교 양식 담당자가 바뀌면 관리자가 학급·과목 배정을 변경한다.

### Verify CORE access · CORE 접속 점검

The CORE operator can run [core-readiness.sql](core-readiness.sql) on the school project. The query reads PostgreSQL metadata only. It returns five flags without calling either function or reading student records. Share only the flags. / CORE 담당자는 학교 프로젝트에서 [core-readiness.sql](core-readiness.sql)을 실행한다. 두 함수를 호출하거나 학생 명부를 열지 않고 PostgreSQL에 등록된 함수 정보와 실행 권한만 확인한다. 결과는 아래 다섯 항목의 참·거짓만 공유한다.

| Flag · 결과 | Meaning of `true` · 참의 의미 |
|---|---|
| `self_installed` | The student login resolver exists. / 로그인한 학생의 본인 조회 함수가 있다. |
| `self_access_ok` | Authenticated users can execute it and anonymous users cannot. / 로그인한 사용자가 실행할 수 있고 익명 사용자는 실행할 수 없다. |
| `lookup_installed` | The single-student lookup with a text argument exists. / 문자형 학번을 받는 단건 조회 함수가 있다. |
| `lookup_contract_ok` | It accepts `p_student_no`, returns one JSONB value and uses the caller's privileges. / 인수명은 `p_student_no`이며 호출자의 권한으로 실행하고 JSONB 값 하나를 반환한다. |
| `lookup_access_ok` | Of the three checked roles, only `service_role` can execute the lookup. / 점검한 세 역할 중 서버 역할인 `service_role`만 단건 조회를 실행할 수 있다. |

If a flag is false, have the CORE operator review the definition and grants in the owning project. The [lookup proposal](core-lookup.sql) changes the database. The readiness query makes no changes. / 거짓인 항목은 CORE 담당자가 관리 프로젝트에서 함수 정의와 권한을 확인한다. [단건 조회 제안서](core-lookup.sql)는 DB를 변경하는 SQL이므로 상태 확인에는 위의 읽기 전용 점검 파일을 사용한다.

With all flags true and the three CORE settings configured on the approval server, run the command below. It checks Auth health and calls the lookup with a null student number using the server key. It prints no keys, student data or PINs and creates no local database. / 다섯 항목이 모두 참이면 기안서 서버에 CORE 설정 세 개를 지정하고 아래 명령을 실행한다. 인증 서버 상태를 확인하고 서버 키로 학번을 비워 단건 조회를 호출한다. 키·학생 정보·PIN을 출력하거나 로컬 DB를 만들지 않는다.

```sh
python -m approval check-core
```

Use a school database separate from the demo. Configure the class assignments below before printing. Then sign in with an authorized test account, confirm the class on the numbered form, and submit a signed test sheet with the fourth block filled. Verify the receipt and assigned teacher in the site inbox. / 데모와 별도의 학교용 DB에 아래 학급별 담당자를 먼저 등록한다. 학교가 승인한 시험 계정으로 로그인해 번호형 양식에서 현 학급을 확인한다. 4칸 양식의 네 번째 칸을 작성하고 서명받아 접수한 뒤 담당 교사의 사이트 알림함에서 접수번호를 대조한다.

Configure class labels matching CORE and the corresponding subject teachers before printing. The example below uses demo logins and student mappings. For school operation replace staff logins with registered Gmail addresses. Production reads each student’s class from CORE. / 양식 출력 전 CORE와 일치하는 학급명과 과목별 교사를 설정한다. 아래는 시연용 교직원 ID와 학생별 학급 예시다. 학교 운영 시에는 등록한 교사의 Gmail 주소를 넣고 학생의 현 학기 학급은 CORE에서 확인한다.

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

Use `python -m approval serve --host 127.0.0.1 --port 8080` behind the proxy. Keep credentials and scans in the school's private environment. Agree the retention period for scans and backups with the school. Check the actual CORE lookup, Google sign-in, the printed paper and notification receipt on staff phones during rollout. / 프록시 뒤에서 위 명령으로 가동하고 자격 증명과 스캔은 학교 비공개 환경에 둔다. 스캔·백업의 보관 기간을 정하고 운영 전 실제 CORE 조회·Google 로그인·인쇄 양식 판독·교직원 휴대폰 수신을 확인한다.

## Database and recovery · DB 관리와 복구

| Records · 레코드 | Contents · 보존 내용 |
|---|---|
| users / sessions | Staff roles, Google bindings, student UUIDs and hashed session tokens. / 교직원 역할·Google 계정 연결·학생 영구 UUID·해시 세션. |
| teacher_signatures / subject_signatures / paper_blocks | Current teacher ink, decision snapshots and page/slot mappings. / 교사 등록 서명, 승인 시점 서명과 쪽별 신청 칸 매핑. |
| docs / versions / scan_originals / school_scan_queue | Current reviewable PDF, revision hashes, original upload for new school forms, and unverified scans awaiting CORE or an administrator. / 현재 결재 PDF, 개정별 해시, 신규 학교 양식의 업로드 원본, CORE·관리자 확인 대기 중인 스캔. |
| approval_tasks / approval_lines / school_status | Decisions, marks, class at filing, withdrawal and principal approval time. / 과목·단계별 결재와 활동 줄, 제출 당시 학급, 회수 여부와 교장 승인 시각. |
| events / admin_log / decision_archive / administrative_marks | Decision and operator histories, earlier rounds and forced-rejection marks. / 결재·관리자 이력, 재결재 전 결정, 강제 거절 취소선. |
| notices / notice_tasks / push_subscriptions / push_delivery / outbox | Inbox, notification assignments, browser subscribers and pending deliveries. / 시스템 알림함, 배정 연결, 브라우저 구독과 발송 대기열. |

While the application runs, its worker takes one SQLite online backup per Korean calendar day on the first successful check. It includes committed changes in the WAL and checks both database integrity and foreign keys before publishing the file. A failed copy can be retried on the next worker cycle. The filename uses the database stem and date, for example `school-2026-12-02.sqlite3`. To take an extra snapshot, run `python -m approval backup /private/backup/extra.sqlite3` with an existing parent directory and a new filename. / 서비스 가동 중 한국 날짜 기준으로 그날 처음 성공한 점검에서 자동 백업을 한 번 생성한다. WAL에 커밋된 변경도 포함하며 무결성과 외래 키 검사 후 완성본을 공개한다. 실패하면 다음 주기에 다시 시도한다. 파일명은 DB 이름과 날짜로 구성된다. 추가 백업은 기존 비공개 폴더에서 새 파일명을 지정해 실행한다.

To restore, stop the service, preserve the live database directory including its WAL, and copy the verified snapshot into a new private directory. Set `DICS_DB` to this restored copy. In isolated recovery rehearsals disable external network delivery to prevent real notifications. Start the app and check a receipt, its scan and decision history before routing school traffic back. / 복원할 때는 서비스를 중지하고 WAL을 포함한 기존 DB 디렉터리를 보존한다. 검증된 백업을 새 비공개 디렉터리에 복사하고 그 파일을 `DICS_DB`로 지정한다. 복구 시연 환경에서는 실제 알림 전송을 차단한다. 앱을 가동해 접수번호·원본·결재 이력을 확인한 뒤 학교 트래픽을 연결한다.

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

Open the school site in the lobby's persistent browser profile. In administrator settings register that browser as a lobby scanner and sign out. A student can submit a scan on the paired device without using the administrator account. Permit local-network access when prompted, select **스캔 시작**, inspect the preview and submit. For a personal filing or private history the student can use their own sign-in. / 로비의 고정 브라우저 프로필에서 학교 사이트를 연다. 관리자가 해당 브라우저를 로비 스캐너로 등록한 뒤 로그아웃한다. 학생은 이 기기에서 관리자 계정 입력 없이 종이를 접수한다. 필요하면 로컬 네트워크 접근을 허용하고 **스캔 시작** 후 미리보기를 확인해 제출한다. 본인 계정으로도 접수할 수 있고 개인 이력은 학생이 직접 로그인해 확인한다.

The adapter listens on 127.0.0.1:17653 and returns the scanned page to the browser in memory. After setup, verify preview orientation, legibility and successful submission using a fictional form on the actual device. / 연결 프로그램은 로비 PC 내부 주소에서만 수신하며, 스캔 이미지를 메모리에서 브라우저로 전달한다. 설치 후 실제 기기에서 가상 기안서로 미리보기 방향·판독성·접수를 확인한다.
