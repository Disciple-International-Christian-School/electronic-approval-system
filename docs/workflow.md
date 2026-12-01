# Approval workflow · 기안서 결재 흐름

## Scope · 범위

The first use case is computer-lab approval. Today a student may carry a paper form between offices, wait for a signature, and make another trip just to learn the outcome. A physical handoff can be delayed or lost. The first release should let the designated approver act from a phone or PC, route the scan automatically, and give students timely progress at the lobby desktop.

첫 적용 대상은 컴퓨터실 사용 기안서다. 지금은 학생이 종이를 들고 교무실 사이를 오가고, 서명을 기다린 뒤 결과를 확인하러 다시 가야 할 수 있다. 전달이 늦어지거나 종이가 분실될 수도 있다. 지정된 선생님이 휴대폰이나 PC에서 결재하고 시스템이 스캔본을 자동 전달하며 학생은 로비에서 진행 상황을 확인하는 것이 목표다.

## From scan to archive · 접수부터 보관까지

| Step · 단계 | School workflow · 학교 운영 흐름 |
|---|---|
| Intake · 접수 | The student scans a page, previews it and selects rescan or submit. Register the confirmed page. Recognize the name on the form and link the requester to a DICS Core student number before routing. The team proposed adding a student-number field to the paper form. / 학생이 직접 스캔하고 미리보기에서 재스캔 또는 제출을 선택한다. 제출을 확정한 스캔본을 등록한다. 기안서의 이름을 인식해 DICS Core 학번과 기안자를 연결한 뒤 결재를 시작한다. 종이 양식에 학번 칸을 추가하자는 제안이 있다. |
| Review · 결재 | Deliver the current version to the designated approver for this step. They can approve, request changes or reject from a phone or PC. / 해당 단계 담당자에게 현재 버전을 전달한다. 담당자는 휴대폰이나 PC에서 승인·수정 요청·반려 중 하나를 선택한다. |
| Approve · 승인 | Record the decision and forward to the next approver automatically. Approval at the last step completes the request. The exact route is a school decision. / 처리 결과를 기록하고 다음 결재자에게 자동 전달한다. 마지막 단계에서 승인하면 결재가 완료된다. 실제 결재 순서는 학교가 정해야 한다. |
| Request changes · 수정 요청 | The approver records a reason. The student receives the request and relevant file privately, reviews the reason and resubmits under the same request. Keep the original and revised versions and their decisions linked. Who reviews the revision next is open. / 결재자가 수정 사유를 작성한다. 학생은 요청과 해당 파일을 비공개로 확인한 뒤 같은 기안 건에 수정본을 제출한다. 원본·수정본과 각 결재 이력을 연결한다. 수정본을 다음에 누가 심사할지는 미정이다. |
| Reviewer correction (proposed) · 결재자 직접 수정(제안) | In the [initial plan](initial-plan.md), the current reviewer edits the stored scan and forwards the revised version to the next reviewer. D03 will define when this is allowed. / [초기안](initial-plan.md)에서는 현재 결재자가 저장된 스캔본을 직접 고쳐 다음 결재자에게 넘긴다. 허용 범위는 D03에서 결정한다. |
| Reject · 반려 | Record the reason and end routing for this request. / 반려 사유를 기록하고 해당 기안의 다음 단계 전달을 종료한다. |
| Archive · 보관 | Keep the final approved file with the approval record. Authorized staff can search, view, download or print it when needed. / 최종 승인 파일과 결재 기록을 함께 보관한다. 권한 있는 교직원은 필요할 때 검색·열람·다운로드·출력할 수 있다. |

## Student-facing states · 학생에게 보이는 상태

| Display state · 표시 상태 | When it appears · 표시 시점 |
|---|---|
| Submitted · 제출 완료 | The scan has been registered. / 기안서가 시스템에 등록됐다. |
| Awaiting approval · 승인 대기 | The current approver has a step to process. It can stay in this state as responsibility passes between steps. / 현재 담당자의 결재를 기다린다. 다음 결재자에게 넘어가도 이 상태일 수 있다. |
| Changes requested · 수정 요청 | The reviewer has requested a correction. The lobby shows the status. The reason and file belong in the private view. / 담당자가 수정을 요청했다. 로비에는 상태를 표시하고 사유와 파일은 비공개 상세 화면에서 확인한다. |
| Approved · 승인 완료 | Every required step is approved. / 필요한 결재 단계가 모두 승인됐다. |
| Rejected · 반려 | An approver has rejected the request. / 결재자가 해당 기안을 반려했다. |

## Staff responsibilities and history · 담당자와 처리 기록

- Remind the **current approver** when their step is overdue. For a request waiting for the principal, the principal receives the reminder. Staff should be able to find outstanding and long-waiting cases. / 일정 시간 처리가 없으면 **현재 결재자**에게 알린다. 교장선생님 결재를 기다리는 건이면 교장선생님이 알림을 받는다. 담당자는 미처리·장기 대기 건을 찾을 수 있어야 한다.
- An approver away from their office can act on their phone. Exceptional, genuinely prolonged incapacity may justify a substitute under school rules. / 자리를 비워도 휴대폰으로 결재할 수 있다. 장기 치료처럼 실제로 처리하기 어려운 예외 상황에서는 학교 규정에 따른 대리 결재를 검토한다.
- Record the request, version, step, assigned approver, actual actor, timestamp, outcome and reason for each revision or rejection. Preserve earlier decisions when a new version arrives. These records support tracing errors and reconstructing who reviewed which file. / 기안 건·버전·단계·지정 담당자·실제 처리자·처리 시각·결과와 수정 또는 반려 사유를 기록한다. 새 버전 제출 후에도 기존 이력을 보존해 누가 어느 파일을 심사했는지와 오류 발생 지점을 확인할 수 있게 한다.

## Prototype walkthrough · 프로토타입 확인 시나리오

1. Submit a fictional form. After identity matching, the first reviewer sees it. The student sees submission progress at the lobby. / 가상 기안서를 접수한다. 신원 매칭 후 첫 결재자가 문서를 받고 학생은 로비에서 진행 상황을 확인한다.
2. Request a correction. A passerby can see the status. Only the authorized student or staff can open the reason and file. Attach a revision and check that the original decision remains available to authorized staff. / 수정을 요청한다. 지나가는 사람은 상태를 볼 수 있고 권한 있는 학생이나 교직원만 사유와 파일을 열 수 있다. 수정본 제출 후에도 담당자가 원래 처리 기록을 확인할 수 있어야 한다.
3. On separate fictional cases, exercise intermediate approval, final approval and rejection. Verify the next reviewer, final archive and stopped routing respectively. / 서로 다른 가상 기안으로 중간 승인·최종 승인·반려를 확인한다. 각각 다음 결재자에게 전달됐는지, 최종본이 보관됐는지, 전달이 종료됐는지 확인한다.

## Implemented transitions · 구현된 상태 전환

| Starting state · 시작 | Action and result · 동작과 결과 |
|---|---|
| New · 신규 | Store the receipt, current PDF and first revision. Route on a unique match, otherwise keep Submitted in the admin queue. / 접수번호·PDF·개정 1을 저장한다. 매칭 확정 시 승인 대기, 미확정 시 제출 완료로 관리자 확인함에 둔다. |
| Awaiting approval · 승인 대기 | Current approver or authorized deputy approves into the next step or Approved; a reasoned request changes to Changes requested or Rejected. / 현재 담당자 또는 유효한 대리자가 승인하면 다음 단계 또는 승인 완료로 전환한다. 사유와 함께 수정 요청·반려가 가능하다. |
| Changes requested or Rejected · 수정 요청·반려 | Authenticated owner revises the file. Store latest bytes and historical hashes, increment revision, restart the frozen route. / 본인 인증 학생이 수정본을 제출하면 최신 파일·이전 개정 해시를 보존하고 최초 결재선의 첫 단계로 되돌린다. |
| Approved · 승인 완료 | Student views the final scan. Authorized staff download or print the PDF with a decision record. / 학생은 최종 스캔을 조회하며, 권한 있는 교직원은 결재 기록을 첨부한 PDF를 내려받거나 출력한다. |

An unrelated reviewer cannot read the document by its URL. Staff who previously acted on the case can reopen the approved archive; step-specific notifications stop once their stage closes. / 담당 권한이 없는 사용자는 주소를 알아도 문서를 열 수 없다. 승인에 참여한 교직원은 최종 보관본을 다시 볼 수 있고, 이전 단계가 닫히면 해당 단계의 미발송 알림은 취소한다.

## Intake exceptions · 접수 예외 처리

- If the upload response is lost, retrying the same selection returns the first receipt, even after a revision. Selecting another file starts a new request. Reusing the old request ID with a different document title or scan returns a conflict. / 접수 응답을 받지 못했을 때 같은 파일 선택으로 재시도하면 개정 후에도 최초 접수번호를 돌려준다. 파일을 새로 선택하면 별도로 접수한다. 이전 요청 식별값으로 제목이나 스캔 내용이 다른 문서를 보내면 오류를 표시한다.
- For a signed-in student's unclassified form, the administrator checks the original against the student's number and selects the route. The document keeps the CORE identity verified at submission, including during a roster lookup outage. / 본인 인증 학생의 미분류 건은 관리자가 원본과 학생 학번을 대조하고 결재선을 선택한다. 명부 조회가 일시 중단되어도 접수 시 인증한 CORE 학생 식별자로 전달한다.
- For a document filed by the office, the administrator must resolve the student against CORE. If lookup is unavailable, the document stays in the office queue. Previously unowned scans stay private until matched. / 교직원이 대신 접수한 문서는 관리자가 CORE에서 학생을 확인한다. 조회할 수 없으면 관리자 확인함에 보류하고 소유자가 확인될 때까지 학생에게 공개하지 않는다.
