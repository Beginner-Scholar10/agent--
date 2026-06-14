"""
快速测试脚本 —— 验证后端 API 是否正常

用法：
  python test_quick.py              # 后端必须已启动 (http://localhost:8000)
  python test_quick.py --inprocess  # 不启动后端，进程内测试
"""
import sys
import requests

BACKEND_URL = "http://localhost:8000"


def test_health():
    r = requests.get(f"{BACKEND_URL}/health", timeout=5)
    assert r.status_code == 200, f"health failed: {r.status_code}"
    print(f"  [1] GET /health -> 200  {r.json()}")
    return True


def test_upload():
    r = requests.post(
        f"{BACKEND_URL}/upload",
        files={"file": ("test.txt", "大象是最大的陆生动物，用鼻子喝水、洗澡、抓取食物。", "text/plain")},
        timeout=10,
    )
    assert r.status_code == 200, f"upload failed: {r.status_code}"
    data = r.json()
    assert data["chunks"] > 0, f"no chunks: {data}"
    print(f"  [2] POST /upload -> {data['chunks']} chunks")
    return True


def test_chat():
    r = requests.post(
        f"{BACKEND_URL}/chat",
        json={"message": "大象的鼻子有什么作用？", "history": []},
        stream=True,
        timeout=30,
    )
    assert r.status_code == 200, f"chat failed: {r.status_code}"
    tokens = 0
    for raw in r.iter_lines():
        if not raw:
            continue
        line = raw.decode("utf-8") if isinstance(raw, bytes) else raw
        if not line.startswith("data: "):
            continue
        import json
        evt = json.loads(line[6:])
        if evt["type"] == "token":
            tokens += len(evt["content"])
        elif evt["type"] == "done":
            break
        elif evt["type"] == "error":
            print(f"  Chat error: {evt['content'][:100]}")
            return False
    assert tokens > 0, "no tokens received"
    print(f"  [3] POST /chat -> {tokens} chars streamed")
    return True


if __name__ == "__main__":
    if "--inprocess" in sys.argv:
        # 进程内测试（无需启动后端）
        from fastapi.testclient import TestClient
        from main import app
        client = TestClient(app)

        r = client.get("/health")
        assert r.status_code == 200
        print(f"  [1] GET /health -> 200")

        import tempfile, os
        tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False)
        tmp.write("大象用鼻子喝水。")
        tmp.close()
        with open(tmp.name, "rb") as f:
            r = client.post("/upload", files={"file": ("test.txt", f, "text/plain")})
        assert r.status_code == 200
        print(f"  [2] POST /upload -> {r.json()['chunks']} chunks")
        os.unlink(tmp.name)

        r = client.post("/chat", json={"message": "大象鼻子有什么作用？", "history": []})
        assert r.status_code == 200
        tokens = 0
        for line in r.iter_lines():
            if isinstance(line, bytes):
                line = line.decode("utf-8")
            if line.startswith("data: "):
                import json
                evt = json.loads(line[6:])
                if evt["type"] == "token":
                    tokens += len(evt["content"])
                elif evt["type"] == "done":
                    break
        assert tokens > 0
        print(f"  [3] POST /chat -> {tokens} chars streamed")
        print(f"\n  All 3/3 tests PASSED (in-process)")
    else:
        # 后端测试（需先启动 python -m backend.main）
        print(f"Testing backend at {BACKEND_URL} ...")
        ok = sum([test_health(), test_upload(), test_chat()])
        print(f"\n  {ok}/3 tests PASSED")
