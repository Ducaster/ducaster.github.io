---
title: 블록 장치에서 파일시스템까지의 용량 구성
date: '2022-10-14T20:00:00+09:00'
categories:
- 하드웨어
tags:
- 스토리지
- LVM
- 파일시스템
series:
- 하드웨어
series_order: 10
---

가상 디스크를 100GiB에서 200GiB로 늘렸는데 `df -h /data`는 여전히 약 100GiB 규모다. 이때 `lsblk`에 표시된 200GiB와 `df`에 표시된 값은 각 명령의 기준에서 둘 다 맞을 수 있다. 한쪽은 디스크와 그 자식 장치의 크기, 다른 쪽은 마운트된 파일시스템이 관리하는 공간을 보여 주기 때문이다.

## 파일 하나가 놓이는 층

**블록 장치**는 일정 크기의 블록 단위로 읽고 쓰는 저장 공간이다. 디스크 전체를 쓸 수도 있고 **파티션**으로 경계를 나눌 수도 있다. **LVM**을 쓰는 경우 파티션 등을 물리 볼륨(PV)으로 등록하고, 볼륨 그룹(VG)이라는 풀에 모은 뒤 그 안에서 논리 볼륨(LV)을 할당한다. 그 LV 위에 파일과 디렉터리를 관리하는 **파일시스템**을 만들고 `/data` 같은 경로에 마운트한다. 모든 시스템이 이 단계를 전부 거치는 것은 아니다.

![같은 디스크에서 어느 층까지 용량 증가가 반영됐는지 비교하는 그림](./attachments/h10-layers.svg)

건물 부지를 넓혀도 기존 창고의 벽과 선반이 자동으로 늘지는 않는다. 파일시스템 입장에서 쓸 수 있는 공간은 바로 아래 장치가 내준 범위 안이다. 디스크 맨 끝에 새 공간이 생겼더라도 중간 층이 그 공간을 아직 포함하지 않으면 파일시스템에는 닿지 않는다.

## 아래에서 위로 크기 읽기

~~~text
$ lsblk -o NAME,TYPE,SIZE,MOUNTPOINTS
sdb              disk  200G
└─sdb1           part  100G
  └─vgdata-data  lvm    96G /data

$ findmnt -n -o SOURCE,FSTYPE,TARGET /data
/dev/mapper/vgdata-data ext4 /data
~~~

이 예에서는 게스트가 디스크의 새 크기를 이미 본다. 그러나 `sdb1`은 아직 100G다. 지금 보이는 100G 차이가 VG의 남은 공간이라고 가정할 수 없다. `pvs`로 PV의 대상과 크기를 보고, `vgs`에서 풀의 여유 공간인 `VFree`, `lvs`에서 개별 LV 크기를 차례로 본다. 예를 들어 VG에 4G만 남아 있다면 그 시점에 기존 풀에서 바로 더 내줄 수 있는 양도 그 정도다. [RHEL 8 논리 볼륨 구성 문서](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/8/html/configuring_and_managing_logical_volumes/index)

다른 서버에서는 디스크·파티션·PV·LV가 모두 커졌는데도 `df`가 그대로일 수 있다. 그 경우 처음 멈춘 층은 파일시스템이다. ext4와 XFS는 확장 절차와 지원 조건이 다르므로 `findmnt`로 확인한 유형이 중요하다. 반대로 `df /data`의 원본이 예상한 LV가 아니라 루트 볼륨이라면, 용량 확장보다 먼저 `/data`에 원래 파일시스템이 마운트됐는지 볼 일이다.

단위와 메타데이터 때문에 맨 아래 수치와 맨 위 수치가 바이트까지 같지는 않다. 비교 목적은 200G와 100G처럼 **처음 크게 갈라지는 경계**를 찾는 것이다. 실제 크기를 바꾸기 전에도 `lsblk`, `findmnt`, `pvs`, `vgs`, `lvs`, `df`의 읽기 결과만으로 그 경계까지는 좁힐 수 있다. [Ubuntu 22.04 findmnt 매뉴얼](https://manpages.ubuntu.com/manpages/jammy/man8/findmnt.8.html)
