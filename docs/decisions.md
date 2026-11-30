# Decision register · 결정 기록

## Agreed direction · 합의된 방향

The lobby desktop is the student's real-time progress channel. A printed bulletin can become stale between print runs. Display the five agreed statuses and keep revision details off the shared list. Approvers may review remotely. Delay reminders go to the approver responsible for the waiting step. / 학생의 실시간 진행 확인 창구는 로비 데스크톱이다. 인쇄 게시물은 다음 출력 전에 상태가 바뀔 수 있다. 합의한 다섯 상태를 표시하되 수정 상세는 공개 목록에서 숨긴다. 결재자는 원격으로 처리할 수 있고 지연 알림은 대기 중인 단계의 결재자에게 보낸다.

## Questions for the school · 학교와 정할 질문

| ID | Decision needed · 결정할 내용 | Options or example · 후보 또는 예시 |
|---|---|---|
| D01 | What lets a student recognize their row privately? How do they open the reason and file, then end the session? / 학생이 공개 목록에서 자기 건을 어떻게 찾고, 사유와 파일을 열람한 뒤 화면을 닫을까? | Proposed public label: a receipt code and status. Team ideas for details: staff-assisted unlock or a DICS Core student-number lookup. A number identifies a record. Decide how to verify the person before displaying details. Return to the public list after use. / 공개 표시는 접수번호와 상태를 제안한다. 상세 확인은 직원이 잠금을 풀어 주는 방식과 DICS Core 학번 조회 방식이 논의됐다. 학번으로 건을 찾은 뒤 실제 열람자를 확인할 방법을 정해야 한다. 사용 후 공개 목록으로 복귀한다. |
| D02 | Who receives each kind of computer-lab request, in which order, and who gives final approval? / 컴퓨터실 기안 유형별로 누가 어떤 순서로 결재하고 최종 승인하는가? | Walk through an ordinary form with the school, including any required principal step. / 일반 기안 한 건을 예로 들어 교장선생님 결재가 필요한 단계까지 확인한다. |
| D03 | Who may edit a pending form, who receives a revision notice, and who acts after resubmission? / 진행 중인 기안의 수정 권한, 수정 알림 수신자, 재제출 후 처리자는 누구인가? | The notes mention student resubmission, an approver forwarding a corrected version or rejecting it, and notifying the next approver. Decide whether the original reviewer must recheck, whether the next reviewer gets notice only, and which earlier approvals still apply. / 학생의 재제출, 결재자가 수정된 문서를 다음 단계로 넘기거나 반려하는 경우, 다음 결재자에게 사유를 전달하는 경우가 논의됐다. 기존 담당자의 재확인 여부, 다음 담당자가 알림만 받을지, 앞선 승인의 유효 범위를 정한다. |
| D04 | How is a scan matched before it reaches a reviewer? / 결재 전 스캔본을 어떻게 매칭하는가? | Confirm the form's student-number field, available DICS Core lookup, and who resolves duplicate names, illegible text or a name/number mismatch. Proposed fallback: staff confirm the match before routing. / 양식의 학번 칸, DICS Core 조회 방법, 동명이인·판독 실패·이름과 학번 불일치 처리자를 정한다. 불확실하면 담당자 확인 후 전달하는 안이 있다. |
| D05 | When and how is the current approver reminded? / 현재 결재자에게 언제 어떤 채널로 알릴까? | Define the threshold, school hours, repeat interval and channel. Use a waiting principal step as the first example. / 교장선생님 결재 대기 건을 예로 기준 시간·학교 운영 시간·재알림 간격·채널을 정한다. |
| D06 | When may the school authorize exceptional delegation? / 어떤 예외 상황에서 대리 결재를 허용할까? | Discuss prolonged medical leave, designation authority and duration. If enabled, retain both the assigned and acting approvers. / 장기 치료 시 지정 권한과 적용 기간을 논의한다. 적용 시 원래 결재자와 실제 대리 처리자를 함께 기록한다. |

The [initial plan](initial-plan.md) gives D02 its example reviewers and D03 its direct-edit path. / [초기안](initial-plan.md)에서 D02의 결재자 예시와 D03의 결재자 직접 수정 경로를 확인할 수 있다.

The [logic review](logic-review.md) traces D01 and D03 using a lobby lookup and a form revised after the first approval. / [로직 검증](logic-review.md)에서 로비 조회와 1차 결재 뒤 수정된 기안으로 D01·D03을 검토했다.

## Recording an outcome · 결정 반영 방법

Keep the ID. Add the date, agreed rule and its reason under that ID, then update the workflow and handoff. If an agreement changes, retain the earlier dated outcome and link the replacement. / ID를 유지하고 결정일·합의한 규칙·이유를 해당 항목에 남긴 뒤 운영 문서와 인수인계를 갱신한다. 합의가 바뀌면 이전 결정 기록을 보존하고 새 결정으로 연결한다.

## 2026-11-30 implementation decisions · 구현 결정

D01 uses receipt/status publicly and Core student number + PIN privately. D05 starts a two-hour clock at every assignment. See the [executable workflow](implementation.md) for the D02–D06 implementation defaults and deferred delegation. / D01은 공개 접수번호·상태와 비공개 Core 학번·PIN을 사용한다. D05는 단계 배정 때마다 2시간을 계산한다. D02~D06 기본값과 대리 결재 보류 사항은 [구현 기준](implementation.md)에 정리했다.
