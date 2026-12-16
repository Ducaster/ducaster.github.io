---
title: "OpenStack Python SDK 기여"
date: '2023-10-07T00:00:00+09:00'
summary: "2023년 7월~10월 · 오픈소스 컨트리뷰션 아카데미에서 Heat CLI의 스택 출력 목록 조회와 개별 값 조회 기능을 openstacksdk에 구현했다."
description: "OpenStack Python SDK에 Heat의 스택 출력값 조회 기능을 구현한 과정. python-heatclient의 요청 경로를 따라가며 스택 객체에 작성한 코드와 당시 개발 화면을 담았다."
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

2023년 7월부터 10월까지 오픈소스 컨트리뷰션 아카데미의 OpenStack 팀에서 활동했다. 나는 Heat의 두 명령, `stack output list`와 `stack output show`에 해당하는 기능을 **Python SDK인 `openstacksdk`에 구현**하는 일을 맡았다.

Heat는 서버와 네트워크 같은 자원을 스택으로 묶어 배포한다. 배포가 끝나면 새로 만든 서버의 IP 주소 같은 값을 스택의 출력값으로 읽을 수 있다. 당시 CLI에서는 출력 항목을 나열하거나 키 하나를 골라 값을 조회할 수 있었지만, [SDK](https://docs.openstack.org/openstacksdk/2023.2/user/proxies/orchestration.html)에는 이 두 작업을 따로 호출할 메서드가 없었다.

## 스택 객체에 작성한 조회 코드

기존 Heat 클라이언트는 목록을 조회할 때 스택 이름이나 ID를 인자로 받는다. SDK에서는 스택 객체에 코드를 작성했다. 이 객체에는 이미 이름과 ID가 있었다. 그래서 `output_list()`에는 요청을 보낼 세션만 인자로 넘겼다.

![스택 이름과 ID로 outputs 경로를 만들고 session.get으로 조회하는 output_list 메서드](sdk-output-list.png "2023년 8월 활동보고서 · [내가 작성한 SDK 코드 원본](sdk-output-list.png)")

스택의 기본 경로에 이름과 ID, `outputs`를 차례로 붙여 GET 요청을 보냈다. 응답은 `resp.json()`으로 읽어 그대로 반환했다. 호출하는 쪽에서는 `outputs` 배열에서 키와 설명을 꺼내 쓸 수 있다.

<details class="heat-source">
<summary>캡처 속 Python 코드 펼치기</summary>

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

</details>

## CLI에서 요청 경로를 찾은 과정

처음에는 NHN Cloud 인스턴스에 DevStack을 설치하고 로컬 PyCharm에서 연결했다. `python-openstackclient`와 `osc-lib`를 설치한 뒤 `setup.cfg`에서 명령 이름과 Python 클래스가 어떻게 연결되는지 확인했다. 기존 명령을 수정해 보고 새 명령도 등록해 실행했다.

Heat의 CLI 플러그인인 `python-heatclient`에서는 `OutputListStack` 클래스가 목록 조회를 맡는다. `take_action()`을 따라가니 입력한 스택 이름을 `client.stacks.output_list()`에 넘기고, 응답에서 `outputs`를 꺼내는 부분이 나왔다.

<div class="heat-references">

![stack output list와 stack output show에 넘기는 인자를 정리한 Heat CLI 문서](cli-docs.png "참고한 [Heat CLI 명령어 문서](cli-docs.png)")

![OutputListStack 클래스가 스택 이름이나 ID를 받아 클라이언트의 output_list를 호출하는 코드](heat-cli.png "기존 CLI의 [OutputListStack 클래스](heat-cli.png)")

</div>

클라이언트 쪽에서 두 메서드를 나란히 놓고 보니 요청 경로의 차이가 보였다. `output_list()`의 경로는 `/outputs`에서 끝난다. `output_show()`는 그 뒤에 출력 키를 하나 더 붙인다.

![기존 Heat 클라이언트의 output_list와 output_show 메서드. 개별 조회 경로에는 출력 키가 추가된다.](heat-client.png "참고한 [python-heatclient의 두 메서드](heat-client.png)")

아카데미 초반에는 [OpenDev 샌드박스에 변경 사항을 올려](https://review.opendev.org/c/opendev/sandbox/+/888597) 코드 리뷰를 요청하는 절차도 익혔다.

## 목록과 개별 조회의 차이

예를 들어 웹 서버의 IP 주소가 필요하다고 하자. 목록에는 출력 키와 설명만 들어 있다. 키가 `web_ip`라는 걸 이미 안다면 목록을 거치지 않고 바로 `/outputs/web_ip`로 요청하면 된다. 응답의 `output` 객체에서 `output_value`를 읽으면 그 값이 서버 주소다.

아래에서 키를 펼치면 각 명령에 대응하는 요청 경로와 결과를 볼 수 있다.

{{< heat-outputs >}}

## 로컬에서 실행해 보기

두 요청을 비교할 수 있도록 이 글을 쓰면서 Python 예제를 따로 만들었다. 표준 라이브러리로 Heat의 응답을 흉내 내므로 OpenStack 계정 없이 실행할 수 있다.

<a href="/downloads/openstack-heat/heat_outputs.py" download>Python 예제 내려받기</a>

```sh
python3 heat_outputs.py
```

테스트는 세 가지다. 목록에서 키 두 개를 읽고, 각 키로 IP 주소와 접속 주소를 조회한다. 출력 항목이 없는 스택에서는 빈 목록을 받는지도 확인한다.

[Heat CLI 명령어](https://docs.openstack.org/python-heatclient/2023.2/cli/stack.html#outputs) · [Heat API 요청과 응답](https://docs.openstack.org/api-ref/orchestration/v1/#stack-outputs)
