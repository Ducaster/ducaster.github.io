---
title: "Ingress Kitchen"
date: '2025-01-10T00:00:00+09:00'
summary: "GitHub Actions와 Argo CD로 웹과 API의 배포를 분리했다."
description: "자연 명소 검색 서비스의 프런트엔드와 백엔드를 독립적으로 배포하는 프로젝트. Amazon ECR, GitHub Actions, Kustomize, Argo CD를 연결했다."
tags: ["GitHub Actions", "Kustomize", "Argo CD"]
showCards: true
showDate: false
showAuthor: false
showPagination: false
showBreadcrumbs: true
showTableOfContents: true
---

**2025년 1월 6~10일**　팀 프로젝트, 배포 자동화

k-nature는 지도에서 전국의 자연 명소를 찾고 다녀온 곳에 평점과 한줄평을 남기는 웹 앱이다. 지도 화면을 수정할 때 백엔드까지 다시 배포할 필요가 없어서 두 서비스의 배포 과정을 분리했다.

나는 프런트엔드와 백엔드를 따로 빌드하고 배포할 수 있게 GitHub Actions 워크플로를 작성했다. Amazon ECR에 비공개 이미지 저장소를 만들고 쿠버네티스 클러스터에 Argo CD를 설치했다.

## 애플리케이션 구성

사용자가 후기를 남기면 [프런트엔드 서버](https://github.com/Ducaster/ingress-kitchen-front/blob/main/frontend/app.js)가 장소 이름과 주소, 방문 날짜, 평점 등을 클러스터 내부의 백엔드 API로 보낸다. 백엔드는 이 내용을 MongoDB에 저장한다.

목록을 볼 때도 프런트엔드 서버가 백엔드에서 후기를 받아 HTML을 만든다. 브라우저가 직접 접속하는 프런트엔드만 NodePort로 열고 백엔드와 MongoDB는 ClusterIP로 뒀다.

프런트엔드에는 백엔드 API 주소가, 백엔드에는 MongoDB 주소가 필요했다. 주소와 포트는 ConfigMap에 두고 컨테이너가 시작할 때 환경 변수로 읽도록 했다. 접속 주소가 바뀌어도 이미지는 그대로 쓸 수 있다.

## 저장소와 배포 설정

[프런트엔드](https://github.com/Ducaster/ingress-kitchen-front)와 [백엔드](https://github.com/Ducaster/ingress-kitchen-back)는 서로 다른 저장소에서 개발했다. 두 서비스의 배포 설정은 [Kustomize 저장소](https://github.com/Ducaster/ingress-kitchen-kustomize)에 모았다.

프런트엔드, 백엔드, MongoDB의 Deployment를 각각 작성하고 Service와 ConfigMap까지 Kustomize로 묶었다. 이렇게 묶어 두면 어떤 버전의 웹과 API가 함께 배포되는지 한곳에서 확인할 수 있다.

![ConfigMap과 프런트엔드, 백엔드, 데이터베이스, Service 파일을 모은 Kustomization](kustomization.png "배포 저장소의 Kustomize 설정")

![프런트엔드와 백엔드 저장소의 빌드가 각자 이미지를 ECR에 올리고 배포 설정을 갱신하면 Argo CD가 Kubernetes에 반영한다.](delivery.svg)

## 자동 배포

프런트엔드 코드를 수정하면 이미지 빌드부터 배포 설정 변경까지 한 워크플로에서 처리한다.

1. GitHub Actions가 프런트엔드 이미지를 빌드하고 버전 태그를 붙여 ECR에 올린다.
2. 같은 워크플로가 배포 저장소에서 프런트엔드의 이미지 태그를 갱신한다.
3. Argo CD가 변경된 설정을 반영하면 쿠버네티스가 프런트엔드 파드를 교체한다. 백엔드와 MongoDB는 계속 같은 버전으로 동작한다.

## Argo CD 동기화

Argo CD에서 배포 저장소의 `main` 브랜치와 `kustomize` 디렉터리를 연결했다. 프런트엔드, 백엔드, 데이터베이스는 네임스페이스를 나누되 하나의 애플리케이션으로 묶었다.

![Argo CD의 INGRESS-KITCHEN-APP에서 세 네임스페이스와 배포 저장소, Synced 상태가 보이는 화면](argo-sync.png "Argo CD에서 확인한 배포 설정과 동기화 상태")

Argo CD가 [배포 설정을 클러스터에 반영](https://argo-cd.readthedocs.io/en/stable/user-guide/auto_sync/)하면 두 상태가 일치할 때 `Synced`로 표시된다. 새 버전이 요청을 받을 준비가 됐는지는 파드의 준비 상태로 따로 확인할 수 있다.
