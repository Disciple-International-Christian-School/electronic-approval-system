# Current handoff · 현재 인수인계

## 2026-12-23 · Original approval box · 기존 기안서 결재란

[PR #11](https://github.com/Disciple-International-Christian-School/electronic-approval-system/pull/11) on `codex/paper-approval-print` now uses an upper-right table like the original school form. The filed copy has one signature cell per distinct subject on each page, then one coordinator and one principal cell. Prior authorizations for subject-only signatures retain their original scope. / PR #11에서 기존 학교 양식처럼 우측 상단에 결재 표를 배치했다. 출력 시 쪽별 실제 신청 과목마다 한 칸씩 두고 담당교사·교장 칸을 각각 하나씩 둔다. 과목 전용으로 등록한 서명은 이전 사용 범위를 유지한다.

Long subject and signer names now use available width without moving the scan. Four fictional filings, including a single middle block and nonadjacent blocks, passed recognition and A4 print checks at 390 and 1280 px. / 긴 과목명과 서명자 이름은 스캔 위치를 유지한 채 남는 너비를 활용한다. 가운데 한 칸만 쓴 경우와 떨어진 두 칸을 쓴 경우를 포함해 가상 기안서 네 건의 인식과 두 화면 너비에서의 A4 출력을 확인했다.

Paper print tests and Chromium rehearsal passed. Both former and current three- and four-block masters were recognized. Merge #11 before #10. Back up the approval DB before schema v5. Next, verify pen and scanner quality on paper, then the existing live CORE checks. / 결재란 인쇄 테스트와 Chromium 시연을 통과했다. 이전 및 최신 3칸·4칸 양식 모두 인식했다. #11을 먼저 병합하고 #10을 병합한다. 버전 5 적용 전 기안서 DB를 백업한다. 실제 필기와 스캐너·프린터 점검, 운영 CORE 확인이 남았다.

## 2026-12-23 · In-person review · 대면 결재용 인쇄

Branch `codex/paper-approval-print` builds on [PR #10](https://github.com/Disciple-International-Christian-School/electronic-approval-system/pull/10) at `858a5de`. Merge the print branch into that review branch before merging the combined changes into main. The new A4 masters keep the scanning grid and add teacher cells. Teachers register their own ink for future subject approvals. Owners and authorized reviewers can print the current decision state even after rejection. / PR #10 위에 인쇄 기능 브랜치를 만들었다. 인쇄 기능을 먼저 PR #10 브랜치에 병합하고 합쳐진 변경을 main에 반영한다. 기존 인식 영역을 유지하고 각 양식에 교사 결재란을 추가했다. 교사는 본인 서명을 등록하며 이후 승인부터 적용한다. 학생 본인과 권한이 있는 결재자·관리자는 반려 후에도 현재 결재 내역을 인쇄할 수 있다.

104 local tests passed, including a skewed single-block image at each of the seven positions, mixed-page signature placement, rejected and reset decisions, old layout recovery and database upgrade. Chromium covered signature drawing and print dispatch. Two A4 pages printed to PDF at both viewport widths. Back up the approval DB before schema v4, then test [in-person printing](operations.md#print-for-in-person-review--대면-결재용-인쇄) with fictional handwriting on the school scanner and printer. Hardware checks and the previous live CORE checks remain open. / 로컬 테스트 104개를 통과했다. 일곱 위치의 단독 신청, 혼합 양식의 서명 위치, 반려·재결재, 기존 양식과 DB 업그레이드를 확인했다. Chromium에서 서명 입력과 인쇄 호출을 검증하고 두 화면 너비에서 A4 두 장으로 PDF 출력을 확인했다. 버전 4 적용 전 기안서 DB를 백업하고 학교 스캐너·프린터에서 가상 손글씨를 시험한다. 현장 기기와 기존 운영 CORE 검증은 남아 있다.

## 2026-12-23 · Roster-assisted review · 학생 후보 확인

[PR #9](https://github.com/Disciple-International-Christian-School/electronic-approval-system/pull/9) merged at `7e55d24`. Branch `codex/roster-ocr-review` adds administrator-only correction for one uncertain identity field. The existing CORE lookup remains authoritative. No CORE or teacher assignment changes. / PR #9 병합본을 기준으로 기안서에서 관리자 전용 학번·이름 보정을 추가했다. 최종 신원 확인은 기존 CORE 조회를 사용하며 CORE와 교사 배정은 변경하지 않았다.

All 97 local tests and Chromium rehearsal passed. Simulated skewed JPEGs with fictional Korean text identified math in the first block and science in the fourth. A missing digit and a name typo both produced the expected candidate. Next, run the [offline rehearsal](operations.md#offline-scan-rehearsal--결재-없는-스캔-실험) using handwritten sheets. Windows drag-and-drop, the actual school scanner, live CORE accounts, teacher directory and phone notifications still need on-site checks. / 로컬 테스트 97개와 Chromium 시연을 통과했다. 가상 한글 이름을 넣고 기울인 JPEG에서 첫 칸 수학과 넷째 칸 과학을 구분했고 학번 한 자리 누락과 이름 한 글자 오류 모두 예상 후보가 나왔다. 다음은 손으로 쓴 두 양식의 오프라인 실험이다. Windows 끌어 놓기, 학교 스캐너, 실제 CORE 계정·교사 명단·휴대폰 알림은 현장 검증이 남았다.

## 2026-12-22 · CORE verification · CORE 연동 점검

[PR #8](https://github.com/Disciple-International-Christian-School/electronic-approval-system/pull/8) merged into `main` at `63f2a2c`. Branch `codex/core-intake-verification` keeps malformed CORE replies in the private retry flow and adds a read-only installation check. / PR #8의 3칸·4칸 양식 인식이 기본 브랜치에 병합됐다. 이번 브랜치에서는 CORE의 잘못된 응답을 받으면 스캔을 비공개 재확인 대기 상태로 두며 읽기 전용 설치 점검을 추가했다.

All 91 local tests passed, including Korean OCR and school-mode routing after a class change. Chromium passed at 390 and 1280 px with a simulated scanner. On isolated PostgreSQL 16 with fictional records and simulated sign-in, the lookup selected the current term and the mixed filing reached final approval. The metadata query passed a read-only transaction and detected seven misconfigurations. / 한글 OCR과 반 변경 후 교사 배정을 포함해 로컬 테스트 91개가 통과했다. 모의 스캐너를 사용해 Chromium 390·1280px 화면도 확인했다. 별도 PostgreSQL 16에서 가상 학생과 모의 로그인으로 현 학기 조회부터 혼합 양식의 최종 승인까지 확인했다. 읽기 전용 트랜잭션에서 점검 SQL을 실행했고 설정 오류 7가지를 구분했다.

Live school verification is pending. Start with the [CORE checks](operations.md#verify-core-access--core-접속-점검). Live login, the actual teacher directory, fourth-block handwriting on the school scanner and phone delivery remain unverified. / 학교 운영 DB는 접속 설정이 없어 확인하지 못했다. 다음은 [CORE 접속 점검](operations.md#verify-core-access--core-접속-점검)이다. 학교 계정 로그인, 실제 교사 배정표, 학교 스캐너의 네 번째 칸 손글씨 판독, 휴대폰 알림 수신은 현장에서 확인해야 한다.

## 2026-12-10 · Three- and four-block intake · 3칸·4칸 양식 접수

Branch `feature/three-four-subject-scans` adds the December 10 four-block master to printing and intake. Each page of a scan can use either master. The same review and teacher assignment rules apply to the fourth block. / 12월 10일 4칸 양식을 출력과 접수에 추가했다. 한 파일에 3칸·4칸 양식을 섞어도 쪽마다 구분하며 네 번째 칸도 같은 보정·교사 배정 절차를 따른다.

Local checks covered all 12 choices in a mixed PDF, correction of two marks in the fourth block of a skewed JPEG, personalized PDF submission, both CLI print options and the paired lobby download links at phone and desktop widths. Next, check a handwritten fourth-block sample on the school scanner. / 혼합 PDF의 12개 선택지, 기울어진 JPEG 네 번째 칸의 중복 표시 보정, 학번·이름이 인쇄된 PDF 접수, 명령줄 양식 출력, 휴대폰·데스크톱 너비의 로비 양식 링크를 검증했다. 다음 현장 점검은 학교 스캐너에서 네 번째 칸에 손글씨를 쓴 인쇄본을 접수하는 것이다.

## 2026-12-09 · Three-block scanner · 과목별 양식 스캔

[PR #6](https://github.com/Haeun-Jo-09/electronic-approval-system/pull/6) is on `main`. Branch `feature/subject-paper-scan` adds automatic intake for the December 9 A4 master. The earlier December 3 shared-description design is distinct. / PR #6 병합 후 새 브랜치에서 12월 9일 과목별 세 칸 양식을 스캔 접수에 연결했다. 12월 3일 공용 내용칸 양식과 구분한다.

Local checks passed for the 12 printed choices, multi-page routing, a skewed shaded JPEG, several empty or uncertain blocks, identity and signature checks, and preservation of the original scan. Next, print the master and submit a fictional two-subject sample on the school scanner to check pen contrast and cropping. / 12과목, 여러 장의 배정, 기울기와 음영이 있는 JPEG, 빈칸·중복·흐린 표시, 신원·서명 검사 및 원본 보존을 검증했다. 다음은 학교 스캐너에서 가상 두 과목 기안서로 펜 농도와 잘림을 확인하는 것이다.

## 2026-12-09 · PR #6 integration · PR #6 통합 기록

The integration branch `integration/school-approval` combines [PR #4](https://github.com/Haeun-Jo-09/electronic-approval-system/pull/4) (school workflow) and [PR #5](https://github.com/Haeun-Jo-09/electronic-approval-system/pull/5) (demo passwords), targeting `main`. PRs #2 and #3 previously landed on `lobby-scan`; PR #1 landed on `main`. / 통합 브랜치에서 학교 결재와 데모 비밀번호 변경을 함께 검토한다. 과목별 결재와 종이 양식 문서는 이전에 로비 스캔 브랜치에, 초기 순차 결재는 기본 브랜치에 반영됐다.

Verification on December 9 used a temporary database and fictional accounts. All 76 tests passed, including Korean OCR, migration of a pending filing, subject-edit denial, reapplication after a single subject refusal, reapproval, expiry and password rotation. The Chromium rehearsal passed at phone and desktop widths (390 and 1280 px), including an administrator changing the password under settings and signing back in. The bilingual document checker passed for nine files. / 12월 9일 임시 DB와 가상 계정으로 자동 테스트 76개를 통과했다. 한글 OCR, 결재 대기 건 이전, 과목 선생님의 수정 차단, 한 과목 거절 후 새 기안서 접수, 재결재, 만료, 비밀번호 변경을 확인했다. Chromium 390·1280px 시연에서 결재 흐름과 관리자 운영 설정의 비밀번호 변경 후 재로그인을 확인했다. 영문·국문 문서 9개 검사도 통과했다.

The signed-scan workflow now offers each subject teacher a whole-subject approval or rejection. The student can start a separate signed filing after a subject rejection. The December 3 paper form uses the same decision rule. It still needs a scanner layout profile and a school-device rehearsal. Live school Google accounts, CORE and phone delivery also need verification. / 과목 선생님은 과목 단위로 승인하거나 거절한다. 한 과목만 거절되어도 학생은 새 서명 기안서로 다시 신청할 수 있다. 12월 3일 종이 양식에도 같은 결재 기준을 적용한다. 이 양식의 스캔 판독 좌표와 실물 인식, 학교 실계정·CORE·휴대폰 수신은 현장 검증 항목이다.

## Current school approval release · 현행 학교 기안서 변경

| Field · 항목 | Checkpoint · 재개 지점 |
|---|---|
| Work · 작업 | School approval operations on `feature/school-approval-rules`, based on `lobby-scan` at `8539b58`. / `lobby-scan`의 `8539b58`을 기준으로 기안서 전산화 운영 기능을 구현했다. |
| Policy · 운영 기준 | See the [school approval rules · 현행 기안서 규칙](current-approval.md) for intake, locked decisions, reapproval, expiry, history and notifications. / 검증 대기·결재 확정·재결재·만료·조회·알림 기준을 정리했다. |
| Verification · 검증 | All 68 automated tests passed, including Korean OCR, old and new printed forms, concurrent decisions, reapproval, reports, push scheduling and backup restoration. Chromium passed at 390 px and 1280 px with a simulated lobby scanner. / 한글 OCR, 신·구 출력 양식, 동시 결재, 재결재, 통계, 알림 일정, 백업 복원을 포함한 자동 테스트 68개가 통과했다. 모의 로비 스캐너로 모바일·데스크톱 너비에서 Chromium 화면 검증을 마쳤다. |
| Windows demo · Windows 데모 | The local service started on Windows. The daily backup sync failure was reproduced with a write-access regression test and fixed. Verify a daily snapshot on Windows with the updated build during the next rehearsal. / Windows에서 로컬 서비스가 시작됐다. 일별 백업 동기화 오류는 쓰기 권한 회귀 테스트로 재현하고 수정했다. 다음 시연에서 수정본으로 Windows 백업 저장을 확인한다. |
| CORE connection · CORE 연결 | Use the [connection check](operations.md#verify-core-access--core-접속-점검) after the school provides its server configuration and provisions the lookup. Live school account sign-in and class verification remain pending. / 학교가 서버에 CORE 설정 및 단건 조회를 구성하면 [접속 점검](operations.md#verify-core-access--core-접속-점검)을 실행한다. 실제 학교 계정 로그인과 학급 대조는 아직 확인하지 않았다. |
| School setup · 학교 설정 | Configure CORE, authorized Gmail accounts, HTTPS, Web Push, private backup storage and class assignments. Rehearse a printed form on the school scanner and mobile delivery before rollout. / 운영 전 CORE·승인된 Gmail·HTTPS·푸시·비공개 백업 경로·학급별 담당자를 설정한다. 학교 스캐너로 인쇄 양식 판독과 실제 휴대폰 수신을 점검한다. [Operations · 운영 안내](operations.md) |

## Previous milestone · 이전 인수인계

| Field · 항목 | Checkpoint · 재개 지점 |
|---|---|
| Work · 작업 | `feature/subject-decisions`, based on the `lobby-scan` Windows scanner branch at `e4d1266`. / Windows 스캐너를 포함하는 `lobby-scan`의 `e4d1266`을 기준으로 과목별 결재를 구현했다. |
| Paper form · 종이 기안서 | `docs/school-paper-form` records the [student fields and 12 subject choices](decisions.md#d04-paper-form-fields--학교-종이-기안서-항목). To support this layout, map its signature, student fields and activity marks before testing a printed scan. / 이번 브랜치에 [학생 정보란과 과목·활동 12개](decisions.md#d04-paper-form-fields--학교-종이-기안서-항목)를 기록했다. 한글 양식을 자동 접수하려면 서명란·학생 정보란·활동별 표식 위치를 연결한 뒤 인쇄본을 스캔해 검증한다. |
| New forms · 신규 양식 | Signed paper intake with class-specific subject routing, decisions on individual subjects, locked scan marks and final use after the principal’s approval. / 학생리더 서명 양식 등록, 학년·반별 과목 선생님 자동 배정, 과목별 결재와 확정 취소선, 교장 최종 승인 후 사용. |
| Operating setup · 운영 준비 | Follow the [rehearsal and school configuration](operations.md). Set the real student/class and teacher assignments, fixed coordinator and principal. Check a printed sample using the school’s scanner and CORE roster before processing pupil documents. / [시연·설정 안내](operations.md)에 따라 실제 학년·반별 명부, 과목 선생님과 지정 담당·교장 계정을 설정한다. 학교 스캐너와 CORE에서 가상 학생용 인쇄 양식으로 확인한 뒤 실제 기안을 접수한다. |
| Verified locally · 로컬 검증 | On a fresh demo database, the documented JSON configured the roster and both form CLI commands generated PDFs. Submitting the fictional 2601 example routed math and English to the same teacher as separate decisions and science to another. The bilingual document check passed for eight files. / 새 시연 DB에서 문서 예제 JSON으로 배정표 설정 후 양식과 예시 스캔을 생성했다. 가상 학번 2601의 예시를 접수해 수학·영어는 동일 선생님에게 각각 배정되고 과학은 다른 선생님에게 배정됨을 확인했다. 이중 언어 문서 8개 검사를 통과했다. |
| Acceptance · 검증 결과 | Application commit `370c2cb` passed 41 automated tests including Korean OCR, roster mismatches, draft visibility, simultaneous decisions and final refusal. Chromium passed at 390 px and 1280 px through the lobby, review screens, scanner adapter and approved PDF, using fictional records and a simulated scanner. / 구현 커밋 `370c2cb`에서 한글 OCR·명단 불일치·임시 취소선 비공개·동시 결재·최종 거절 등 자동 테스트 41건을 통과했다. 가상 데이터와 모의 스캐너를 사용해 Chromium의 모바일·데스크톱 화면에서 로비, 단계별 결재, 스캔 접수, 최종 PDF를 검증했다. |
| Delivery · 전달 | [PR #2](https://github.com/Haeun-Jo-09/electronic-approval-system/pull/2) targets `lobby-scan`. GitHub Actions passed for code commit `814c80b`. School server deployment is pending. The source ZIP includes setup instructions. / [PR #2](https://github.com/Haeun-Jo-09/electronic-approval-system/pull/2)의 대상 브랜치는 `lobby-scan`이다. 구현 커밋 `814c80b`는 GitHub Actions 검증을 통과했다. 학교 서버 배포는 대기 중이며 소스 ZIP에 실행 안내가 있다. |
| Agreements · 합의 | The [workflow](workflow.md) and December 1 entries for D01–D04 in the [decision register](decisions.md) govern new submissions. Outstanding operational choices are lobby retention, notification delivery and exceptional delegation. / 신규 접수는 [결재 흐름](workflow.md)과 [결정 기록](decisions.md)의 12월 1일 D01~D04를 따른다. 로비 게시 기간, 알림 운영과 예외 대리 결재는 학교 운영 결정 사항이다. |

Earlier work includes [PR #1](https://github.com/Haeun-Jo-09/electronic-approval-system/pull/1) for the original sequential flow. The [changelog](../CHANGELOG.md) preserves those milestones and the Windows lobby scanner addition. / 기존 순차 결재는 [PR #1](https://github.com/Haeun-Jo-09/electronic-approval-system/pull/1)에서 확인할 수 있다. [변경 이력](../CHANGELOG.md)에 이전 단계와 Windows 로비 스캐너 도입 기록을 보존했다.
