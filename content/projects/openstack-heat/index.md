---
title: "OpenStack Heat 스택 출력값 조회"
date: '2023-10-07T00:00:00+09:00'
summary: "2023년 7월~10월 · 오픈소스 컨트리뷰션 아카데미에서 Heat의 스택 출력값을 Python SDK로 조회하는 기능을 개발했다."
description: "OpenStack CLI에서 스택 출력값을 조회하는 코드를 따라가며 Python SDK에 목록 조회 기능을 구현한 과정. 예제 스택에서 출력 키를 골라 요청 경로와 반환값을 비교할 수 있다."
showCards: true
showDate: false
showAuthor: false
showPagination: false
showTableOfContents: false
showRelatedContent: false
showBreadcrumbs: true
outputsDemo:
  - key: web_ip
    description: 웹 서버 IP 주소
    value: "192.0.2.24"
  - key: web_url
    description: 서비스 접속 주소
    value: "https://web.example.org"
---

**오픈소스 컨트리뷰션 아카데미** · <span style="white-space:nowrap">2023.07~10</span>

OpenStack 팀에서 Heat의 **스택 출력 목록 조회와 개별 값 조회**를 맡았다. CLI의 `stack output list`와 `stack output show`에 해당하는 기능을 Python에서 쓸 수 있도록 `openstacksdk`에 코드를 작성했다.

Heat는 서버와 네트워크 같은 자원을 스택으로 묶어 배포한다. 배포를 마친 뒤 다른 프로그램에 넘겨줄 값은 템플릿의 `outputs`에 정의한다. 새로 만든 웹 서버의 IP 주소가 한 예다.

## 서버의 IP 주소를 읽으려면

`demo` 스택의 출력 목록에는 각 항목의 키와 설명만 나온다. 아래에서 `web_ip`를 펼치면 IP 주소를 읽는 명령과 그 결과를 볼 수 있다.

{{< heat-outputs >}}

## CLI 명령이 API 요청이 되기까지

NHN Cloud 인스턴스에 DevStack을 설치하고 로컬 PyCharm에서 연결했다. 아카데미 초반에는 [OpenDev 샌드박스에 변경 사항을 올려](https://review.opendev.org/c/opendev/sandbox/+/888597) 코드 리뷰를 요청하는 절차를 익혔다.

처음에는 명령어를 입력하면 어떤 Python 코드가 실행되는지부터 확인했다. `python-openstackclient`와 `osc-lib`를 설치하고 `setup.cfg`에서 명령 이름에 연결된 클래스를 찾았다. 기존 명령을 수정해 보고 새 명령을 등록해 출력도 확인했다.

Heat의 CLI 플러그인 `python-heatclient`에서도 같은 방식으로 목록 조회 코드를 찾았다. `OutputListStack` 클래스는 스택 이름이나 ID를 받아 `client.stacks.output_list()`를 호출한다. 클라이언트가 응답 본문을 돌려주면 CLI가 그 안에서 `outputs` 배열을 꺼내 표로 보여준다.

## SDK에 작성한 목록 조회 코드

당시 결과보고서에 남긴 코드다. 스택 객체의 이름과 ID로 요청 경로를 만들고, 세션을 통해 GET 요청을 보냈다. 응답에서 어떤 필드를 꺼낼지는 호출하는 쪽에서 정할 수 있도록 JSON 본문 전체를 반환했다.

```python
def output_list(self, session):
    url = utils.urljoin(
        self.base_path,
        self.name,
        self._get_id(self),
        'outputs'
    )
    resp = session.get(url)
    return resp.json()
```

두 요청에서 달라지는 부분은 **경로 끝의 키와 응답 구조**다. 목록 조회의 `/outputs` 경로 뒤에 `web_ip`를 붙이면 응답에 `output` 객체가 하나 온다. 여기서 `body["output"]["output_value"]`를 읽으면 예시의 IP 주소 `192.0.2.24`를 얻는다. 키를 이미 알고 있다면 목록 조회를 건너뛸 수 있다.

## 두 요청을 로컬에서 확인하기

당시 코드를 바탕으로 목록 조회와 개별 조회를 비교하는 예제를 새로 만들었다. Python 표준 라이브러리로 응답을 흉내 내기 때문에 OpenStack 계정 없이 실행할 수 있다.

<a href="/downloads/openstack-heat/heat_outputs.py" download>Python 예제 내려받기</a>

```sh
python3 heat_outputs.py
```

실행하면 세 가지 테스트가 요청 경로와 응답 처리를 확인한다.

- **목록 조회**　`web_ip`와 `web_url` 두 키를 값 없이 받는다.
- **개별 조회**　선택한 키를 요청 경로에 붙이고 응답에서 IP 주소나 접속 주소를 읽는다.
- **출력이 없는 스택**　`outputs`에 빈 배열이 들어온다.

[Heat CLI 명령어](https://docs.openstack.org/python-heatclient/2023.2/cli/stack.html#outputs) · [Heat API 요청과 응답](https://docs.openstack.org/api-ref/orchestration/v1/#stack-outputs)
