# Initial plan · 초기 기획안

The team shared these planning notes on 2026-11-26. They describe the paper process and the team's first proposal. See the [workflow](workflow.md) for later agreements and the [decision register](decisions.md) for open questions. / 2026년 11월 26일 공유된 팀의 초기안이다. 종이 기안서 운영 당시의 문제와 처음 제안한 절차를 담았다. 이후 합의는 [운영 흐름](workflow.md), 미결 사항은 [결정 기록](decisions.md)에서 확인할 수 있다.

## Why computer-lab requests came first · 컴퓨터실 기안서에서 시작한 이유

| Observation · 현장 관찰 | Effect · 영향 |
|---|---|
| The principal gives final approval on many kinds of requests and is often away from the office. / 여러 종류의 기안서가 교장선생님의 최종 결재를 거치고, 교장실을 비우시는 일이 잦다. | Final approvals accumulate and students may need to visit again for a signature. / 최종 결재 업무가 집중되고 학생이 서명을 받으러 다시 찾아가야 할 수 있다. |
| Dormitory staff are away in the morning, and students queue for another teacher's signature. / 오전에는 사감선생님이 자리를 비우시고, 다른 담당 선생님에게도 서명을 받으려는 학생이 몰린다. | Each in-person signature can delay the next handoff. / 한 단계에서 서명을 기다리면 다음 담당자에게 전달하는 시점도 늦어진다. |
| Students carry paper forms between reviewers. / 학생이 결재자 사이에서 종이 기안서를 전달한다. | A form can arrive late or go missing. It is difficult to check who approved it or what changed. / 전달이 늦어지거나 분실될 수 있고, 누가 승인했는지와 어디가 수정됐는지 추적하기 어렵다. |

## Proposed workflow · 처음 제안한 결재 방식

The aim was to speed up computer-lab approvals and reduce the time staff spend handling paper. / 컴퓨터실 기안서의 결재 지연과 선생님들의 서명·전달 업무를 줄이는 것이 목표였다.

1. Scan the paper form. Route it to the appropriate reviewer’s phone. The plan mentions subject teachers, the staff member who signs these requests, and the principal. Confirm which steps each request requires under D02. / 종이 기안서를 스캔하고 해당 단계 결재자의 휴대폰으로 보낸다. 초기안에는 과목 담당 선생님, 기안서 서명을 담당하는 선생님, 교장선생님이 등장한다. 유형별 필수 단계와 순서는 D02에서 확인한다.
2. The reviewer chooses an action online. Approval sends the form to the next reviewer. For a correction, the reviewer edits the stored scan directly and forwards the corrected version. Rejection stops forwarding and records the decision. / 결재자는 온라인에서 승인·수정·거부(반려)를 선택한다. 승인하면 다음 결재자에게 전달한다. 수정할 때는 결재자가 시스템에 저장된 스캔본을 직접 고쳐 다음 결재자에게 넘긴다. 반려하면 전달을 멈추고 결과를 기록한다.
3. Store approvals, edits and rejections in the database and link the request to the student's DICS Core student number. / 승인·수정·반려 이력을 DB에 저장하고 기안 건을 DICS Core 학번과 연결한다.

## How students learn the outcome · 학생에게 결과를 알리는 방법

The team considered printing notices for a bulletin board. A decision made just after printing would be missing until the next print run. The alternative proposed here was a lobby screen like a hospital queue display. Later discussions selected the lobby desktop and five public status labels. The public identifier and access to private details remain open under D01. / 게시판 출력 공고는 인쇄 직후에 난 결재 결과를 다음 출력까지 반영하기 어렵다. 그래서 병원 대기 현황판처럼 로비 스크린을 두자는 아이디어가 나왔다. 이후 논의에서 로비 데스크톱과 다섯 상태명을 채택했다. 공개 목록의 식별 방식과 비공개 상세 열람 방법은 D01에서 정한다.

## Two kinds of correction · 두 가지 수정 흐름

In this initial plan, the reviewer makes the edit and sends the corrected scan onward. Later discussions added a different case: the reviewer sends a reason and the student submits a revised file. D03 asks when each path is allowed, who acts next and which previous approvals carry over. / 초기안에서는 결재자가 직접 수정하고 수정본을 다음 결재자에게 보낸다. 이후 논의에서는 결재자가 사유를 전달하고 학생이 수정본을 다시 제출하는 경우가 추가됐다. 어떤 경우에 각 경로를 허용할지, 누가 이어받을지, 기존 승인을 어디까지 인정할지는 D03의 결정 사항이다.
