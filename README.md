# Electronic Approval System · 기안서 전산화

Scan computer-lab requests, route them through staff approvals, and check status at the lobby. The current app has an administrator desk, student number/PIN lookup, a mobile approval inbox, and a versioned SQLite audit history. / 컴퓨터실 기안서를 스캔해 순서대로 결재하고 로비에서 진행 상태를 확인한다. 관리자 접수대, 학생 학번·PIN 조회, 모바일 결재함과 SQLite 버전 이력을 구현했다.

**Run the demo · 데모 실행** — [Setup and sample accounts · 실행 방법과 가상 계정](docs/operations.md) · [Current decision workflow · 현행 결재 흐름](docs/implementation.md)

## Start here · 여기서 시작

| Purpose · 목적 | Open · 문서 |
|---|---|
| Resume from any device or agent · 어느 기기·에이전트에서든 이어가기 | [Current handoff · 현재 인수인계](docs/handoff.md) |
| Follow the repository working agreement · 저장소 협업 규칙 확인 | [AGENTS.md](AGENTS.md) |
| Read the team’s original proposal · 팀 초기안 확인 | [Initial plan · 초기 기획안](docs/initial-plan.md) |
| Understand the five states and approval process · 다섯 상태와 결재 흐름 이해 | [Workflow · 운영 흐름](docs/workflow.md) |
| Review the two plans against concrete cases · 두 기획안의 사례별 검증 | [Logic review · 로직 검증](docs/logic-review.md) |
| See what the school still needs to decide · 학교와 결정할 항목 확인 | [Decision register · 결정 기록](docs/decisions.md) |
| Trace completed milestones · 완료된 작업 추적 | [Changelog · 변경 이력](CHANGELOG.md) |

On a new device, clone the repository and open the handoff. In a GitHub-connected chat, open the same branch and read the handoff directly. / 새 기기에서는 저장소를 복제한 뒤 인수인계를 연다. GitHub에 연결된 채팅에서는 같은 브랜치의 인수인계를 바로 읽으면 된다.

```sh
git clone https://github.com/Haeun-Jo-09/electronic-approval-system.git
cd electronic-approval-system
git log -5 --oneline
```
