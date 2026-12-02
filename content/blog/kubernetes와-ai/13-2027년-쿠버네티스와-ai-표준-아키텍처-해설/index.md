---
title: 2027년 쿠버네티스와 AI 표준 아키텍처 해설
date: '2026-12-02T20:37:40+09:00'
lastmod: '2026-12-02T20:37:40+09:00'
categories:
- Kubernetes와 AI
tags:
- 참조 아키텍처
- AI 인프라
- Kubernetes
series:
- Kubernetes와 AI
series_order: 13
---

쿠버네티스에서 GPU 파드 두 개가 모두 `Ready`인데, 같은 질문을 보내도 첫 단어가 나오는 시각은 다를 수 있다. 클러스터는 요청을 받을 파드를 알려 준다. 어느 파드가 질문의 앞부분을 이미 계산했는지는 추론 엔진이 안다. 2027년판 아키텍처가 쿠버네티스와 AI를 두 장으로 나눈 이유를 이해하는 데 이 차이가 도움이 됐다.

**원자료**는 조 훈·심근우·문성주·이성민의 『2027년 쿠버네티스와 AI 표준 아키텍처』다. 아래 링크는 모두 같은 판본을 가리킨다. 저자들의 선정 근거는 글과 도판에서, 요청을 따라가는 예시는 이 글에서 볼 수 있다. [선정 배경](https://github.com/sysnet4admin/_Book_k8sInfra/blob/c50e255fa998944f93e20b9b1c2a27072d1cb11b/docs/k8s-stnd-arch/2027/README.md) · [쿠버네티스 원본 PDF](https://raw.githubusercontent.com/sysnet4admin/_Book_k8sInfra/c50e255fa998944f93e20b9b1c2a27072d1cb11b/docs/k8s-stnd-arch/2027/k8s/2027-k8s-stnd-arch.ko.pdf) · [AI 원본 PDF](https://raw.githubusercontent.com/sysnet4admin/_Book_k8sInfra/c50e255fa998944f93e20b9b1c2a27072d1cb11b/docs/k8s-stnd-arch/2027/ai/2027-ai-stnd-arch.ko.pdf)

저자들의 설명을 처음부터 읽으려면 세 편의 마크다운 원문으로 이어진다. [선정 배경 전문](https://raw.githubusercontent.com/sysnet4admin/_Book_k8sInfra/c50e255fa998944f93e20b9b1c2a27072d1cb11b/docs/k8s-stnd-arch/2027/README.md) · [쿠버네티스 장 전문](https://raw.githubusercontent.com/sysnet4admin/_Book_k8sInfra/c50e255fa998944f93e20b9b1c2a27072d1cb11b/docs/k8s-stnd-arch/2027/k8s/README.md) · [AI 장 전문](https://raw.githubusercontent.com/sysnet4admin/_Book_k8sInfra/c50e255fa998944f93e20b9b1c2a27072d1cb11b/docs/k8s-stnd-arch/2027/ai/README.md)

## 2027년판의 ‘표준’은 어떤 뜻인가

저자들이 붙인 표현은 “현재 시장 상황에 맞는 제품, 즉 트렌드”다. [원문](https://github.com/sysnet4admin/_Book_k8sInfra/blob/c50e255fa998944f93e20b9b1c2a27072d1cb11b/docs/k8s-stnd-arch/2027/README.md)

저자들은 2022년부터 쿠버네티스 구성도를 갱신해 왔다. 이번 판에서 AI가 한 장을 차지한 데는 두 가지 배경이 있다. 추론과 에이전트를 운영하는 프로젝트들이 1.0에 도달하기 시작했고, KubeCon의 발표 주제에서도 두 분야가 분리될 만큼 사례가 늘었다. 저자들은 2026년 말에 관찰한 흐름과 앞으로 지켜볼 기술을 함께 담았다. 도판의 ‘유망’ 표시는 후자에 해당한다. 칸 이름에 붙으면 그 분야의 도구 선택이, 제품 옆에 붙으면 그 제품의 채택 전망이 아직 열려 있다는 뜻이다. [AI 장의 배경과 범례](https://github.com/sysnet4admin/_Book_k8sInfra/blob/c50e255fa998944f93e20b9b1c2a27072d1cb11b/docs/k8s-stnd-arch/2027/ai/README.md)

선정에는 관리형 서비스의 지원 여부, 국내외 도입 사례, 기여자 추이, 운영 주체와 라이선스, API의 안정성 등이 쓰였다. 국내 사례를 찾을 수 있었던 Vault는 그림에 남고 OpenBao는 본문에서 다룬다. 반면 gVisor와 Kata Containers는 국내 공개 사례가 드물어도 그림에 들어갔다. 에이전트가 만든 코드를 호스트에서 얼마나 격리할지가 운영상 더 중요해졌다는 판단이다. ‘어떤 제품이 이겼나’보다 ‘이 칸을 왜 만들었나’를 물으면 두 선택이 함께 이해된다. [저자들의 선정 기준](https://github.com/sysnet4admin/_Book_k8sInfra/blob/c50e255fa998944f93e20b9b1c2a27072d1cb11b/docs/k8s-stnd-arch/2027/README.md)

AI 장에서 언급하는 쿠버네티스 AI 적합성 프로그램은 1.37을 기준으로 읽어야 한다. 저자들이 1.38에 관해 적은 대목은 원문 작성 당시 예정 사항이다. [판본의 기준 버전](https://github.com/sysnet4admin/_Book_k8sInfra/blob/c50e255fa998944f93e20b9b1c2a27072d1cb11b/docs/k8s-stnd-arch/2027/ai/README.md)

## 클러스터 쪽에서 달라진 것

| 운영할 때 생기는 질문 | 2027년판의 선택과 배경 |
|---|---|
| 외부 요청을 어느 서비스로 보낼까 | 커뮤니티 프로젝트 Ingress NGINX의 유지보수가 2026년 3월 종료됐다. 저자들은 CNI로 쓰던 Cilium, 서비스 메시로 쓰던 Istio의 Gateway API 지원을 선택지로 올렸다. 기존 Ingress 객체를 쓰는 환경에서는 컨트롤러 교체와 경로 규칙 이관을 각각 검토해야 한다. |
| 큐가 길어진 동안 무엇을 늘릴까 | 서버리스 전용 칸 자리에 KEDA를 뒀다. 큐 깊이 같은 신호를 받아 워커 수를 조절하는 문제는 여러 종류의 서비스에 공통이다. Knative로 HTTP 서비스를 운영하는 기존 구성도 여전히 별도의 쓰임이 있다. |
| GPU가 부족할 때 어떤 학습 작업을 시작할까 | NVIDIA GPU Operator는 노드에서 가속기를 쓰는 데 필요한 구성요소를 관리한다. Kueue는 정해진 자원 몫을 보고 대기 중인 작업의 실행을 허용한다. 워커 수를 늘리는 KEDA와 판단 대상부터 다르다. |
| 도구가 만든 코드는 어디에서 실행할까 | gVisor는 시스템 호출 상당 부분을 사용자 공간 커널에서 처리한다. Kata Containers는 가상 머신의 게스트 커널을 경계로 삼는다. 수명이 짧은 작업에도 어떤 커널을 공유하는지 따져야 한다. |
| 인증서를 누가 갱신할까 | cert-manager가 발급과 갱신을 맡는 자리가 생겼다. 시크릿 저장소에 키가 있다는 사실만으로 만료 전에 새 인증서가 발급되지는 않는다. |
| 모델을 만드는 과정은 어디에 두나 | 이전 판의 MLOps 칸을 AI 장으로 옮겼다. 워크플로 실행, 분산 학습, 모델 버전 기록이 각각 어디에서 일어나는지 볼 수 있다. |

기반 서비스도 남아 있다. 예를 들어 GitHub Actions나 Jenkins가 이미지를 빌드하고 Harbor가 보관하면, Argo CD가 Git에 기록한 배포 상태를 클러스터에 맞춘다. 운영자는 Prometheus에서 메트릭을, Tempo에서 요청 경로를 찾고 Grafana에서 둘을 함께 볼 수 있다. 추론 서비스를 추가해도 이 경로를 다시 쓸 수 있다. [쿠버네티스 장 전문](https://github.com/sysnet4admin/_Book_k8sInfra/blob/c50e255fa998944f93e20b9b1c2a27072d1cb11b/docs/k8s-stnd-arch/2027/k8s/README.md)

클러스터 운영 전반을 대조할 때는 원문의 각 절로 바로 갈 수 있다. 노드를 처음 구성하는 절에서는 kubeadm과 Kubespray를, 저장소와 복구를 다룬 절에서는 Rook과 Velero를 설명한다. 지표에서 병목을 더 좁혀야 할 때는 프로파일 수집까지 포함한 관측 도구 구성을 볼 수 있다. [클러스터 구성](https://github.com/sysnet4admin/_Book_k8sInfra/blob/c50e255fa998944f93e20b9b1c2a27072d1cb11b/docs/k8s-stnd-arch/2027/k8s/README.md#클러스터-프로비저너) · [스토리지와 백업](https://github.com/sysnet4admin/_Book_k8sInfra/blob/c50e255fa998944f93e20b9b1c2a27072d1cb11b/docs/k8s-stnd-arch/2027/k8s/README.md#컨테이너-네이티브-스토리지) · [관측 파이프라인](https://github.com/sysnet4admin/_Book_k8sInfra/blob/c50e255fa998944f93e20b9b1c2a27072d1cb11b/docs/k8s-stnd-arch/2027/k8s/README.md#관측가능성-observability)

## AI 장에서 요청 하나가 지나가는 길

가령 운영자가 “이 배치가 왜 대기 중이지?”라고 물었다고 하자. 아래는 도판에 나온 기술 일부로 구성한 예시다. 배치 상태를 조회하는 경로와 답변을 생성하는 경로가 도중에 갈라진다.

![배치 대기 원인을 조사할 때 갈라지는 도구 호출과 모델 호출](./attachments/ops-agent-request.svg)

1. **요청자와 호출 주체를 확인한다.** 사용자가 어느 팀 소속인지와 어떤 워크로드가 요청을 전달했는지는 서로 다른 정보다. 원문은 사람의 인증에 기존 Keycloak을 연결하고, 워크로드의 신원에는 SPIFFE 규격과 SPIRE 구현체를 둔다.
2. **근거를 모은다.** 에이전트가 MCP(Model Context Protocol)로 도구를 호출해 배치 상태를 읽는다. 문서 검색이 필요하면 PostgreSQL의 pgvector나 Milvus 같은 검색 저장소를 쓸 수 있다. 다른 에이전트에 조사를 맡기는 자리는 A2A(Agent2Agent), 여러 MCP 서버를 운영하는 자리는 ToolHive다.
3. **도구를 어디서 돌릴지 정한다.** Agent Sandbox는 격리된 환경을 만들고 유지하는 수명을 다룬다. Agent Substrate는 다수의 에이전트 세션을 워커에 배치하고 중단·재개하는 문제를 다룬다. OpenSandbox는 코드 실행 환경, OpenShell은 실행 중 동작을 제한하는 정책 쪽에 놓인다. 네 가지를 순서대로 설치한다는 의미는 없다.
4. **답을 만들 모델을 호출한다.** 여러 제공자에 대한 접근·예산 정책은 agentgateway, Agent Router, LiteLLM 등이 다루는 영역이다. 같은 모델을 띄운 복제본 중 요청 하나를 받을 파드는 더 아래의 추론 라우터가 선택한다. 도판은 Gateway API Inference Extension과 그 엔드포인트 선택기 구현인 llm-d Router를 여기에 둔다.
5. **토큰을 생성하고 근거를 남긴다.** KServe는 모델 서비스를 선언하고 운영하는 API를 제공한다. 분산 추론 구성에는 llm-d가, 토큰을 계산하는 엔진 자리에는 vLLM과 SGLang이 있다. GPU 사용률은 DCGM Exporter에서, 어떤 검색·도구 호출 뒤에 어떤 답이 나왔는지는 Langfuse 같은 추적 도구에서 확인한다.

이 예시에서 학습은 요청을 받을 때마다 실행되지 않는다. 학습이 끝나 가중치 파일을 내놓으면 서비스가 그 파일을 읽는다. 원문이 학습 영역을 옆에, 모델 파일을 보관·운반·적재하는 영역을 추론 엔진 아래에 그린 까닭이다. 학습과 실험 관리에는 Kubeflow Trainer·Pipelines, KubeRay, MLflow가 나온다. 모델 파일 쪽은 포장 형식(ModelPack), 노드 간 파일 전송(Dragonfly), 엔진으로 가중치 읽기(Model Streamer)로 더 잘게 갈린다. [AI 장 전문](https://github.com/sysnet4admin/_Book_k8sInfra/blob/c50e255fa998944f93e20b9b1c2a27072d1cb11b/docs/k8s-stnd-arch/2027/ai/README.md)

## 도판에서 점선과 일점쇄선을 구별하기

AI 도판의 **점선 상자**는 클러스터에 있는 기능을 가져다 쓰는 자리다. GPU 메트릭이 대표적이다. 이미 클러스터에서 DCGM Exporter로 수집한다면, 에이전트가 생겼다고 같은 수집기를 하나 더 둘 이유는 없다. **일점쇄선**은 기존 기능을 확장하는 자리다. 2027년판에서는 Gateway API에 모델 서버 선택 단계를 붙인 추론 라우팅이 여기에 해당한다. [AI 원본 도판](https://raw.githubusercontent.com/sysnet4admin/_Book_k8sInfra/c50e255fa998944f93e20b9b1c2a27072d1cb11b/docs/k8s-stnd-arch/2027/ai/2027-ai-stnd-arch.ko.pdf)

처음 사례로 돌아가면, 두 파드가 모두 준비됐다는 정보는 쿠버네티스 장에서 얻는다. 어느 쪽이 긴 프롬프트를 덜 계산해도 되는지 알려면 AI 장에서 엔진의 캐시 상태와 라우터의 선택을 함께 봐야 한다. 느린 응답 하나를 조사할 때도 두 장에서 찾아볼 위치가 다르다.

저자들은 그림에서 빠진 후보와 그 이유도 따로 공개했다. 팀에서 이미 다른 도구를 운영한다면, 후보를 비교한 기록에서 자신의 환경과 비슷한 조건을 찾을 수 있다. [쿠버네티스 선정 뒷이야기](https://kuberneteslab.dev/ko/blog/2027-k8s-stnd-arch-backbrief/) · [AI 선정 뒷이야기](https://kuberneteslab.dev/ko/blog/2027-ai-stnd-arch-backbrief/)
