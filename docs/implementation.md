# Executable workflow · 구현 기준

2026-11-30. The latest requirements define D01 and the D05 threshold. The other defaults below are implementation choices for review. / 최신 요청으로 D01과 D05의 기준 시간을 정했다. 아래 나머지 기본값은 학교 검토용 구현 결정이다.

| Trigger · 계기 | Transaction and next actor · DB 처리와 다음 담당자 |
|---|---|
| Staff upload · 관리자 접수 | Generate a random receipt and normalize the visible pages to a PDF. Match the first page's labeled student number, name and form type to the local Core roster and route. An uncertain match stays submitted for manual confirmation. / 임의 접수번호를 발급하고 보이는 페이지를 PDF로 정규화한다. 첫 페이지의 학번·이름·문서명이 등록 명부·유형과 모두 일치할 때만 자동 배정한다. 불확실하면 제출 완료에서 관리자가 확인한다. |
| Route · 배정 | Snapshot the ordered staff IDs and assign the first step. Later route changes apply to new cases. / 결재자 순서를 복사하고 첫 담당자에게 배정한다. 결재선 설정 변경은 이후 접수 건에 적용한다. |
| Approve · 승인 | Verify the actor, state, version and step in one write transaction. Advance one step or archive the exact final PDF. / 한 트랜잭션 안에서 처리자·상태·버전·단계를 대조하고 한 단계 전달하거나 해당 PDF를 최종 보관한다. |
| Request changes or reject · 수정 요청·반려 | Require a private reason and stop assignments. The owner can see the reason after Core verification. / 사유를 필수 기록하고 다음 전달을 중지한다. 학생은 본인 인증 후 사유를 확인한다. |
| Revise · 수정 | Students may correct a returned/rejected form. The active reviewer may correct during review. A version change always restarts at step one under the same receipt, including reapplication after rejection. No approval carries forward. / 학생은 수정 요청·반려된 문서를, 현재 결재자는 대기 중인 문서를 수정할 수 있다. 반려 후 재신청까지 같은 접수번호에서 새 버전을 만들고 첫 단계부터 재결재한다. 이전 승인은 이력으로 남는다. |
| Store · 저장 | Keep a single current PDF per case. Each event retains the version, SHA-256, step, assigned and actual actor, time, decision and reason. Superseded files cannot be downloaded. / 기안별 최신 PDF 한 개를 저장한다. 버전·해시·단계·지정자·실제 처리자·시각·결과·사유는 이력에 남기고, 이전 파일은 내려받을 수 없다. |
| Notify · 알림 | Queue assignment in the transition transaction. At two elapsed hours queue one reminder per version and step. Check current ownership again before delivery. / 단계 전환과 함께 배정 알림을 등록하고 실제 경과 2시간에 단계·버전별 한 번 독촉한다. 발송 직전 현재 배정을 대조한다. |
| Display · 열람 | The board shows the latest 100 receipt/status pairs. Private lookup retrieves all of the owner's cases. Staff may search their authorized records, including final copies. / 공개판은 최근 100건의 접수번호·상태를 보여 준다. 학생은 본인의 전체 기안을, 교직원은 권한이 있는 기안과 승인 보관본을 검색한다. |

D02 uses administrator-defined routes. D03 restarts all steps as the conservative default. D04 uses labeled fields or administrator confirmation. D05 uses elapsed time and email for phone delivery. D06 delegation is deferred until designation authority and duration are agreed. / D02는 관리자 지정 결재선, D03은 전 단계 재결재, D04는 표시된 항목 매칭 또는 관리자 확인, D05는 경과시간과 휴대폰 수신 가능한 이메일을 기본으로 한다. D06 대리 결재는 지정 권한과 기간을 확정한 뒤 적용한다.
