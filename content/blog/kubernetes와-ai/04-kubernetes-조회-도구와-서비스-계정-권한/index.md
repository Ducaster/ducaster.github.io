---
title: Kubernetes 조회 도구와 서비스 계정 권한
date: '2026-07-24T20:00:00+09:00'
lastmod: '2026-12-02T15:22:05+09:00'
categories:
- Kubernetes와 AI
tags:
- 서비스 계정
- RBAC
- 인가
series:
- Kubernetes와 AI
series_order: 4
---

모델이 “digest-01 파드의 이벤트를 읽겠다”고 답했다. 이 문장 자체에는 클러스터에 접근할 권한이 없다. 실제로 API 서버에 요청을 보내는 건 도구를 실행하는 프로그램이다. API 서버는 그 프로그램이 제시한 신원을 기준으로 요청을 허용할지 판단한다.

## 네임스페이스와 서비스 계정

**ServiceAccount**는 파드 속 프로그램이 API에 접근할 때 사용할 수 있는 신원이다. **Role**은 한 네임스페이스에서 허용할 동작을 적고, **RoleBinding**은 그 권한과 주체를 연결한다. 모델 서버는 질문을 받아 결과를 생성하므로 조회 도구의 토큰을 모델 입력으로 보낼 이유가 없다. [Kubernetes 서비스 계정](https://kubernetes.io/docs/concepts/security/service-accounts/) · [RBAC 권한 부여](https://kubernetes.io/docs/reference/access-authn-authz/rbac/)

![도구 인자 검사와 Kubernetes API 인가를 통과하는 두 경계](./attachments/a04.svg)

도서 열람 신청서에 적힌 책 제목은 신청자의 신분증이 아니다. 마찬가지로 모델이 선택한 도구 인자와, 실행기가 가진 권한은 따로 검사한다. 예시에서는 실행기가 네임스페이스를 `batch-lab`으로 정한다. 사용자가 건넨 문자열을 그대로 조회 범위로 채택하지 않는다.

## 동작마다 필요한 권한

| 도구 동작 | 예시 요청에 필요한 권한 |
|---|---|
| 이름을 아는 Job 한 개 읽기 | batch API 그룹의 jobs에 get |
| 해당 Job 후보 파드 목록 읽기 | 코어 API 그룹의 pods에 list. 가져온 뒤 ownerReferences의 UID를 대조한다. |
| 코어 v1 Event 목록 읽기 | 코어 API 그룹의 events에 list. 관련 객체 UID로 결과를 선별한다. |

여기서 라벨이나 필드 필터는 결과를 줄이는 장치다. 일반적인 RBAC가 `list pods`를 이 Job의 파드에만 국한해 준다는 뜻은 아니다. 더 좁은 데이터만 에이전트에 주고 싶다면 조회 서비스가 허용 범위와 반환 필드를 제한해야 한다. `events.k8s.io` API를 사용한다면 그룹도 그에 맞게 확인한다.

~~~text
설명용 정책 판독표 · 호출 주체 batch-lab:diag-reader
batch-lab의 Job get       허용        → 객체를 찾으면 관측값 반환
batch-lab의 Event list    권한 없음   → forbidden
다른 네임스페이스 조회    도구 범위 밖 → API 요청 전 거절
~~~

실제 클러스터에서는 **동일 신원과 네임스페이스**에서 `kubectl auth can-i list events -n batch-lab` 등으로 기대 정책을 대조할 수 있다. 관리자 본인의 계정으로 성공한 결과는 워커의 성공을 보장하지 않는다. 인증 실패와 인가 거부, 정상 조회 결과 0건도 분리한다. 예를 들어 403을 빈 배열로 바꿔 모델에 주면 “이벤트가 없다”라는 관측하지 않은 주장이 생긴다. 로그에는 결과 상태와 대상만 남기고 자격 증명은 넣지 않는다.
