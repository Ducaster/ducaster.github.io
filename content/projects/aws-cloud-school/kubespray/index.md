---
title: "Kubespray"
date: '2024-12-10T00:00:00+09:00'
summary: "Vagrant와 Kubespray로 가상 머신 11대의 클러스터 구성을 자동화했다."
description: "VirtualBox에 Ubuntu 가상 머신 11대를 만들고 컨트롤 플레인 3대, 워커 5대, 외부 etcd 3대로 나눠 쿠버네티스 클러스터를 구성했다."
tags: ["Kubernetes", "Vagrant", "Kubespray", "etcd"]
showCards: true
showDate: false
showAuthor: false
showPagination: false
showBreadcrumbs: true
showTableOfContents: true
---

**2024년 11월 28일~12월 10일**　4인 팀

가상 머신 11대로 쿠버네티스 클러스터를 구축했다. 나는 Vagrant로 가상 머신을 만들고 Kubespray로 쿠버네티스 설치를 자동화했다. 팀에서 etcd의 Raft 합의 알고리즘을 정리하는 일도 맡았다.

## 클러스터 구성

가상 머신 11대 중 쿠버네티스에 노드로 등록한 건 컨트롤 플레인 3대와 워커 5대였다. 나머지 3대는 클러스터 상태를 저장하는 etcd 전용으로 뒀다.

![컨트롤 플레인 3대, 워커 5대와 별도로 구성한 etcd 3대](topology.svg "가상 머신 11대의 배치도 (구축 내역을 바탕으로 재구성)")

컨트롤 플레인에 etcd를 같이 설치하면 머신 한 대가 멈췄을 때 API 서버와 etcd 멤버를 하나씩 잃는다. 우리 팀은 [etcd를 별도 머신에 두는 방식](https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/ha-topology/)을 택했다. 관리할 머신은 세 대 늘었지만, 컨트롤 플레인 한 대를 내려도 etcd 세 대는 그대로 동작한다.

## 설치 자동화

VirtualBox에서 Ubuntu 22.04 가상 머신 11대를 하나씩 설정하는 대신 Vagrant로 한꺼번에 생성했다.

각 머신의 역할은 [Kubespray 인벤토리](https://github.com/kubernetes-sigs/kubespray/blob/master/docs/ansible/inventory.md)에 지정했다. Ansible 플레이북이 이 목록을 읽고 그룹별로 필요한 구성 요소를 설치한다.

| 인벤토리 그룹 | 대수 | 구성 요소 |
|---|---:|---|
| `kube_control_plane` | 3 | API 서버, 스케줄러, 컨트롤러 매니저 |
| `kube_node` | 5 | 애플리케이션 파드를 실행할 워커 |
| `etcd` | 3 | 클러스터 상태를 저장하는 etcd 멤버 |

## Raft와 정족수

팀 발표에서는 리더와 팔로워 사이에 로그가 복제되는 과정과 리더 선출 방식을 그림으로 설명했다.

![Raft 발표에서 여러 노드가 리더를 중심으로 통신하는 모습을 설명한 그림](raft-election.png "Raft 발표에서 사용한 예시")

etcd에 변경 사항을 기록할 때는 [멤버의 과반](https://etcd.io/docs/v3.5/faq/)이 동의해야 한다. 우리 팀이 구성한 클러스터에서는 etcd 세 대 중 두 대가 필요하다.

세 대 중 한 대가 멈춰도 나머지 두 대가 통신할 수 있으면 변경 사항을 기록할 수 있다. 네 대로 늘리면 세 대가 동의해야 과반이 된다. 동시에 멈춰도 되는 멤버는 여전히 한 대뿐이다.

| 멈춘 머신 | 남은 etcd | 복제본 수 변경 기록 |
|---|---:|---|
| 워커 2대 | 3대 | 가능 |
| 워커 1대와 etcd 1대 | 2대 | 가능 |
| etcd 2대 | 1대 | 불가능 |

복제본 수를 늘리겠다는 요청이 저장돼도 남은 워커에 여유가 없으면 새 파드는 대기한다. [Karpenter 프로젝트](/projects/aws-cloud-school/karpenter/)에서는 이때 노드를 자동으로 추가하도록 구성했다.
