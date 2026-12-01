# Electronic Approval System · 기안서 전산화

DICS students submit scanned computer-lab requests. Staff review them on a phone or PC, and students check progress at the lobby desktop. This repository starts with the school workflow and the decisions needed for a first prototype.

DICS 학생의 컴퓨터실 사용 기안서를 스캔해 접수하고, 선생님은 휴대폰이나 PC에서 결재하며, 학생은 로비 데스크톱에서 진행 상황을 확인하는 프로젝트다. 첫 프로토타입의 기준이 될 운영 흐름과 결정 사항을 이곳에서 관리한다.

## Start here · 여기서 시작

| Purpose · 목적 | Open · 문서 |
|---|---|
| Resume from any device or agent · 어느 기기·에이전트에서든 이어가기 | [Current handoff · 현재 인수인계](docs/handoff.md) |
| Follow the repository working agreement · 저장소 협업 규칙 확인 | [AGENTS.md](AGENTS.md) |
| Read the team’s original proposal · 팀 초기안 확인 | [Initial plan · 초기 기획안](docs/initial-plan.md) |
| Understand the five states and approval process · 다섯 상태와 결재 흐름 이해 | [Workflow · 운영 흐름](docs/workflow.md) |
| See what the school still needs to decide · 학교와 결정할 항목 확인 | [Decision register · 결정 기록](docs/decisions.md) |
| Trace completed milestones · 완료된 작업 추적 | [Changelog · 변경 이력](CHANGELOG.md) |

On a new device, clone the repository and open the handoff. In a GitHub-connected chat, open the same branch and read the handoff directly. / 새 기기에서는 저장소를 복제한 뒤 인수인계를 연다. GitHub에 연결된 채팅에서는 같은 브랜치의 인수인계를 바로 읽으면 된다.

```sh
git clone https://github.com/Haeun-Jo-09/electronic-approval-system.git
cd electronic-approval-system
git log -5 --oneline
```

## Run the application · 앱 실행

The working application includes the public lobby board, private student review and resubmission, staff approval and administration. Start with the isolated demo and follow the acceptance checks in [Operations](docs/operations.md). / 공개 로비 현황판, 학생 본인 조회·재제출, 교직원 결재, 관리 화면을 구현했다. [실행과 운영](docs/operations.md)의 분리된 시연 환경과 검증 명령으로 시작한다.
