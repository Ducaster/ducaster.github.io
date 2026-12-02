"""운영체제 관찰 예제. 비관리자 POSIX 환경의 Python 3.9+에서 실행.
임시 파일만 사용한다. 전원 장애·디스크 복구·VM을 모사하지 않는다.
"""
import os
import sys
import threading
import tempfile
from pathlib import Path


def child_status():
    pid = os.fork()
    if pid == 0:
        try:
            os.execl(sys.executable, sys.executable, "-c", "raise SystemExit(7)")
        finally:
            os._exit(127)
    child, status = os.waitpid(pid, 0)
    assert child == pid and os.waitstatus_to_exitcode(status) == 7
    print("fork / exec / wait: exit 7")


def process_view():
    data = bytearray(b"alpha")
    r, w = os.pipe()
    pid = os.fork()
    if pid == 0:
        try:
            os.close(r)
            data[:] = b"beta"
            os.write(w, data)
        finally:
            os._exit(0)
    os.close(w)
    try:
        val = os.read(r, 32)
    finally:
        os.close(r)
        os.waitpid(pid, 0)
    assert val == b"beta" and data == b"alpha"
    print("process views: parent alpha / child beta")


def pipe_ends():
    r, w = os.pipe()
    spare = os.dup(w)
    try:
        os.write(w, b"ok")
        os.close(w)
        assert os.read(r, 8) == b"ok"
        os.set_blocking(r, False)
        try:
            os.read(r, 8)
        except BlockingIOError:
            pass
        else:
            raise AssertionError("expected EAGAIN")
        os.close(spare)
        spare = None
        assert os.read(r, 8) == b""
    finally:
        os.close(r)
        if spare is not None:
            os.close(spare)
    print("pipe: data / EAGAIN / EOF")


def counter():
    both_read = threading.Barrier(2)
    value = [0]
    def stale_update():
        old = value[0]
        both_read.wait(timeout=5)
        value[0] = old + 1
    def run(fn):
        ts = [threading.Thread(target=fn) for _ in range(2)]
        for t in ts: t.start()
        for t in ts: t.join()
    run(stale_update)
    assert value == [1]
    lock = threading.Lock()
    value[:] = [0]
    def protected_update():
        with lock:
            value[0] += 1
    run(protected_update)
    assert value == [2]
    print("counter: stale reads 1 / protected 2")


def files(root):
    p = root / "report.txt"
    p.write_bytes(b"alpha\nbeta\n")
    with p.open("rb") as old:
        inode = os.fstat(old.fileno()).st_ino
        p.unlink()
        assert not p.exists() and old.read() == b"alpha\nbeta\n"
        assert os.fstat(old.fileno()).st_ino == inode
    p.write_bytes(b"v1")
    with p.open("rb") as old:
        new = root / "report.new"
        with new.open("wb") as f:
            f.write(b"v2"); f.flush(); os.fsync(f.fileno())
        os.replace(new, p)
        assert old.read() == b"v1" and p.read_bytes() == b"v2"
    print("unlink: old fd reads 11 bytes / rename: old=v1 new=v2")
    if os.geteuid() == 0:
        print("directory search: skipped for root"); return
    team = root / "team"
    team.mkdir(mode=0o700)
    inside = team / "report.txt"
    inside.write_bytes(b"ok")
    inside.chmod(0o644)
    try:
        team.chmod(0o600)
        try:
            inside.read_bytes()
        except PermissionError:
            pass
        else:
            print("directory search: extra privilege or filesystem semantics; not reproduced")
            return
    finally:
        team.chmod(0o700)
    assert inside.read_bytes() == b"ok"
    print("directory search: denied at 0600 / allowed at 0700")


if __name__ == "__main__":
    if os.name != "posix":
        raise SystemExit("POSIX 환경이 필요합니다")
    child_status()
    process_view()
    pipe_ends()
    counter()
    with tempfile.TemporaryDirectory() as d: files(Path(d))
    offset = 0x312a % 4096
    assert offset == 298 and 8 * 4096 + offset == 0x812a
    print("translation: offset 298 / P 0x812a / Q 0x512a")
