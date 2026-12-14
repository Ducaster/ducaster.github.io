---
title: 스토리지 장치의 연결 방식과 식별
date: '2022-10-11T20:00:00+09:00'
categories:
- 하드웨어
tags:
- 스토리지
- SATA
- SAS
- NVMe
series:
- 하드웨어
series_order: 9
---

서버 A에 꽂을 SSD 두 개가 모두 길이 80mm인 M.2 카드라고 하자. 빈 슬롯에 들어갈 만큼 작다는 것만으로 둘 다 인식된다고 장담할 수 없다. 드라이브 사양표에서는 ‘어디에 맞는가’와 ‘어떤 방식으로 명령을 받는가’를 다른 줄에서 읽어야 한다.

## 모양, 연결, 명령을 나눠 읽기

**M.2**는 작은 카드의 치수와 커넥터 등을 정하는 규격이다. 흔히 보는 2280에서 22와 80은 폭과 길이(mm)다. M.2 SSD에는 SATA로 통신하는 제품과 PCIe를 통해 NVMe 명령을 쓰는 제품이 있다. 홈 위치는 중요한 단서지만 보드가 실제로 어느 신호를 연결해 두었는지는 모델 문서를 봐야 한다.

![왼쪽 M.2 SATA SSD와 오른쪽 M.2 NVMe SSD의 실제 비교](./attachments/m2-interface.jpg)

*왼쪽은 M.2 SATA, 오른쪽은 M.2 NVMe의 예다. 두 카드의 아래쪽 접점과 홈을 비교할 수 있다. [사진 · ガラパリ, 2021](https://commons.wikimedia.org/wiki/File:M2_SATA_M2_NVMe_compare.png), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).*

**SATA**와 **SAS**는 저장 장치를 연결하는 서로 다른 계열의 인터페이스다. SAS 컨트롤러가 SATA 디스크를 지원하는 구성은 있지만 어느 방향으로든 호환되는 것은 아니다. 서버 앞에서 같은 크기의 운반틀에 들어가는 드라이브도 백플레인(베이 뒤쪽의 연결 기판), 컨트롤러, 케이블 구성이 맞아야 인식된다. **NVMe**는 호스트가 저장 장치에 명령을 보내고 처리 결과를 받는 방식을 정한 규격이다. 서버 안에서는 주로 PCIe를 쓰며, M.2 카드뿐 아니라 U.2 형태의 드라이브도 있다.

## 리눅스에서 장치와 베이 연결하기

~~~text
$ lsblk -d -o NAME,TRAN,SIZE,MODEL,SERIAL
NAME       TRAN   SIZE MODEL       SERIAL
sda        sata   447G SATA-SSD    LAB-S001
nvme0n1    nvme   894G NVMe-SSD    LAB-N002
~~~

모델과 일련번호는 설명용이다. `nvme0n1`의 `n1`은 네임스페이스다. NVMe 컨트롤러가 내놓은 논리 저장 공간으로, 파티션 `nvme0n1p1`과 층이 다르다. NVMe 장치는 `nvme list`로도 컨트롤러 모델과 네임스페이스를 대조할 수 있다. `sdX`라는 이름만 보고 물리 SATA 디스크라고 결정하면 안 된다. SAS와 가상 디스크, RAID 컨트롤러가 내놓은 논리 디스크도 그렇게 보일 수 있다. TRAN이나 SERIAL 열이 비어 있는 환경도 있다. [lsblk](https://manpages.ubuntu.com/manpages/jammy/man8/lsblk.8.html) · [nvme list](https://manpages.ubuntu.com/manpages/jammy/man1/nvme-list.1.html)

![장치 파일, 컨트롤러의 식별자, 실제 베이까지 대조하는 예](./attachments/h09-identify.svg)

교체 대상이 ‘A의 2번 드라이브’라고만 전달되면 OS의 두 번째 행인지 랙 앞면의 2번 베이인지 알 수 없다. 먼저 서비스가 쓰는 볼륨에서 출발해 그 아래 블록 장치를 찾는다. RAID가 물리 디스크를 가리고 있으면 컨트롤러의 인벤토리에서 논리 드라이브의 구성원을 본다. 그다음 장치 일련번호를 베이 번호와 맞추고, 지원되는 장비에서는 식별 LED로 위치를 교차 확인한다.

같은 크기의 택배 상자에 들어간다는 사실과 상자 안 물건의 모델·일련번호가 맞다는 사실은 다르다. M.2라는 표기는 첫 번째 질문에 가깝고, 서버에서 특정 드라이브를 식별하는 일은 두 번째 질문까지 답해야 끝난다.
