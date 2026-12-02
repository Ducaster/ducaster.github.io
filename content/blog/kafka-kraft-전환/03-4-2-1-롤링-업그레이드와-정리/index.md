---
title: '[Kafka 전환] 3.9.1 ZooKeeper 클러스터를 KRaft로 (3): 4.2.1 업그레이드 전후의 min.insync.replicas'
date: '2026-06-30T22:00:00+09:00'
lastmod: '2026-12-03T08:38:05+09:00'
categories:
- Kafka
tags:
- kafka
- kafka-4.2
- upgrade
- metadata-version
- kafka-features
- elr
- min-insync-replicas
- operations
- retrospective
- 운영
series:
- Kafka KRaft 전환
series_order: 3
---

KRaft로 전환한 3.9.1 클러스터에서 프로그램을 4.2.1로 바꾸는 단계와 새 기능을 켜는 단계는 따로 진행한다. 둘 사이에 `orders`의 쓰기 조건도 달라질 수 있다. 브로커에 `min.insync.replicas=2`를 적어 뒀는데 어떻게 유효한 값이 1이 될까?

노트북 리허설 구성은 브로커 3대와 컨트롤러 1대다. 아래 출력 예시는 클러스터 기본값을 따르는 `orders` 토픽을 기준으로 읽는다. 컨트롤러를 3대로 두는 운영 구성에서 확인할 항목은 설정값이 바뀌는 4절에 모았다.

## 1. 올리기 전에 확인한 것

목표 버전인 4.2.1은 5월 30일에 나온 패치 릴리스다. 4.x 업그레이드의 전제는 ZooKeeper 이관이 끝난 KRaft 클러스터다. 바이너리를 교체하기 전에 현재 기능 버전과 클라이언트 호환성부터 확인한다.

| 항목 | 리허설 구성과 사전 점검 |
|---|---|
| KRaft 모드 | ZooKeeper 이관을 마친 상태 |
| metadata.version | 3.9-IV0(3.3 이상이면 됨) |
| 자바 | 브로커, 도구는 17 이상. 클라이언트, Streams는 11 이상 |
| 클라이언트 버전 | 4.0부터 2.1 미만 클라이언트는 안 된다. 브로커의 요청 버전별 지표에서 오래된 프로토콜 사용 여부를 확인한다 |
| 지워진 설정 | log.message.format.version, message.format.version. 사용 중인 설정 파일에 남아 있는지 확인한다 |
| MirrorMaker 1 | 4.0에서 제거. MirrorMaker 2(Connect 기반)를 쓰는 구성은 이 제거 대상에서 빠진다 |
| 로깅 | Log4j에서 Log4j2로. 커스텀 log4j.properties를 쓰던 서버는 변환이 필요 |
| 설정 파일 위치 | 4.0부터 config/kraft 디렉터리가 없어지고 config로 합쳐짐. 배포 스크립트 경로 수정 |

## 2. 롤링 업그레이드

리허설에서는 설정 파일을 유지한 채 브로커 세 대를 한 대씩 재시작하고 컨트롤러를 교체하는 순서다. 아래는 각 노드에서 확인할 시작 로그의 예다.

```text
INFO Kafka version: 4.2.1 (org.apache.kafka.common.utils.AppInfoParser)
INFO [KafkaRaftServer nodeId=1] Kafka Server started (kafka.server.KafkaRaftServer)
...
INFO Kafka version: 4.2.1 (org.apache.kafka.common.utils.AppInfoParser)
INFO [KafkaRaftServer nodeId=3000] Kafka Server started (kafka.server.KafkaRaftServer)
```

시작 로그에 4.2.1이 찍힌 시점의 기능 버전 출력 예시다. `metadata.version`의 `FinalizedVersionLevel`은 아직 3.9-IV0이다. 바이너리를 되돌릴지 결정하려면 새 기능을 활성화하기 전에 이 값을 확인한다.

```text
Feature: eligible.leader.replicas.version	SupportedMinVersion: 0	SupportedMaxVersion: 1	FinalizedVersionLevel: 0
Feature: group.version	SupportedMinVersion: 0	SupportedMaxVersion: 1	FinalizedVersionLevel: 0
Feature: kraft.version	SupportedMinVersion: 0	SupportedMaxVersion: 1	FinalizedVersionLevel: 0
Feature: metadata.version	SupportedMinVersion: 3.3-IV3	SupportedMaxVersion: 4.2-IV1	FinalizedVersionLevel: 3.9-IV0
Feature: share.version	SupportedMinVersion: 0	SupportedMaxVersion: 1	FinalizedVersionLevel: 0
Feature: streams.version	SupportedMinVersion: 0	SupportedMaxVersion: 1	FinalizedVersionLevel: 0
Feature: transaction.version	SupportedMinVersion: 0	SupportedMaxVersion: 2	FinalizedVersionLevel: 0
```

## 3. 메타데이터 버전 올리기

먼저 `--dry-run`으로 어떤 기능이 바뀔지 확인한다. 이 단계의 출력에는 `can be upgraded`가 표시된다.

```bash
bin/kafka-features.sh --bootstrap-server $B upgrade --release-version 4.2 --dry-run
```

```text
eligible.leader.replicas.version can be upgraded to 1.
group.version can be upgraded to 1.
kraft.version can be upgraded to 1.
metadata.version can be upgraded to 29.
share.version can be upgraded to 1.
streams.version can be upgraded to 1.
transaction.version can be upgraded to 2.
```

--release-version 4.2는 metadata.version만이 아니라 4.2 기본 기능 버전을 한꺼번에 올린다. ELR, 새 그룹 코디네이터 기능, 공유 그룹, Streams 그룹, 트랜잭션 버전 2까지 같이 켜진다. 문서에 따르면 메타데이터 변경이 있는 버전 사이에서는 메타데이터 버전 다운그레이드가 안 되니, 여기가 실제로 되돌릴 수 없는 지점이다.

```bash
bin/kafka-features.sh --bootstrap-server $B upgrade --release-version 4.2
```

```text
eligible.leader.replicas.version was upgraded to 1.
group.version was upgraded to 1.
kraft.version was upgraded to 1.
metadata.version was upgraded to 29.
share.version was upgraded to 1.
streams.version was upgraded to 1.
transaction.version was upgraded to 2.
```

예시에서 `kraft.version`도 1로 올라간다. 위 출력으로 확인한 범위는 기능 버전 변경까지다. 컨트롤러 추가는 별도 작업이다.

## 4. orders의 쓰기 조건은 어디서 1이 됐나

**노트북 리허설의 전후 값 예시.** 복제 계수는 두 시점 모두 3이고, 달라진 값은 쓰기를 승인하는 데 필요한 최소 동기 복제본 수다.

```text
# 업그레이드 전
Topic: orders	...	ReplicationFactor: 3	Configs: min.insync.replicas=2
# 업그레이드 후
Topic: orders	...	ReplicationFactor: 3	Configs: min.insync.replicas=1
```

브로커의 정적 설정은 2다. 그렇다면 토픽이 물려받은 클러스터 기본값은 얼마일까?

```bash
bin/kafka-configs.sh --bootstrap-server $B --describe --entity-type brokers --entity-default
# Default configs for brokers in the cluster are:
#   min.insync.replicas=1 sensitive=false synonyms={DYNAMIC_DEFAULT_BROKER_CONFIG:min.insync.replicas=1}
```

갈림길은 ELR(Eligible Leader Replicas)을 켠 시점이다. 그때 클러스터 수준의 `min.insync.replicas`가 없으면 Kafka가 활성 컨트롤러의 정적 설정에서 값을 가져와 등록한다. 이 구성에서는 컨트롤러가 기본값 1을 쓴다. 기존 브로커별 설정은 ELR 활성화와 함께 효력을 잃고, `orders`에도 별도 설정이 없어 클러스터 값 1이 적용된다. [Kafka 4.2의 ELR 설정 규칙](https://kafka.apache.org/42/operations/eligible-leader-replicas/)

복제 계수가 3이어도 동기 복제본이 리더 하나만 남을 수 있다. 최소값이 1이면 그때도 `acks=all`인 쓰기가 성공할 수 있다. 리허설 예시에서 클러스터 기본값을 2로 복원하고 토픽에 적용된 값을 다시 읽는 절차는 다음과 같다.

```bash
bin/kafka-configs.sh --bootstrap-server $B --alter --entity-type brokers --entity-default --add-config min.insync.replicas=2
bin/kafka-topics.sh --bootstrap-server $B --describe --topic orders | head -1
# Topic: orders	...	ReplicationFactor: 3	Configs: min.insync.replicas=2
```

**컨트롤러 3대 구성에서 확인할 값.** 기능을 켜기 전에 클러스터 기본값이 이미 있는지 조회한다. 값이 비어 있다면 어느 컨트롤러가 활성 상태여도 의도한 값 2를 쓰도록 세 대의 정적 설정과 적용 상태를 확인한다. 기능을 켠 뒤에는 클러스터 기본값과 주요 토픽의 유효값을 각각 다시 읽는다. 자체 설정이 있는 토픽은 그 설정을 따른다. ELR 활성화 이후 최소값을 조정할 곳은 클러스터 또는 토픽 수준이다.

## 5. 마무리 작업

```bash
bin/kafka-leader-election.sh --bootstrap-server $B --election-type preferred --all-topic-partitions
```

롤링 재시작 뒤에는 리더 배치와 컨슈머 그룹의 오프셋을 작업 전 기록과 대조한다. 별도로 4.2용 콘솔 도구를 쓰는 스크립트에서는 다음 옵션도 확인한다.

| 도구 | 지원 중단 표시 | 대신 쓸 것 |
|---|---|---|
| 콘솔 프로듀서 | --property, --producer-property, --producer.config | --reader-property, --command-config |
| 콘솔 컨슈머 | --property, --consumer-property, --consumer.config | --formatter-property, --command-config |
| 콘솔 프로듀서 | --max-partition-memory-bytes | --batch-size |

## 6. 전환 뒤 남길 기록

{{< mermaid >}}
flowchart LR
  A["6월 1주<br>노트북 리허설"] --> B["6월 2주<br>컨트롤러 쿼럼<br>브로커 이관 모드"]
  B --> C["6월 3주<br>브로커 KRaft<br>마무리, ZK 정지"]
  C --> D["6월 4주<br>4.2.1 롤링<br>기능 버전 업그레이드"]
{{< /mermaid >}}

주차별 전환 순서를 예로 든 그림이다. 컨트롤러 한 대인 리허설에서 확인할 수 있는 것은 시작 로그와 기능 버전, 토픽 설정의 변화까지다. 컨트롤러 여러 대 사이의 리더 교체는 운영 구성에서 따로 관찰할 항목이다.

마지막에 남길 값은 `kafka-features.sh describe`의 기능 버전, `kafka-configs.sh`로 읽은 클러스터 기본값, `kafka-topics.sh`로 본 주요 토픽의 값이다. 브로커가 정상으로 기동했어도 이 세 값까지 맞춰 봐야 `orders`가 어떤 조건에서 쓰기를 승인하는지 알 수 있다.

## 용어 정리

| 용어 | 뜻 |
|---|---|
| 롤링 업그레이드 | 노드를 한 대씩 새 버전으로 재시작해 서비스 중단 없이 올리는 것 |
| 기능 버전(feature level) | 클러스터가 실제로 쓰는 기능 단계. kafka-features로 올린다 |
| --release-version | 특정 릴리스의 기본 기능 버전들을 한 번에 지정하는 옵션 |
| 클러스터 수준 설정 | --entity-default로 주는 모든 브로커 공통 동적 설정 |
| ELR | 데이터 유실 없이 리더가 될 수 있는 ISR 밖 복제본 목록(KIP-966) |

## 참고 자료

- Apache Kafka 4.2 업그레이드 문서: <https://kafka.apache.org/42/getting-started/upgrade/>
- Apache Kafka 4.2.1 릴리스 발표: <https://kafka.apache.org/blog/2026/05/30/apache-kafka-4.2.1-release-announcement/>
- Apache Kafka 4.2 문서, Eligible Leader Replicas: <https://kafka.apache.org/42/operations/eligible-leader-replicas/>
- KIP-896, 오래된 클라이언트 프로토콜 버전 제거: <https://cwiki.apache.org/confluence/display/KAFKA/KIP-896%3A+Remove+old+client+protocol+API+versions+in+Kafka+4.0>
