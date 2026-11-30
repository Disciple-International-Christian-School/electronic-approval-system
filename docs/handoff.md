# Current handoff · 현재 인수인계

**2026-11-30 · `feat/approval-workflow`.** The role-based application is implemented and locally verified. See the [workflow](implementation.md) and [setup and walkthrough](operations.md). / 역할별 앱을 구현하고 로컬에서 검증했다. [결재 흐름](implementation.md)과 [실행·체험 절차](operations.md)를 참고한다.

| Area · 항목 | Current outcome · 결과 |
|---|---|
| DB and roles · DB·역할 | SQLite serializes decisions, retains one current file and appends versioned history. Admin intake, public lobby, authenticated student review and mobile staff actions are connected. / DB에서 중복 결정을 막고 현재 파일과 버전별 이력을 연결한다. 관리자 접수, 공개 로비, 학생 본인 조회와 모바일 결재를 연결했다. |
| Checks · 검증 | Automated tests exercise state transitions, simultaneous decisions, visibility, retries, reminder timing and archive integrity. A Chromium walkthrough covered a two-page correction, both approvals and final file download. A synthetic printed Korean scan was read by Korean/English Tesseract. / 자동 검사로 상태 전이·동시 결재·열람 권한·재시도·독촉 시간·최종본을 확인했다. Chromium에서 2쪽 문서 수정·두 단계 결재·최종본 다운로드를 확인했다. 가상 한글 인쇄 스캔으로 한영 OCR을 시험했다. |
| School acceptance · 학교 확인 | Supply Core mapping, HTTPS origin, actual routes and SMTP. Test staff and student identities, a phone receiving mail, and representative paper scans. Confirm restart-at-step-one policy and backup retention. / 학교 Core 계정 매핑, HTTPS 주소, 실제 결재선과 SMTP를 설정한다. 학생·교직원 인증, 휴대폰 메일 수신, 실제 양식을 점검하고 전 단계 재결재와 백업 보관 기간을 확정한다. |
| Deferred · 보류 | D06 exceptional delegation needs school-defined appointing authority, duration and scope. / D06 대리 결재는 학교의 지정 권한·기간·범위 결정 후 적용한다. |
