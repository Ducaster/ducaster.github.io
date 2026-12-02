"""Kubernetes 진단 기록 읽기. Python 3 표준 라이브러리만 사용한다.
모델/API 호출은 하지 않는다. 입력과 기대 라벨은 교육용 고정 사례다.
"""
import json
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

UID = "p4"
event = {"uid": UID, "observed_at": 98, "reason": "FailedScheduling", "message": "2 Insufficient cpu"}
cases = [
    ({"phase": "Running", "events": []}, "running"),
    ({"phase": "Pending", "scheduled": False, "lookup": "ok", "events": [event]}, "cpu_request"),
    ({"phase": "Pending", "lookup": "forbidden", "events": []}, "forbidden"),
    ({"phase": "Pending", "scheduled": False, "lookup": "ok", "events": [dict(event, uid="older-pod")]}, "unknown"),
]


def diagnose(obs):
    if obs["phase"] == "Running":
        return "running"
    if obs.get("lookup") == "forbidden":
        return "forbidden"
    if obs.get("lookup") == "ok" and obs.get("scheduled") is False:
        for entry in obs["events"]:
            if (entry["uid"] == UID and entry["reason"] == "FailedScheduling"
                    and 0 <= 100-entry["observed_at"] <= 10
                    and "Insufficient cpu" in entry["message"]):
                return "cpu_request"
    return "unknown"


def replay():
    db = sqlite3.connect(":memory:")
    try:
        db.execute("CREATE TABLE jobs (tenant TEXT, task TEXT, attempt INTEGER, answer TEXT,"
                   " PRIMARY KEY (tenant, task))")
        for _ in range(2):
            db.execute("INSERT OR IGNORE INTO jobs VALUES (?, ?, 1, NULL)", ("lab", "d-7"))
        db.execute("UPDATE jobs SET attempt=2 WHERE tenant='lab' AND task='d-7' AND attempt=1")
        stale = db.execute("UPDATE jobs SET answer='old' WHERE tenant='lab' AND task='d-7' AND attempt=1")
        assert stale.rowcount == 0
        assert db.execute("SELECT COUNT(*) FROM jobs").fetchone()[0] == 1
        return "one job row / stale attempt rejected"
    finally:
        db.close()


def sample_loop(obs):
    """A locally scripted tool selector, not an LLM. Only the fixed fixture is readable."""
    trace = []
    for tool in ("get_job", "list_job_pods", "get_events"):
        trace.append(tool)
        if tool == "list_job_pods" and obs["phase"] == "Running":
            break
    return trace + ["finish"], diagnose(obs)


def reopen():
    # A new interpreter with the same work directory. This is NOT a runtime snapshot.
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "findings.json").write_text('{"counter":2}')
        cmd = "import json; counter=0; print(counter, json.load(open('findings.json'))['counter'])"
        return subprocess.check_output([sys.executable, "-c", cmd], cwd=tmp, text=True).strip()


if __name__ == "__main__":
    for i, (obs, expected) in enumerate(cases, 1):
        actual = diagnose(obs)
        assert actual == expected
        print("case", i, json.dumps(obs, ensure_ascii=False), "=>", actual)
    for name, rule in [("CPU only", lambda _: "cpu_request"), ("unknown only", lambda _: "unknown"),
                       ("with evidence", diagnose)]:
        score = sum(rule(obs) == expected for obs, expected in cases)
        print(name, f"{score}/{len(cases)}")
    assert diagnose({"phase":"Pending","scheduled":False,"lookup":"ok",
                     "events":[dict(event, observed_at=1)]}) == "unknown"
    print("scripted tools:", sample_loop(cases[1][0]))
    result = reopen()
    assert result == "0 2"
    print("fresh process / retained file:", result)
    print(replay())
    for workers in (1, 2, 6):
        slots = min(workers, 2)
        finish = [2 * (i // slots + 1) for i in range(6)]
        print("workers", workers, "finish", finish)
