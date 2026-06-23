# lore — 내 브랜드의 정직한 코드베이스 메모리 MCP

## 무엇 / 왜
- codebase-memory 계열을 **내 것(`lore`)으로 클린 리빌드.** DeusData 클론 흔적 제거.
- 핵심 가치 = **큐레이션 노트(miss 없음)** + 정직한 네비게이션 인덱스(부분/stale를 스스로 밝힘).
- 설계 철학: 인덱스는 *힌트*지 진실의 원천이 아니다 → miss는 "직접 읽기(느림)"로 degrade, 절대 "틀린 확신"으로 가지 않음.

## 정체성 (codebase-memory → lore)
- 패키지 `lore_mcp`, 배포 `lore-mcp`, CLI `lore`, MCP 서버명 `lore`, 도구 `lore_*`, DB `~/.lore/` (`LORE_HOME`).

## 도구 6개
`lore_index` · `lore_map` · `lore_find` · `lore_outline` · `lore_remember` · `lore_recall`
- map/find/outline: "known symbols from last index" 라벨 + STALE 신호 + grep 유도.
- find 빈 결과: "없다는 증명 아님 — grep으로 확인".

## 상태
- [x] 스캐폴드 + store/indexer/core/server (정직성·freshness 처음부터 내장)
- [x] README, tests(smoke·stale)
- [x] 검증: smoke exit0 / stale exit0 / uv 빌드→`lore 0.1.0`
- [x] 설치: `uv tool install` (exe `~/.local/bin/lore.exe`) + `claude mcp add -s user lore` → √ Connected
- [x] 옛 codebase-memory MCP 폐기(등록 해제 + CLI 제거); 메모리 lore-project.md로 갱신
- [ ] (선택, 나중에) E2E MCP 클라이언트 테스트 / Phase 2·3(배포용 플러그인·설치 스크립트)

## 사용
- Claude Code 재시작 후 새 세션부터 `lore_*` 도구 노출. 프로젝트 루트에 `lore_index` 1회 → 이후 `lore_map`/`lore_find`.
- 코드 수정 후엔 STALE 신호 뜨면 `lore_index` 재실행.

## 배포 (Phase 2/3, 2026-06-22) — "둘 다 결합"의 나머지 절반
- 채널: **GitHub repo만** (uv git-install). PyPI 불필요.
- [x] 설치 스크립트: install.ps1(Windows) / install.sh(unix, main() 래핑). uv 확인→`uv tool install git+`→`claude mcp add`.
- [x] Claude Code 플러그인 = 같은 repo 겸용:
  - `.claude-plugin/plugin.json` (mcpServers: `uvx --from git+URL lore` → 사전설치 불필요, uv만 있으면 됨)
  - `.claude-plugin/marketplace.json` (단일 플러그인, source `./`)
  - `skills/lore/SKILL.md` (에이전트 사용 규율: map 먼저·grep로 완전성·없음≠부재). ← 정직성 규율을 여기 인코딩
- [x] README 설치 3경로(스크립트/플러그인/수동), .gitignore
- [x] 검증: plugin/marketplace JSON OK, install.ps1 PS1 OK, install.sh bash -n OK
- [ ] **회원님 할 일:** GitHub repo 생성 후 `OWNER/lore`를 실제 슬러그로 치환(install.ps1·install.sh·plugin.json 3곳), push, 플러그인 설치 라이브 테스트.

## 보류(의도적, v2)
- 임베딩/의미검색, .gitignore 정밀 파싱, 파일변경 자동감지(watch), tree-sitter 다언어 심볼.
