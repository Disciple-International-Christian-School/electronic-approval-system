# Project changelog · 프로젝트 변경 이력

Append milestones in chronological order. Include the date, outcome and verification or pending decision. Git records the exact changes. The [handoff](docs/handoff.md) records where work resumes. / 작업을 시간순으로 추가한다. 날짜·결과·검증 또는 미결 결정을 적는다. 정확한 변경 내용은 Git에서, 현재 재개 지점은 인수인계에서 확인한다.

## 2026-11-26

- **Repository initialized · 저장소 초기화** — Established the computer-lab approval project scope on `main`. / `main`에 컴퓨터실 기안서 전산화 프로젝트의 범위를 기록했다.
- **School workflow documented · 학교 운영 흐름 정리** — Recorded five student-facing states, scan intake, review, revisions, rejection, reminders and archiving. Captured six school decisions, starting with private detail access at the lobby. / 학생용 다섯 상태와 스캔 접수·결재·수정·반려·지연 알림·보관 흐름을 정리했다. 로비 상세 열람을 첫 번째로 학교가 정할 여섯 질문을 기록했다.
- **Cross-device handoff established · 기기 간 인수인계 구성** — Added a start page, agent instructions, the current checkpoint and a repeatable document check. D01 is the next decision. / 시작 안내·에이전트 작업 규칙·현재 재개 지점·반복 가능한 문서 검사를 추가했다. 다음 결정은 D01이다.
- **Initial plan recorded · 초기 기획안 반영** — Linked the original proposal to D01–D03 and documented reviewer edits alongside student resubmission. / 초기안을 D01~D03에 연결하고 결재자 직접 수정과 학생 재제출을 각각 기록했다.
- **Logic review · 로직 검증** — Traced nine design cases and compared 27 approval-record combinations for two versions. Documented open questions on private access and approval carryover. / 설계 사례 9건과 두 버전의 승인 기록 27개 조합을 대조하고 비공개 열람과 기존 승인 승계 문제를 기록했다.

## 2026-11-30

- Implemented transactional intake, version-bound sequential approval, revision history and single-file storage. / 트랜잭션 기반 접수, 버전별 순차 결재, 수정 이력과 최신 파일 보관을 구현했다.
- Connected the administrator desk, public board, student lookup, staff inbox, PDF editor and delivery worker. / 관리자 접수대, 로비 공개판, 학생 본인 조회, 교직원 결재함, PDF 수정과 알림 작업자를 연결했다.
- Verified retry-safe intake, immutable history, duplicate decision handling and role access with automated tests. Verified a two-page correction, kiosk logout, reapproval and archive download in desktop/mobile-width Chromium. / 접수 재시도·이력 보존·중복 결재·권한을 자동 검사했다. 데스크톱·모바일 폭 Chromium에서 2쪽 수정, 로비 로그아웃, 재결재와 최종본 다운로드를 검증했다.
