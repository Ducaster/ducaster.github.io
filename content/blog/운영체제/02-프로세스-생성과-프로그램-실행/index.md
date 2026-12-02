---
title: 프로세스 생성과 프로그램 실행
date: '2024-02-17T20:00:00+09:00'
lastmod: '2026-12-02T15:22:05+09:00'
categories:
- 운영체제
tags:
- 프로세스
- fork
- exec
series:
- 운영체제
series_order: 2
---

셸에서 프로그램 하나를 실행하면 셸 자신은 없어질까. 보통은 명령이 끝난 뒤 같은 셸에서 다음 명령을 받는다. 새 일을 맡을 실행 주체를 만드는 것과 그 주체가 실행할 프로그램을 바꾸는 것을 구분하면 이 동작이 보인다.

## 디스크에 있는 프로그램과 실행 중인 프로세스

**프로그램**은 실행할 코드와 데이터다. **프로세스**는 운영체제가 그 프로그램을 실행하며 관리하는 주소 공간, 열린 파일, 실행 상태 등을 가진다. 같은 실행 파일을 두 번 실행할 수 있으니 파일 이름만으로 둘을 구별할 수 없다. 운영체제는 실행 중인 프로세스에 PID를 부여한다.

POSIX 셸의 외부 명령 실행을 단순화하면 세 동작이 남는다. `fork`로 자식을 만들고, 자식에서 `exec` 계열 호출로 실행 이미지를 교체하고, 부모는 `waitpid`로 자식 종료 상태를 회수한다. 실제 셸은 상황에 따라 posix_spawn이나 다른 최적화를 사용할 수 있다. [fork(2)](https://man7.org/linux/man-pages/man2/fork.2.html) · [execve(2)](https://man7.org/linux/man-pages/man2/execve.2.html)

![부모와 자식의 경로가 fork에서 갈라지고 wait에서 종료 상태를 회수하는 과정](./attachments/o02.svg)

## 갈림길에서 반환값 읽기

~~~python
import os
import sys

pid = os.fork()
if pid == 0:
    os.execl(sys.executable, sys.executable, "-c", "raise SystemExit(7)")
else:
    child, status = os.waitpid(pid, 0)
    print(child == pid, os.waitstatus_to_exitcode(status))
~~~

POSIX 환경의 이 예에서는 `True 7`이 나온다. 자식이 보는 fork 반환값은 0이고 부모가 보는 값은 새 자식의 PID다. 자식이 exec에 성공하면 같은 PID로 새 Python 프로그램을 실행한다. exec 다음 줄로 돌아와 옛 프로그램을 이어가는 것이 아니다. 부모는 자식이 어느 CPU에서 먼저 달렸는지 몰라도 그 PID를 지정해 종료 코드를 얻을 수 있다.

사무실에서 일을 나눌 때 fork는 담당자를 한 명 더 배정하는 일, exec는 그 담당자에게 새 작업 지시서를 건네는 일에 가깝다. 담당자가 바뀌지 않았으므로 exec 후에도 PID는 이어진다. 반면 작업 지시서의 내용에 해당하는 코드와 메모리 내용은 바뀐다.

## 셸이 결과를 알게 되는 시각

자식이 끝나도 부모가 아직 종료 상태를 읽지 않았다면 커널은 그 상태를 잠시 보관한다. 이를 좀비 상태라고 한다. 이미 일을 끝낸 자식이 CPU를 계속 점유한다는 뜻은 아니다. 부모가 기다리면서 상태를 회수하는 일과 자식이 살아서 일하는 시간을 구분해야 한다.

파일 디스크립터도 관심거리다. fork 뒤 부모와 자식은 각자의 번호표를 가지지만 같은 열린 파일 설명을 참조할 수 있다. exec할 때 닫도록 설정한 번호는 새 프로그램에 넘어가지 않는다. 명령의 표준 출력을 바꾸고도 PID와 종료 코드를 추적할 수 있는 바탕이다. [waitpid(2)](https://man7.org/linux/man-pages/man2/waitpid.2.html)

[프로세스 생성·종료 상태 재현 예제](https://ducaster.github.io/downloads/os-labs/observe.py)

[『Operating System Concepts』 10판 3장 · 저자 자료](https://www.os-book.com/OS10/slide-dir/index.html)
