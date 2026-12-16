"""Heat 스택 출력 조회 예제. python3 heat_outputs.py 로 실행한다.

2023년 작업을 설명하려고 재구성한 예제다. 실제 서버에 접속하지 않는다.
API 참고: https://docs.openstack.org/api-ref/orchestration/v1/#stack-outputs
"""

import unittest
from unittest.mock import Mock
from urllib.parse import quote


class Stack:
    def __init__(self, name, stack_id):
        self.path = f"/stacks/{quote(name, safe='')}/{stack_id}/outputs"

    def output_list(self, session):
        return session.get(self.path).json()

    def output_show(self, session, key):
        path = self.path + "/" + quote(key, safe="")
        return session.get(path).json()


class StackOutputTest(unittest.TestCase):
    def setUp(self):
        self.stack = Stack("demo", "c98aeabc-4193-4a08-8982-a2d0e5016836")
        self.session = Mock()
        self.path = "/stacks/demo/c98aeabc-4193-4a08-8982-a2d0e5016836/outputs"

    def test_list_keys(self):
        self.session.get.return_value.json.return_value = {
            "outputs": [
                {"output_key": "web_ip", "description": "웹 서버 IP 주소"},
                {"output_key": "web_url", "description": "서비스 접속 주소"},
            ]
        }
        items = self.stack.output_list(self.session)["outputs"]
        self.session.get.assert_called_once_with(self.path)
        self.assertEqual([item["output_key"] for item in items], ["web_ip", "web_url"])
        self.assertTrue(all("output_value" not in item for item in items))

    def test_show_value(self):
        for key, value in (("web_ip", "192.0.2.24"), ("web_url", "https://web.example.org")):
            with self.subTest(key=key):
                self.session.reset_mock()
                self.session.get.return_value.json.return_value = {
                    "output": {"output_key": key, "output_value": value}
                }
                item = self.stack.output_show(self.session, key)["output"]
                self.session.get.assert_called_once_with(f"{self.path}/{key}")
                self.assertEqual(item["output_value"], value)

    def test_empty_list(self):
        self.session.get.return_value.json.return_value = {"outputs": []}
        self.assertEqual(self.stack.output_list(self.session)["outputs"], [])
        self.session.get.assert_called_once_with(self.path)


if __name__ == "__main__":
    unittest.main(verbosity=2)
