---
title: "HAMA"
date: '2025-03-25T00:00:00+09:00'
summary: "팀 부하 테스트에서 동시 접속자 4,000명일 때 노드 증설에 Karpenter는 45초, Cluster Autoscaler는 2분 30초가 걸렸다."
description: "육아용품 가격을 비교하고 구매 내역을 가계부에 기록하는 서비스다. 인프라 설계와 AWS 이전을 맡고 상품 검색, 클릭 데이터 수집, 영수증 인식 API를 개발했다."
tags: ["Amazon EKS", "NestJS", "Snowflake"]
showCards: true
showDate: false
showAuthor: false
showPagination: false
showBreadcrumbs: true
showTableOfContents: true
---

<div class="hama-intro">

**2025년 1월~3월**　4인 팀, 최종 프로젝트

HAMA는 육아용품 가격을 비교하고 구매 내역을 가계부에 기록하는 서비스다.

나는 백엔드 파트 리더를 맡아 상품 검색과 추천 API를 개발했다. VPC와 EKS 클러스터를 구축하고 데이터베이스와 모니터링 환경도 구성했다.

웹과 API는 EKS로 옮겼다. 팀 예산으로는 Amazon MSK 이용료가 부담스러워 Kafka와 상품 수집기는 온프레미스에 남겼다.

</div>

## 전체 아키텍처

{{< figure
  src="materials/hama-aws.png"
  href="/projects/aws-cloud-school/hama/materials/hama-aws.png"
  figureClass="hama-overview"
  nozoom=true
  alt="HAMA의 AWS 인프라. 가운데 두 가용 영역에 걸친 EKS와 배포 환경, 오른쪽에 온프레미스 Kafka, 왼쪽에 Snowflake를 이용한 클릭 분석 경로가 있다."
  caption="[팀 발표 구성도 크게 보기](/projects/aws-cloud-school/hama/materials/hama-aws.png)"
>}}

사용자 요청은 로드 밸런서와 Istio를 거쳐 EKS에서 실행하는 웹과 API로 들어온다. 쇼핑몰의 상품과 리뷰는 온프레미스에서 수집하고 Kafka를 거쳐 AWS로 보냈다. 사용자들이 어떤 상품을 봤는지 분석하는 데는 Snowflake를 썼다.

<details class="hama-plans">
<summary>단계별 구성도</summary>

<div class="hama-screens">

![로그인, 상품 조회, 후기, 영수증 인식, 가계부 API와 저장소의 연결 관계](materials/application.png "[애플리케이션 연동도](materials/application.png)")

![Nginx와 HAProxy를 통한 웹 요청 처리, Docker 컨테이너와 MongoDB, Kafka 연결](materials/docker.png "[Docker 구성도](materials/docker.png)")

![Istio, Next.js, NestJS, MongoDB, Valkey, Kafka, 검색과 백업을 포함한 온프레미스 구성](materials/on-premise.png "[온프레미스 쿠버네티스](materials/on-premise.png)")

</div>
</details>

## 서비스 화면

분유를 검색해 쇼핑몰별 가격과 후기를 비교하고, 구매한 상품은 가계부에 기록할 수 있다.

<div class="hama-screens">

![1단계 분유를 검색해 쇼핑몰별 상품과 가격을 비교하는 화면](materials/search.jpg "상품 검색")

![구매자 리뷰를 긍정·부정·중립으로 나누고 장점을 요약한 화면](materials/reviews.jpg "리뷰 분석")

</div>

<div class="hama-screens">

![자녀 수가 같은 가구에서 많이 본 상품을 보여주는 추천 목록](materials/recommendations.jpg "인기 상품 추천")

![월 지출을 카테고리별로 나눈 그래프와 상세 내역](materials/expenses.jpg "카테고리별 지출")

</div>

## 상품 검색과 리뷰 분석

‘1단계 분유’를 검색할 때마다 쇼핑몰 여러 곳에 요청을 보내면 가장 늦게 답하는 곳까지 기다려야 한다. 상품 정보와 리뷰를 미리 수집하고, 검색할 때는 저장한 자료를 조회하도록 했다.

처음에는 Python과 Selenium으로 상품명, 가격, 사진, 판매 페이지 주소를 수집했다. 수집기가 Kafka의 상품 토픽으로 데이터를 보내면 컨슈머가 읽어 MongoDB에 저장했다. MongoDB의 상품 정보가 바뀌면 Monstache가 Elasticsearch 검색 인덱스에도 반영하도록 구성했다.

![상품과 리뷰를 별도 Kafka 토픽에 보내고 분석 결과를 저장하는 구조](materials/product-reviews.png "[상품 수집과 리뷰 분석 파이프라인](materials/product-reviews.png)")

리뷰 수집기는 MongoDB에 저장한 판매 페이지 주소를 따라가서 후기를 가져왔다. 후기는 상품 정보와 별도 토픽에 모았다. 이 토픽을 읽는 두 컨슈머가 각각 감성 분석과 요약을 맡았다.

- **감성 분석**　Amazon Comprehend로 각 리뷰를 분류하고 상품별로 긍정·부정·중립 비율을 구했다.
- **장단점 요약**　Amazon Bedrock의 Nova Pro로 여러 리뷰에 나온 의견을 요약했다. 리뷰에 섞인 개인정보와 부적절한 표현을 걸러내기 위해 Guardrails를 적용하는 방식도 검토했다.

온프레미스에서는 분석 결과를 상품별로 MongoDB에 저장했다. 이렇게 해 두면 상품 상세 페이지를 열 때마다 리뷰를 다시 분석할 필요가 없다.

전체 아키텍처에서는 리뷰 원문을 Kafka에서 S3로 보낸 뒤 분석한다. S3에 새 파일이 들어오면 EventBridge를 통해 Lambda가 실행된다. Lambda는 Comprehend와 Bedrock에 분석을 요청하고 그 결과를 DynamoDB에 저장한다.

아래 그림은 수집 단계에서 리뷰 분석을 마치고 그 결과를 Kafka로 보내는 설계안이다.

![상품과 리뷰를 분석한 뒤 Kafka와 S3를 거쳐 DynamoDB에 반영하는 설계](materials/reviews.png "[AWS 데이터 파이프라인 크게 보기](materials/reviews.png)")

## 영수증과 가계부

HAMA에서 고른 상품은 각 쇼핑몰에서 결제한다. 장바구니에 담아 놓고 사지 않은 물건까지 지출로 잡히지 않도록 결제 내역이나 영수증을 올려 가계부에 등록하는 방식을 택했다.

분유와 물티슈를 한 번에 사면 주문은 한 건이지만 가계부에는 따로 적어야 식품비와 위생용품비를 구분할 수 있다. 나는 영수증 인식에 쓸 AI 모델을 테스트하고 [영수증 분석 API](https://github.com/Ducaster/HAMA-bedrock)를 개발했다. Amazon Bedrock의 Claude 3.5 Sonnet으로 주문 내역을 읽어 상품별로 구매 날짜, 상품명, 금액, 카테고리를 나눠 반환했다.

분석 결과를 지출 입력 화면에 미리 채워 뒀다. 사용자는 잘못 읽은 금액이나 분류만 고쳐서 여러 건을 한꺼번에 등록할 수 있다.

지출 달력에서는 날짜를 눌러 그날 산 물건과 금액을 확인한다. 월별 통계에서는 식품비처럼 한 항목을 고르면 합계에 포함된 구매 내역이 나온다.

## 상품 추천과 클릭 데이터

홈 화면에서는 아이의 개월 수에 맞는 상품이나 장바구니에 담은 제품과 같은 브랜드의 상품을 추천했다. 여기에 자녀 수가 같은 가구에서 많이 본 상품을 보여주는 목록을 추가했다.

인기 상품을 집계하려면 클릭 당시의 자녀 수가 필요했다. [클릭 수집 API](https://github.com/Ducaster/HAMA-clickstream)에서 MemoryDB의 사용자 정보를 읽고, 자녀 수와 상품 정보, 클릭 시각을 JSON으로 묶어 S3에 저장했다.

![상품 클릭 기록을 S3에 모으고 Glue와 Iceberg를 거쳐 Snowflake에서 조회하는 설계](materials/clickstream.jpg "[클릭 데이터 수집과 추천 조회](materials/clickstream.jpg)")

S3에 쌓인 데이터의 구조는 AWS Glue로 파악해 카탈로그에 등록하고, Snowflake에서 Iceberg 테이블을 조회하도록 설계했다. [인기 상품 조회 API](https://github.com/Ducaster/HAMA-snowflake)는 자녀 수가 같은 가구의 기록만 골라 상품별 클릭 수를 집계하고 상위 6개까지 반환한다.

클릭 수를 기준으로 순위를 매겨서 한 사람이 같은 상품을 여러 번 누르면 그만큼 순위에 반영된다.

## 온프레미스 인프라

초기에는 Next.js 프런트엔드와 NestJS 백엔드를 Docker 컨테이너로 나눠 배포했다. Nginx가 웹 요청을 받고 HAProxy가 백엔드로 전달했다. 상품과 지출 내역은 MongoDB에 저장하고, 로그인한 사용자의 정보는 Valkey에서 조회했다.

육아 상담 챗봇은 아이의 연령대와 질문을 Perplexity API에 보내 답변과 참고 링크를 받아 온다. 지출 달력은 이미 저장된 내역만 읽으면 된다. 외부 API 응답이 늦어져도 가계부를 열 수 있도록 챗봇과 지출 관리를 별도 서비스로 분리했다.

![Istio Ingress Gateway와 서비스 메시 안에 상품, 후기, 예산 등 아홉 개 기능을 배치한 설계](materials/services.png "[Kubernetes 서비스 구성](materials/services.png)")

쿠버네티스에서는 상품, 후기, 예산, 검색 등 기능별로 배포 단위를 나눴다. Istio Ingress Gateway를 통해 요청을 각 서비스로 보냈다. 영수증 인식 기능을 고쳤다면 그 서비스만 다시 배포하면 됐다.

## AWS 이전

서비스용 VPC의 주소 대역은 `192.168.0.0/22`로 잡았다. 두 가용 영역에 퍼블릭 서브넷과 프라이빗 서브넷을 하나씩 두고, EKS 워커 노드는 프라이빗 서브넷에 배치하도록 설계했다.

팀 발표안에는 GitLab과 빌드 도구를 서비스용 VPC의 퍼블릭 서브넷에 배치하고, Argo CD는 EKS 안에서 실행하는 구성을 담았다.

![두 가용 영역에 걸친 EKS와 로드 밸런서, 서브넷별 라우팅 테이블, 보안 그룹, 온프레미스 Kafka를 포함한 AWS 네트워크 구성](materials/aws-network.png "[AWS 네트워크 설계도](materials/aws-network.png) · Argo CD를 GitLab과 같은 EC2에 배치한 안")

배포 전에 테스트할 환경을 스테이징 VPC로 분리하는 안도 있었다. 이 경우 두 VPC는 피어링으로 연결하고, AWS와 온프레미스 사이는 Site-to-Site VPN으로 잇는 구조였다.

<details class="hama-plans">
<summary>서비스와 스테이징 VPC를 분리한 설계</summary>

![GitLab과 테스트 환경을 별도 VPC에 두고 온프레미스 Kafka와 연결한 구성](materials/hybrid-cloud.png "[스테이징 VPC 분리안 크게 보기](materials/hybrid-cloud.png)")

</details>

커뮤니티 후기는 글과 사진을 나눠 저장했다. 사진은 S3에 그대로 두고 본문을 저장하는 데이터베이스만 MongoDB에서 DynamoDB로 바꿨다. 로그인한 사용자의 정보를 조회할 때는 기존에 쓰던 Valkey 대신 MemoryDB를 사용했다.

![EKS 이전, Selenium과 Kafka 유지, 데이터 저장소와 배포 도구 변경을 구분한 계획](materials/migration-plan.png "[클라우드 이전 계획](materials/migration-plan.png)")

| 영역 | 온프레미스 | AWS 이전 설계 |
|---|---|---|
| 웹과 API | 직접 구축한 Kubernetes | Amazon EKS |
| 외부 요청 분산 | MetalLB | Application Load Balancer |
| 사용자 정보 조회 | Valkey | Amazon MemoryDB |
| 커뮤니티 후기 | MongoDB, S3 | DynamoDB, S3 |
| 이미지 빌드와 보관 | GitHub Actions, Harbor | GitLab Runner, Amazon ECR |

## 배포와 모니터링

온프레미스에서는 GitHub Actions로 코드를 검사하고 컨테이너 이미지를 빌드했다. SonarQube로 품질 기준을 확인한 뒤 이미지를 Harbor에 올리고 빌드 결과를 Slack으로 알렸다.

AWS에서는 GitLab Runner와 ECR을 사용했다. 이미지 저장소는 바뀌었지만 Kustomize로 배포 설정을 관리하고 Argo CD가 그 설정을 클러스터에 반영하는 방식은 유지했다.

![GitLab Runner에서 이미지를 빌드하고 ECR과 Argo CD를 거쳐 EKS로 배포하는 과정](materials/deployment.png "[EKS 배포 파이프라인](materials/deployment.png)")

나는 온프레미스 클러스터에 Istio와 모니터링 도구를 설치하고 nGrinder와 k6로 부하 테스트를 진행했다. 컨테이너별 CPU와 메모리 사용량은 cAdvisor로 수집했다. EKS에서는 Node Exporter로 노드의 자원 사용량을, kube-state-metrics로 파드와 디플로이먼트의 상태를 수집해 Prometheus와 Grafana에서 함께 확인했다.

로그는 서비스별로 나눈 네임스페이스를 기준으로 조회했다. Promtail이 로그를 Loki로 보내면 Grafana에서 상품 조회나 장바구니처럼 문제가 발생한 기능을 골라 살펴볼 수 있었다. 오류 알림은 Slack으로 받았다.

## 부하 테스트

AWS에서 쓸 인스턴스 사양을 정하기 위해 팀에서 온프레미스 환경에 k6로 부하를 걸었다. 가상 사용자를 500명부터 5,000명까지 늘리며 평균 응답 시간, 500ms 안에 끝난 요청의 비율, 초당 처리 건수(TPS)를 비교했다.

| 사용자 | 평균 응답 | 500ms 이내 | TPS |
|---:|---:|---:|---:|
| 500명 | 13.64ms | 100% | 485 |
| 1,000명 | 26.56ms | 98% | 952 |
| 1,500명 | 26.20ms | 98% | 1,424 |
| 2,000명 | 66.67ms | 95% | 1,824 |
| 2,500명 | 62.46ms | 97% | 2,283 |
| 3,000명 | 111.20ms | 94% | 2,603 |
| 3,500명 | 272.05ms | 80% | 2,611 |
| 4,000명 | 218.34ms | 87% | 3,064 |
| 4,500명 | 486.87ms | 68% | 2,790 |
| 5,000명 | 519.52ms | 62% | 3,039 |

가상 사용자를 4,000명에서 5,000명으로 늘려도 처리량은 초당 3천 건 안팎이었다. 평균 응답 시간은 218ms에서 520ms로 두 배 넘게 늘었다. 500ms 안에 끝난 요청의 비율은 87%에서 62%로 줄었다.

팀은 이 결과를 바탕으로 AWS 인스턴스의 최소 사양을 CPU 4개, 메모리 8GB로 잡았다.

<details class="hama-plans">
<summary>k6 부하 테스트 발표 자료</summary>

![인스턴스 사양 선정을 위해 사용자 수별 요청 건수와 응답 시간을 비교한 팀 발표 표](materials/load-test.png)

</details>

## 노드와 파드 확장 {#node-scaling}

노드 증설 시간은 별도로 측정했다. 팀에서 k6로 부하를 주면서 Karpenter와 Cluster Autoscaler가 노드를 추가하는 데 얼마나 걸리는지 비교했다.

| 동시 접속자 | Karpenter | Cluster Autoscaler |
|---:|---:|---:|
| 2,500명 | 30초 | 1분 40초 |
| 3,000명 | 42초 | 1분 40초 |
| 3,500명 | 45초 | 1분 40초 |
| 4,000명 | 45초 | 2분 30초 |

동시 접속자 4,000명일 때 Karpenter의 노드 증설 시간이 1분 45초 짧았다. 새 파드가 실제 요청을 받으려면 이미지 다운로드와 애플리케이션 시작 시간도 고려해야 한다.

<details class="hama-plans">
<summary>노드 증설 비교 발표 자료</summary>

![Karpenter와 Cluster Autoscaler의 네 가지 부하 조건별 노드 증설 시간](materials/node-scaling.png)

</details>

프런트엔드와 상품 API는 HPA로 파드 수를 조절했다. 두 서비스 모두 CPU 사용률 목표를 60%로 잡았다.

썸네일을 만드는 파드는 대기 중인 사진이 얼마나 쌓였는지에 맞춰 늘리도록 설계했다.

![S3에 사진이 올라오면 SQS에 알림이 쌓이고 KEDA가 썸네일 처리 파드를 늘리는 구조](materials/keda.png "[사진 업로드와 썸네일 생성](materials/keda.png)")
{.hama-keda}

원본 사진이 S3에 올라오면 SQS에 메시지가 쌓인다. KEDA가 이 메시지를 감지하면 0개였던 썸네일 처리 파드가 올라온다. 파드는 사진을 줄여서 원본과 다른 버킷에 저장한다.

## S3 요청 비용

상품 데이터를 옮기는 과정에서 S3 비용이 크게 늘었다. 팀에서 Cost Explorer와 S3 사용 내역을 확인해 보니 객체를 저장하는 비용보다 API 호출에 붙는 요금이 컸다.

데이터를 처리하는 Lambda의 로그를 CloudWatch에 남기고, 과다 호출을 감지하면 EventBridge가 알림용 Lambda를 실행해 Slack으로 보내도록 구성했다.

![S3를 사용하는 데이터 처리 함수의 로그에서 과다 호출을 감지해 Slack으로 알리는 구성](materials/s3-alert.png "[S3 요청 알림](materials/s3-alert.png)")

## 백업 계획

MongoDB 복제본 중 하나를 백업 전용으로 두고, 애플리케이션에서 들어오는 읽기 요청은 다른 복제본이 처리하도록 설계했다. 백업에는 Percona Backup for MongoDB를 사용하기로 했다.

![MongoDB, 컨테이너 이미지, Valkey 백업을 S3에 저장하고 장기 보관하는 계획](materials/backup.png "[온프레미스 백업 계획](materials/backup.png)")

MongoDB 전체 데이터는 매주, 상품과 후기처럼 자주 바뀌는 데이터는 매일 백업하기로 했다. 백업 파일은 S3에 보관하다가 90일이 지나면 Glacier로 옮기는 계획이었다.

AWS에서는 장바구니와 후기, 예산 등 DynamoDB에 저장한 데이터에 시점 복구(PITR)를 적용하는 계획을 세웠다. GitLab Runner와 SonarQube 서버의 EBS 볼륨은 AWS Backup으로, 쿠버네티스 리소스와 영구 볼륨은 Velero로 백업하도록 나눴다.

## 서비스별 접근 권한

클러스터에서 작업하는 팀원의 권한은 Kubernetes RBAC로 관리했다. 개발자에게는 담당 서비스의 네임스페이스에서 역할을 연결하고 운영 담당자에게는 클러스터 단위의 역할을 연결했다. 팀에서 정한 통신 규칙은 네임스페이스가 생길 때 Kyverno가 NetworkPolicy를 만들도록 구성했다.

서비스 사이에는 Istio를 사용했다. 인증 서비스에는 평문 통신과 mTLS를 모두 허용하는 [`PERMISSIVE` 모드](https://istio.io/latest/docs/reference/config/security/peer_authentication/)를 설정했다. Valkey에 접근할 수 있는 네임스페이스는 별도의 인가 정책으로 지정했다.

영수증 인식 API는 Bedrock을 호출하고, 클릭 수집 API는 S3에 데이터를 쓴다. 각 서비스에 필요한 권한만 주기 위해 쿠버네티스 서비스 계정에 IAM 역할을 연결하는 IRSA를 적용하려 했다. 다만 프로젝트가 끝날 때까지 모든 서비스에 적용하지는 못했다.
