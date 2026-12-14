---
title: 파일 이름과 열린 파일의 수명
date: '2024-05-29T20:00:00+09:00'
lastmod: '2026-12-02T15:22:05+09:00'
categories:
- 운영체제
tags:
- inode
- 디스크립터
- unlink
series:
- 운영체제
series_order: 11
---

프로그램이 `report.txt`를 열었다. 다른 프로세스가 그 이름을 지웠는데도 처음 프로그램은 두 줄을 끝까지 읽었다. 이름이 없어진 시점과 열린 파일의 수명이 끝나는 시점이 다르기 때문이다.

## 이름과 열린 참조를 따로 그리기

디렉터리는 이름을 파일시스템의 객체에 연결한다. 유닉스 계열 파일시스템에서 **inode**는 파일의 메타데이터와 데이터 위치를 관리하는 객체다. `open`에 성공하면 프로세스에는 파일 디스크립터가 생기고, 커널 안의 열린 파일 설명을 통해 그 객체에 도달한다. 읽을 때마다 경로 이름을 처음부터 다시 찾지 않는다.

![unlink 전후 이름에서 오는 연결과 열린 파일 디스크립터에서 오는 연결](./attachments/o11.svg)

**하드 링크**는 같은 파일에 이름 하나를 더 붙이는 방법이다. `unlink`는 지정한 이름의 연결을 없앤다. 마지막 이름까지 사라져도 열린 참조가 남아 있으면 데이터가 즉시 폐기되지 않는다. 마지막 참조가 없어져야 저장 공간을 회수할 수 있다. 책의 색인 항목을 지웠어도 이미 책을 들고 있는 사람 손에서 책이 사라지지 않는 것과 비슷하다. [unlink(2)](https://man7.org/linux/man-pages/man2/unlink.2.html)

## 이름으로 다시 열기와 기존 FD로 읽기

~~~python
import os
from pathlib import Path
from tempfile import TemporaryDirectory

with TemporaryDirectory() as d:
    p = Path(d) / "report.txt"
    p.write_bytes(b"alpha\nbeta\n")
    with p.open("rb") as opened:
        before = os.fstat(opened.fileno()).st_ino
        p.unlink()
        print(p.exists(), os.fstat(opened.fileno()).st_ino == before)
        print(opened.read())
~~~

POSIX 파일시스템에서 위 예의 첫 출력은 `False True`다. 경로는 존재하지 않고, 열린 FD에서 확인한 inode 번호는 같다. 두 번째 출력에는 원래 11바이트가 남아 있다. 여기서 같은 이름으로 새 파일을 만들면 그 이름으로 파일을 여는 프로그램은 새 파일을 읽는다. 기존 FD는 계속 옛 파일을 가리킨다. inode 번호는 파일시스템 안의 식별자이고 영구적인 전역 ID는 아니어서, 서로 다른 마운트를 비교할 때는 장치 식별자도 같이 본다.

운영 중 삭제한 로그가 계속 용량을 쓰는 경우가 이 구조와 이어진다. 로그 작성기가 여전히 옛 FD로 쓰고 있다면 이름을 다시 만든 것만으로 작성 대상이 바뀌지 않는다. 리눅스의 `/proc/<PID>/fd`에서 열린 대상과 서비스의 로그 재열기 동작을 확인한다. 이름 삭제, 데이터 삭제, 서비스가 쓰는 위치 변경은 각각 별개의 사건이다. [파일과 디렉터리 인터페이스 · OSTEP](https://pages.cs.wisc.edu/~remzi/OSTEP/file-intro.pdf)

[파일 이름 삭제 후 읽기 예제](https://ducaster.github.io/downloads/os-labs/observe.py)

[『Operating System Concepts』 10판 13~15장 · 저자 자료](https://www.os-book.com/OS10/slide-dir/index.html)
