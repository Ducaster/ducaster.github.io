---
title: 파이프와 프로세스 간 통신
date: '2024-03-22T20:00:00+09:00'
lastmod: '2026-12-02T15:22:05+09:00'
categories:
- 운영체제
tags:
- 파이프
- EOF
- 디스크립터
series:
- 운영체제
series_order: 5
---

`printf 'alpha\nbeta\n' | wc -l`을 실행하면 오른쪽 프로그램은 입력이 몇 줄인지 미리 모른다. 줄을 센 뒤에도 더 올 수 있는지 어떻게 판단할까. 파이프의 끝을 이해하는 데는 파일 번호 자체보다 **누가 아직 쓰기 끝을 열어 두고 있는지**가 더 중요하다.

## 프로세스 사이의 한 방향 통로

**파이프**는 커널이 관리하는 바이트 통로다. 만들면 읽기 끝과 쓰기 끝의 디스크립터를 얻는다. 셸은 명령을 연결할 때 앞 프로그램의 표준 출력을 쓰기 끝으로, 뒤 프로그램의 표준 입력을 읽기 끝으로 연결한다. 보내는 쪽이 한 번에 쓴 크기와 받는 쪽이 한 번에 읽는 크기가 같아야 하는 것은 아니다. [pipe(7)](https://man7.org/linux/man-pages/man7/pipe.7.html)

![데이터가 모두 소비된 뒤에도 남은 쓰기 끝이 EOF를 늦추는 과정](./attachments/o05.svg)

파이프는 크기가 유한하다. 계속 쓰는데 아무도 읽지 않으면 공간이 부족해 쓰기가 기다릴 수 있다. 반대로 빈 파이프에 쓰기 끝이 살아 있으면 블로킹 읽기는 다음 데이터나 쓰기 끝의 종료를 기다린다. 버퍼가 비었고 모든 쓰기 끝이 닫혔을 때 읽기가 0바이트를 반환한다.

## 쓰기 끝을 하나 복제해 보기

~~~python
import os

r, w = os.pipe()
extra = os.dup(w)
os.write(w, b"ok")
os.close(w)
print(os.read(r, 8))
os.set_blocking(r, False)
try:
    os.read(r, 8)
except BlockingIOError:
    print("아직 쓸 수 있는 번호가 남음")
os.close(extra)
print(os.read(r, 8))
os.close(r)
~~~

첫 결과는 `b'ok'`다. 두 번째 시도에서는 `extra`가 여전히 열려 있고 읽을 데이터는 없다. 비블로킹 모드이므로 EOF 대신 ‘지금은 읽을 수 없음’ 예외가 난다. 마지막에는 남은 쓰기 끝도 닫아 `b''`가 나온다. `dup`으로 얻은 번호를 닫는 한 줄만 달라졌는데 읽기의 의미가 달라진다. [dup(2)](https://man7.org/linux/man-pages/man2/dup.2.html)

우체통이 비었다는 사실만으로는 오늘 우편이 다 끝났는지 알 수 없다. 배달할 수 있는 사람이 모두 업무를 마쳤다는 조건도 필요하다. 그래서 셸 파이프가 멈춘 것처럼 보이면 부모와 자식이 불필요한 쓰기 끝을 계속 열어 두고 있지는 않은지 살펴본다. 상속받은 쓰기 끝도 확인한다. 반대로 읽기 끝이 하나도 없어진 파이프에 쓰면 SIGPIPE 또는 EPIPE가 관여한다. 어느 끝이 없어졌는지에 따라 증상이 다르다.

[파이프의 데이터·대기·EOF 재현 예제](https://ducaster.github.io/downloads/os-labs/observe.py)

[『Operating System Concepts』 10판 3장·13장 · 저자 자료](https://www.os-book.com/OS10/slide-dir/index.html)
