---
title: '독자는 모든 주장을 검증할 수 있는가?'
slug: 'indexa-claim-evidence'
date: 2026-12-18
lang: 'ko'
translation: 'indexa-claim-evidence'
demo: 'evidence'
description: 'Indexa가 검색을 구축하기 전에 파일 신원, 파싱, 인덱싱, 인용 앵커, 주장 출처를 구분하는 이유.'
---

인용은 설득력 있어 보이면서도 여전히 취약할 수 있습니다. 답변이 어떤 주장을 문서로 뒷받침한다고 말할 때, 독자는 정확한 원문 위치를 열어 맥락을 보고, 그 문장이 출처 자체에서 온 것인지 모델의 추론인지 알 수 있어야 합니다. Indexa는 제가 만드는 로컬 우선 AI 지식 작업 공간이며, 챗봇 상자가 아니라 이 검증 문제에서 시작합니다.

Indexa는 현재 엔지니어링 기반 단계입니다. 데이터 모델, 로컬 서비스 경계, 평가 하네스는 존재하고, 검색과 사용자용 연구 기능은 다음 단계입니다. 이 노트는 세련된 답변 인터페이스를 신뢰하기 전에 먼저 정해야 하는 설계 결정들을 기록합니다.

## 왜 chunk ID는 약한 인용인가

전형적인 검색 파이프라인은 문서를 chunk로 나누고, 임베딩을 만들고, 생성된 문장 옆에 chunk ID를 둡니다. 하지만 chunk 크기가 바뀌거나 임베딩 모델이 교체되거나 파서가 업그레이드되거나, 원본 파일의 이름이 바뀌거나 편집되면 그 인용은 무너집니다. chunk 경계는 파생물이고 페이지 번호도 파서에 의존합니다. 둘 중 하나에 기반한 인용은 출처가 아니라 임시 처리 산출물을 가리키는 것입니다.

Indexa는 대신 인용을 불변 extraction으로 향하는 안정적인 링크로 다룹니다. `Chunk`는 검색 단위일 뿐입니다. 어떤 증거 항목, 주장, 산출물 버전도 chunk ID를 직접 가리킬 수 없습니다.

## 아키텍처: 신원, 추출, 증거를 분리합니다

```text
Tauri desktop shell
        | loopback HTTP + token
Python core / local API
        |
  identity chain + parser + index generation
        |
  SQLite metadata / outbox --- vector collection per KB
        |
  Claim -> EvidenceLink -> EvidenceSpan
             |
      ArtifactVersion
```

데스크톱 셸은 로컬 Python 코어 하나를 감독하고, 실행과 인증 계약을 갖춘 loopback API로 통신합니다. 코어는 불변 조건을 담당합니다. 파일 신원, schema 마이그레이션, 지식 베이스 격리, 인덱스 일관성, 증거 모델입니다. 벡터 검색은 메타데이터 저장소 옆의 어댑터이며 시스템의 기준 기록이 아닙니다.

지식 베이스가 주요 보안 경계입니다. MVP는 설치마다 SQLite 데이터베이스 하나를 사용하고, schema와 복합 외래 키로 `kb_id`를 강제하며, 시작 시 schema 감사와 격리 카나리 테스트를 수행합니다. 벡터는 지식 베이스별 collection으로 분리됩니다. SQLite는 행 수준 보안을 제공하지 못하므로, 서버 에디션이 더 강한 테넌트 제어를 추가할 때까지 저장소 계층과 테스트가 이 범위를 지켜야 합니다.

## 잘못된 인용을 막는 세 가지 분리

첫 번째 분리는 신원, 파싱, 인덱싱 사이에 있습니다. 사슬은 `Source -> Location -> ContentVersion -> Extraction -> IndexGeneration`입니다. 이름 변경과 이동 탐지는 먼저 네이티브 파일 신원을 사용하고, 다음으로 내용 해시로 대체합니다. 경로는 단서일 뿐입니다. 파일이 바뀌면 새 콘텐츠 버전이 생깁니다. 다시 파싱하면 같은 버전에 새 extraction이 생깁니다. 임베딩 모델이나 chunker를 바꾸면 새 인덱스 세대가 생깁니다. 이런 사건 중 어느 것도 오래된 인용을 조용히 덮어쓰지 않습니다.

두 번째 분리는 증거 앵커와 검색 chunk 사이에 있습니다. 증거 스팬은 불변 `extraction_id`, Unicode 코드 포인트 오프셋, 정확한 인용 텍스트의 해시, 선택적인 페이지나 섹션 메타데이터를 기록합니다. extraction이 없거나 손상되었으면 인용은 새 텍스트로 돌아가는 대신 무효가 됩니다. 참조된 extraction은 영향 분석과 명시적 확인 없이 삭제할 수 없습니다.

세 번째 분리는 출처가 말하는 것과 시스템이 결론짓는 것 사이에 있습니다. 모든 주장에는 불변 출처가 있습니다. source, AI, user입니다. supports, contradicts, qualifies, cites, mentions 같은 관계는 근거, 강도, 신뢰도, 방법 버전을 가진 타입화된 링크입니다. 다중 홉 AI 결론에는 명시적인 추론 단계가 필요하고, 생성된 주장은 출처 주장으로 표시되어서는 안 됩니다. 인용이 뒷받침으로 나타나려면 검증 기록이 필요합니다.

이 모델은 본문 각주 번호보다 의도적으로 무겁습니다. 인용 정확성을 테스트 가능하게 만들고, 하나의 신뢰도 점수로 뭉뚱그려지기 쉬운 세 질문의 차이를 지킵니다. 추출기가 스팬을 정확히 읽었는가, 관계가 신뢰할 만한가, 그리고 명제 자체가 참일 가능성이 높은가.

## 현재 구현된 것

현재 저장소에는 schema v1, 마이그레이션, schema 및 격리 감사, 로컬 HTTP API, Python 코어를 감독하는 Tauri 셸이 있습니다. 50문서 코퍼스로 평가하는 하네스도 포함됩니다. 합성 문서 30건과 공개 슬라이스 20건입니다. manifest 검증은 커밋된 모든 문서의 다이제스트와 모든 gold span이 해당 문서 및 인용 해시와 일치하는지 확인합니다.

검색, 재순위화, 인용이 포함된 단일 턴 답변, 더 넓은 claim graph는 완성된 기능으로 제시되지 않습니다. 그것들은 다음 구현 게이트입니다. claim-evidence ADR은 승인된 아키텍처일 뿐, 완전한 연구 보조 도구가 이미 사용 가능하다는 주장이 아닙니다.

## 남아 있는 질문

여러 결정에는 아직 근거가 필요합니다.

- 출처 주장은 모든 문서에 대해 수집 시점에 추출해야 할까요, 아니면 문서가 연구 워크플로에 들어갈 때만 추출해야 할까요? 수집 시 추출은 문서 간 비교에 도움이 되지만 비용과 지연을 늘립니다.
- supports 관계를 공개하기 전에 어떤 의미 검증 방식을 써야 할까요? NLI 모델, LLM 판정, 또는 조합일까요? 인용 정밀도에 허용되는 임계값은 어디인가요?
- 원래 귀속을 지우지 않으면서 문서 간 동등한 주장을 묶는 `ClaimCluster`는 언제 도입해야 할까요?
- 첫 번째 연구 인터페이스는 증거 그래프를 얼마나 노출해야 할까요? 인용만 보여 주면 더 단순하지만, 펼칠 수 있는 증거 패널은 모순과 불확실성을 드러내기 쉽습니다.
- 저장 공간이 제한될 때 오래된 extraction, 스냅샷, 영향을 받은 산출물 버전은 얼마나 오래 보존해야 할까요?

## 설계 교훈

믿을 수 있는 인용은 장식용 각주가 아닙니다. 파싱, 인덱싱, 출처 변경을 넘어 살아남는 버전화된 데이터 구조이며, 출처의 단언과 AI 추론의 차이를 보존해야 합니다. 검색 품질도 중요하지만, 연구에 쓸 수 있게 만드는 것은 검증 품질입니다.

[증거 인용 프로토타입 사용해 보기](/ko/#demo-evidence), [Indexa 저장소](https://github.com/BerryUIKI/Indexa) 확인, 그리고 [아키텍처 리뷰](https://github.com/BerryUIKI/Indexa/blob/main/docs/architecture-review-2026-11-29.md), [인용 앵커 ADR](https://github.com/BerryUIKI/Indexa/blob/main/docs/adr/0006-citation-anchors.md), [Claim–Evidence ADR](https://github.com/BerryUIKI/Indexa/blob/main/docs/adr/0007-claim-evidence-model.md), [schema v1](https://github.com/BerryUIKI/Indexa/blob/main/docs/schema-v1.md) 읽기.
