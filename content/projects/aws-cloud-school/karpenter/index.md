---
title: "Karpenter"
date: '2024-11-24T00:00:00+09:00'
summary: "EKS에 워크로드를 배포해 Karpenter가 노드를 추가하는 과정을 확인했다."
description: "CloudFormation으로 EKS 클러스터를 만들고 Karpenter를 설치했다. 파드가 요청한 CPU와 메모리에 따라 노드가 추가되는 동작을 확인했다."
tags: ["Amazon EKS", "Karpenter", "CloudFormation"]
showCards: true
showDate: false
showAuthor: false
showPagination: false
showBreadcrumbs: true
showTableOfContents: true
---

**2024년 11월**　개인 프로젝트, 2일

애플리케이션의 복제본 수를 늘려도 파드를 배치할 자리가 없으면 새 복제본은 대기한다. 이때 Karpenter가 필요한 노드를 추가하도록 EKS 환경을 구성했다.

## EKS 구성

CloudFormation으로 EKS 클러스터를 만들고 Karpenter를 설치했다. 워크로드를 배포하면서 노드가 늘어나는 과정과 자원 사용량을 확인했다.

![관리형 노드 그룹과 두 가용 영역에 걸친 Karpenter NodePool의 배치 예시](nodepool.png "주제 발표에서 다룬 EKS 노드 구성 예시")

발표에서 다룬 구성은 시스템 파드와 애플리케이션 파드가 쓸 노드를 구분한다. Karpenter 자체는 관리형 노드 그룹에서 실행하고 애플리케이션을 위한 노드는 NodePool에 지정한 조건에 맞춰 추가한다. 관리형 노드 그룹에 컨트롤러가 떠 있으면 애플리케이션용 노드가 한 대도 없을 때도 노드를 추가할 수 있다.

## 리소스 요청과 파드 배치

파드 하나가 요청한 자원은 한 노드에서 모두 할당할 수 있어야 한다. 예를 들어 두 노드에 CPU가 0.6코어씩 남아 있으면 합계는 1.2코어지만, 1코어를 요청한 파드는 어느 쪽에도 들어갈 수 없다.

![노드마다 600m씩 남은 상태에서 1000m 파드 하나와 500m 파드 두 개를 비교한 그림](requests.svg)

같은 1코어라도 0.5코어(`500m`)씩 요청하는 파드 두 개라면 노드마다 하나씩 배치할 수 있다.

스케줄러는 기존 파드들이 요청해 둔 CPU를 빼고 남은 양을 계산한다. 이미 요청해 둔 양이 크면 실제 CPU 사용률이 낮아도 새 파드가 들어갈 자리가 부족할 수 있다.

## 노드 확장

기존 노드에 파드를 배치할 수 없으면 Karpenter가 [파드의 리소스 요청과 배치 조건](https://karpenter.sh/docs/concepts/scheduling/)을 읽는다. 허용된 인스턴스 유형 중 조건에 맞는 것을 골라 AWS에 생성을 요청한다.

AWS에서 인스턴스가 뜬 뒤 [EKS 클러스터에 노드로 등록](https://karpenter.sh/docs/concepts/nodeclaims/)되고 파드를 받을 준비가 끝나면, 쿠버네티스 스케줄러가 대기 중인 파드를 배치할 수 있다.

이후 팀 프로젝트인 HAMA에서는 k6로 부하를 주고 [Karpenter와 Cluster Autoscaler의 노드 증설 시간](/projects/aws-cloud-school/hama/#node-scaling)을 비교했다.
