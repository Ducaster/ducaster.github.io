---
title: "OpenVPN"
date: '2024-09-06T00:00:00+09:00'
summary: "Rocky Linux에 OpenVPN을 설치하고 인증서 설정과 연결 점검 과정을 워크북에 담았다."
description: "Rocky Linux에서 OpenVPN 서버와 클라이언트를 구성하고 인증서 기반 접속을 확인했다. 설치와 문제 해결 과정을 워크북으로 작성했다."
tags: ["Rocky Linux", "OpenVPN", "인증서"]
showCards: true
showDate: false
showAuthor: false
showPagination: false
showBreadcrumbs: true
showTableOfContents: true
---

**2024년 8~9월**　4인 팀

재택근무 중 사내 서버에 접속해야 하는 상황을 가정하고 Rocky Linux에 OpenVPN 서버를 구축했다. 나는 OpenVPN 설치와 워크북 작성을 맡았다. 클라이언트는 Linux와 Windows 두 환경에서 준비했다.

## 인증서 설정

서버와 클라이언트가 같은 인증 기관(CA)에서 발급한 인증서로 [서로를 검증](https://openvpn.net/community-docs/setting-up-your-own-certificate-authority--ca--and-generating-certificates-and-keys-for-an-openvpn-server-and-multiple-clients/)하도록 설정했다.

| 장비 | 공통 파일 | 장비별 파일 |
|---|---|---|
| VPN 서버 | CA 인증서 | 서버 인증서, 서버 개인 키 |
| 클라이언트 | CA 인증서 | 클라이언트 인증서, 클라이언트 개인 키 |

## Linux와 Windows 클라이언트

Linux에서는 클라이언트 설정 파일에 인증서와 키의 경로를 지정하고 OpenVPN을 실행했다. Windows에서는 별도 클라이언트 인증서를 발급하고 접속 설정을 `.ovpn` 파일로 만들어 OpenVPN GUI에서 불러왔다.

## 연결 확인

터널이 열린 뒤 Linux 클라이언트에서 서버의 VPN 주소로 ping을 보냈다. 다섯 번 모두 응답이 돌아왔다.

![터널을 통해 전송한 패킷 5개에 모두 응답이 돌아온 터미널 화면](tunnel-ping.png "Linux 클라이언트에서 서버의 VPN 주소로 통신 확인")

워크북에는 인증서 발급부터 Linux와 Windows에서 접속하는 과정까지 정리했다.