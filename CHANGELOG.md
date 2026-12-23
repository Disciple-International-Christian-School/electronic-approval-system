# Project changelog · 프로젝트 변경 이력

Append milestones in chronological order. Include the date, outcome and verification or pending decision. Git records the exact changes. The [handoff](docs/handoff.md) records where work resumes. / 작업을 시간순으로 추가한다. 날짜·결과·검증 또는 미결 결정을 적는다. 정확한 변경 내용은 Git에서, 현재 재개 지점은 인수인계에서 확인한다.

## 2026-11-26

- **Repository initialized · 저장소 초기화** — Established the computer-lab approval project scope on `main`. / `main`에 컴퓨터실 기안서 전산화 프로젝트의 범위를 기록했다.
- **School workflow documented · 학교 운영 흐름 정리** — Recorded five student-facing states, scan intake, review, revisions, rejection, reminders and archiving. Captured six school decisions, starting with private detail access at the lobby. / 학생용 다섯 상태와 스캔 접수·결재·수정·반려·지연 알림·보관 흐름을 정리했다. 로비 상세 열람을 첫 번째로 학교가 정할 여섯 질문을 기록했다.
- **Cross-device handoff established · 기기 간 인수인계 구성** — Added a start page, agent instructions, the current checkpoint and a repeatable document check. D01 is the next decision. / 시작 안내·에이전트 작업 규칙·현재 재개 지점·반복 가능한 문서 검사를 추가했다. 다음 결정은 D01이다.
- **Initial plan recorded · 초기 기획안 반영** — Linked the original proposal to D01–D03 and documented reviewer edits alongside student resubmission. / 초기안을 D01~D03에 연결하고 결재자 직접 수정과 학생 재제출을 각각 기록했다.

## 2026-11-30 · Core implementation / 결재 처리 구현

- Built a transactional document store with immutable decisions and revision hashes, a durable notification queue, scan normalization and CORE-backed identity. / 스캔 변환·CORE 본인 인증·문서 처리·개정 해시·변경 불가 결재 기록·알림 대기열을 구현했다.

## 2026-11-30 · Role screens / 역할별 화면

- Added the public lobby, student kiosk session, scan markup, mobile approval inbox, archive PDF and administrator configuration. / 로비 현황판, 학생 인증·스캔 수정, 모바일 결재함, 보관 PDF와 관리자 설정 화면을 연결했다.

## 2026-11-30 · Verification and operations / 검증과 운영

- Verified CORE UUID ownership, conservative staff-scan matching, revision replacement, access checks, reminder timing, simultaneous decisions, Korean OCR, backup and browser journeys with fictional data. / 가상 데이터로 CORE 소유권, 관리자 스캔 대조, 최신본 교체, 접근권한, 재알림 시각, 동시 승인, 한글 OCR, 백업 및 브라우저 경로를 확인했다.
- Added the reproducible test suite, CI definition, operating instructions and D01–D06 implementation defaults. School pilot connections remain to be verified. / 재현용 테스트·CI 정의·운영 설명서·결정별 구현 기본값을 추가했다. 실제 학교 연동 검증은 남아 있다.

## 2026-12-01 · Reliable intake and classification / 접수 재시도와 미분류 처리

- Kept the receipt tied to the first scan and title across retries and revisions. Verified a lost response and a changed file through the student upload screen. / 접수 재시도를 첫 스캔과 제목에 연결했다. 학생 접수 화면에서 응답 유실 후 같은 파일 재시도와 다른 파일 선택을 검증했다.
- Allowed administrators to route verified student submissions during a roster outage. Office intake still requires a roster match. Added HTTP coverage for wrong student numbers, duplicate routing and private office receipts. / 명부 조회가 중단되어도 관리자가 본인 인증 학생의 미분류 건을 결재자에게 배정할 수 있게 했다. 교직원 대리 접수에는 명부 확인을 유지하고 학번 불일치, 중복 배정, 미확인 문서의 비공개 처리를 HTTP로 검증했다.

- 2026-12-01 · Add student lobby scanner capture, private preview, rescan and explicit submission, with a Windows WIA adapter. / Windows WIA 연결 프로그램과 학생의 로비 직접 스캔·비공개 미리보기·재스캔·제출 확정 기능을 추가했다.

## 2026-12-01 · Subject decisions and final use / 과목별 결재와 최종 사용

- Added registration from a signed, subject-marked paper form and routed it to the student's class teachers, fixed coordinator and principal. / 학생리더 서명과 줄별 과목 표시가 있는 양식을 접수하고, 해당 학년·반 과목 선생님들과 지정 담당 선생님, 교장 선생님에게 순서에 맞게 전달하도록 했다.
- Added per-subject draft and completion, direct strikethroughs on the scan, explicit rejection and per-subject lobby results. Whole-request rejection preserves previous approvals in history and closes reapplication under that receipt. / 과목별 초안·결재 완료, 원본 취소선, 거절 확인과 로비 과목별 표시를 추가했다. 전체 거절 시 이전 승인을 이력에 보존하며 재신청은 새 서명 양식으로 접수한다.

## 2026-12-02 · School filing operations / 학교 기안서 운영

- Applied verified scan intake, protected originals, administrator correction, reapproval and teacher reassignment. Principal approval starts the seven-day permission period. / 원본 보존·검증 대기·관리자 보정·재결재·교사 변경을 반영하고 교장 최종 승인부터 7일의 유효기간을 적용했다.
- Added Google staff login, school notifications and phone push, role-specific history, administrator reports and daily verified backups. / 교직원 Google 로그인, 시스템·휴대폰 알림, 역할별 이력, 관리자 통계와 일별 자동 백업을 추가했다. [Current school rules · 현행 규칙](docs/current-approval.md)

## 2026-12-02 · Windows backup compatibility / Windows 백업 호환성

- Flush each SQLite snapshot through a writable file handle so Windows can publish verified daily backups. / 저장 권한이 있는 파일 핸들로 SQLite 백업본을 동기화해 Windows에서도 일별 백업을 저장한다.

## 2026-12-02 · CORE connection check / CORE 접속 점검

- Added a server-side readiness check for CORE Auth and the approval lookup that makes no student lookup. / 학생 정보 조회 없이 CORE 인증과 기안서용 단건 조회 연결을 점검하는 명령을 추가했다.
## 2026-12-01 · School paper form / 학교 종이 기안서

- Recorded the existing supervisor signature field, the student number and name fields, and the 12 printed choices for each activity. / 기존 감독자 서명란, 학번·이름 입력란과 활동별로 표시할 선택 항목 12개를 기록했다.

## 2026-12-09 · School workflow integration · 학교 결재 통합

- Combined the signed-scan workflow from PR #4 and the demo staff password controls from PR #5 for review against `main`. Google handles school staff credentials. / 기본 브랜치에서 함께 검토할 수 있도록 PR #4의 서명 스캔 결재와 PR #5의 데모 교직원 비밀번호 변경을 통합했다. 학교 교직원 계정 인증은 Google에서 관리한다.

- Subject teachers now approve or reject one subject at a time. Their scan view is read-only, and pending drafts from earlier versions cannot become final marks. Students may file a new signed request for a rejected subject. / 과목 결재는 과목별 승인·거절로 확정했다. 과목 선생님은 원본을 열람하며 종전 미확정 초안은 새 결재에 반영되지 않는다. 학생은 거절된 과목을 새로 작성해 서명받은 기안서로 다시 신청할 수 있다.

## 2026-12-09 · Per-subject paper scan · 과목별 종이 기안서 스캔

- Added registration and subject-bubble reading for the December 9 three-block PDF, image and scanned-PDF intake, and read-only highlighting of the selected teacher’s entries. / 12월 9일 세 칸 양식에서 표와 과목 표시를 읽어 사이트명·활동 필기를 담당 교사에게 연결한다. 스캔 PDF와 이미지 접수를 지원하며, 과목 결재 화면에 해당 필기를 강조한다.

## 2026-12-10 · Three- and four-block scans · 3칸·4칸 양식 인식

- Added the four-block master to form downloads and printing. A single upload can contain both layouts, with separate subject, site and activity recognition for each used block. / 4칸 양식을 다운로드와 출력에 추가했다. 3칸·4칸 양식을 한 파일로 접수해도 쪽마다 양식을 구분하고 작성한 칸별로 과목과 사이트명·활동을 연결한다.

## 2026-12-22 · CORE verification at intake · 접수 시 CORE 조회 검증

- Invalid CORE responses now keep the scan in private verification until a retry can check the student's current class. A school-mode regression test covers a mixed three- and four-block filing, delayed routing and a single receipt after recovery. / CORE 응답 형식이 잘못되면 스캔을 비공개로 보관하고 학생의 현 학급을 다시 확인한다. 학교 모드 테스트에서 3칸·4칸 혼합 기안서가 복구 후 한 번만 접수되고 해당 학급 교사에게 배정되는지 검증했다.
- Added a [read-only check](docs/core-readiness.sql) for installed CORE functions and role grants. / 학생 정보를 조회하지 않고 CORE 함수 설치 여부와 실행 권한을 확인하는 읽기 전용 점검 파일을 추가했다.

## 2026-12-23 · Roster-assisted scan review · 명부 기반 스캔 보정

Added private administrator review of a single uncertain number or name, revalidation against the existing lookup, and a fictional offline scan check for both A4 layouts. / 학번 또는 이름 한 항목이 불확실할 때 관리자가 비공개로 원본과 대조하고 기존 조회 기능으로 재검증한다. 두 A4 양식 모두 가상 명부로 접수 없이 실험할 수 있다.

## 2026-12-23 · Teacher signatures and paper copies · 과목 교사 서명과 대면 결재용 출력

Both forms now include indexed teacher cells. Added single-block coverage for all seven positions, teacher self-registration, decision-time signature snapshots, and private printing for active and rejected scans. / 두 양식에 신청 번호별 교사 결재란을 추가했다. 일곱 위치의 단일 신청을 검증하고, 교사 본인 서명 등록, 승인 시점 서명 보존, 결재 중·반려 건을 포함한 비공개 인쇄를 지원한다.

## 2026-12-23 · Original approval layout · 원본 결재란 복원

Restored the upper-right approval box, sized subject columns to each page’s actual requests and added fixed coordinator and principal signatures with separate approval checks. / 원본의 오른쪽 위 결재란을 복원했다. 각 쪽의 신청 과목에 맞춰 과목담당 칸 수를 조정하며 담당교사와 교장 서명을 각 결재에 맞게 표시한다.

## 2026-12-23 · Printed approval names · 결재란 가독성 개선

Adjusted spacing for Korean, Latin text and dates. Verified one to four subjects on fictional scans and printed four A4 pages in Chromium at two viewport widths. / 한글과 영문, 날짜가 섞인 결재란의 글자 간격과 칸 너비를 조정했다. 가상 스캔으로 1~4과목을 확인하고 Chromium에서 두 화면 너비로 A4 네 쪽을 출력했다.
