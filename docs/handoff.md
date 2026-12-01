# Current handoff · 현재 인수인계

| Field · 항목 | Checkpoint · 재개 지점 |
|---|---|
| Date and branch · 날짜·브랜치 | 2026-11-30 · `feature/approval-workflow` based on upstream `2e07824`. / 원본의 문서 이력을 유지한 기능 브랜치. |
| Completed · 구현 범위 | SQLite workflow, scan matching, CORE identity adapter, all three role screens and the public board, editable scans, archive and delivery worker. / DB 결재 로직·스캔 매칭·CORE 어댑터·역할별 화면·공개 현황판·문서 수정·보관·알림 작업자. |
| Verification · 검증 | 20 domain/HTTP/OCR tests passed, including Korean raster OCR, concurrent decisions, retry timing, role and UUID isolation, and backup integrity. Chromium passed the phone-width and desktop journey with private correction, idle return, reapproval and final PDF. / 도메인·HTTP·OCR 20건 통과. 한글 이미지 판독, 동시 승인, 알림 시각, 권한·학번 변경·백업을 확인했다. 모바일 폭과 데스크톱 브라우저에서 수정·시간 만료·재승인·최종 PDF를 확인했다. |
| Repository handoff · 저장소 인계 | Target is Haeun-Jo-09/electronic-approval-system. Use a writable fork and open a PR from this branch; check the actual GitHub branch and PR before claiming publication. / 원본에 쓰기 권한이 없으면 포크에서 이 브랜치로 PR을 연다. 원격 브랜치와 PR을 확인해야 게시가 완료된다. |
| First operating action · 운영 확인 | Run the [isolated demo](operations.md) with school staff; agree D02 routes and D03 restart policy, then test live CORE, roster RPC and mobile mail in an authorized school environment. / 격리된 시연에서 담당자와 결재선·재승인 정책을 확정하고 학교 환경에서 CORE·단건 조회·휴대폰 메일 수신을 확인한다. |
| Open decisions · 미결 | D01 display period, D02–D06 school-specific choices and notification channel. / 로비 게시 기간과 D02~D06의 학교 운영값, 알림 채널은 [결정 기록](decisions.md)에 정리했다. |

## New session prompt · 새 세션에서 쓸 문장

> Read AGENTS.md and docs/handoff.md on the latest shared branch. Summarize the latest completed milestone and continue with the first open action. / 최신 공유 브랜치의 AGENTS.md와 docs/handoff.md를 읽고, 마지막 완료 지점을 요약한 뒤 첫 미결 작업부터 이어가 줘.
