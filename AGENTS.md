# Working in this repository · 저장소 작업 규칙

This repository belongs to the electronic-approval-system project. Keep the team's decisions, work history and resumption point here so a new collaborator can continue from a fresh checkout. / 이 저장소는 electronic-approval-system 프로젝트에 속한다. 새 기기에서 시작하는 협업자도 이어갈 수 있게 팀의 결정·변경 이력·재개 지점을 이곳에 남긴다.

## Start a session · 세션 시작

1. Open [README](README.md) and the [current handoff](docs/handoff.md). Check the active branch, working tree and recent commits. On an existing checkout, fetch updates and reconcile existing work before switching branches. / README와 현재 인수인계를 읽는다. 브랜치·작업 트리·최근 커밋을 확인한다. 기존 작업본은 원격 변경을 가져와 작업 중인 내용과 대조한 뒤 브랜치를 전환한다.
2. Read the linked workflow and decision IDs for the task. Follow the most recent dated agreement. Ask the school when a decision requires school authority. / 작업 관련 흐름과 결정 ID를 읽는다. 가장 최근에 합의한 결정을 따르고 학교가 정해야 하는 문제는 확인을 받는다.
3. Use fictional examples for scans, students, document numbers and reasons in this public repository. / 공개 저장소의 기안서, 학생, 문서번호, 사유 예시는 가상 데이터로 작성한다.

## Finish a meaningful unit · 의미 단위로 마무리

- Pair English and Korean in every Markdown document, including new sections and changelog entries. Keep status labels and decision IDs consistent. / 모든 마크다운 문서의 새 절과 변경 이력에 영문·국문을 함께 작성한다. 상태명과 결정 ID를 통일한다.
- Update the affected specification and decision register when behavior or a school agreement changes. Append a dated entry to [CHANGELOG](CHANGELOG.md) for each meaningful milestone. Preserve previous entries. / 동작이나 학교 합의가 바뀌면 관련 명세와 결정 기록을 고친다. 의미 있는 변경마다 날짜와 함께 CHANGELOG 끝에 추가하고 이전 기록을 보존한다.
- Refresh [handoff](docs/handoff.md) with the current branch or PR, completed work, what was actually checked, open decisions and the next concrete action. Record interrupted work on a shared branch and point to its commit or PR when possible. / 인수인계에 현재 브랜치나 PR, 완료 범위, 실제 검증, 열린 결정, 다음 행동을 갱신한다. 중단한 작업은 가능하면 공유 브랜치에 남기고 커밋이나 PR을 연결한다.
- Keep related changes together. Separate independently reviewable milestones into separate commits. Verify the published branch before reporting handoff complete. / 연관 변경을 묶고 독립적으로 검토할 수 있는 작업은 커밋으로 나눈다. 인수인계 완료를 알리기 전에 원격 브랜치에 반영됐는지 확인한다.
- Open a pull request whenever you publish changes. If the branch already has an open pull request for that work, update it. / 변경 사항을 게시할 때마다 PR을 연다. 해당 브랜치에 같은 작업의 PR이 이미 열려 있으면 그 PR을 갱신한다.

## Documentation checks · 문서 검증

Run the following from the checkout. The Python 3 check resolves relative document links and checks the presence of both languages in each tracked Markdown file. Review translation accuracy and workflow decisions by reading both versions. / 저장소 루트에서 아래 명령을 실행한다. Python 3 검사는 추적 중인 각 마크다운 문서에서 상대 문서 링크와 두 언어의 존재를 확인한다. 번역 대응과 운영 결정은 두 언어를 직접 대조한다.

```sh
python3 scripts/check_docs.py
git diff --check
git diff --cached --check
```
