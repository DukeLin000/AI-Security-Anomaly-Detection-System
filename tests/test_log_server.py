import json
import http.client
from threading import Thread
import pytest
from log_server import LogServer
from src.log_protocol import PATH, HOST, encode_snapshot, decode_snapshot
from src.raw_logs import generate_raw
from src.reporter import fetch_snapshot, build_reference_model, analyze_snapshot

@pytest.fixture
def service(monkeypatch):
    token = "test_" + "a" * 32
    monkeypatch.setenv("LOG_SERVER_TOKEN", token)
    server = LogServer((HOST, 0), token, encode_snapshot(generate_raw(100)))
    thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
    thread.start()
    try:
        yield server, token
    finally:
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()

def request(server, method, token=None, payload=None):
    conn = http.client.HTTPConnection(HOST, server.server_port, timeout=5)
    headers = {"Content-Type": "application/json"}
    if token is not None:
        headers["Authorization"] = "Bearer " + token
    try:
        conn.request(method, PATH, body=payload, headers=headers)
        res = conn.getresponse()
        return res.status, res.read()
    finally:
        conn.close()

def test_reporter_pipeline(service):
    server, _ = service
    source = fetch_snapshot(port=server.server_port)
    result = analyze_snapshot(source, build_reference_model())
    assert len(result) == 100
    assert result.risk_score.between(0, 100).all()

def test_authentication(service, monkeypatch):
    server, _ = service
    assert request(server, "GET")[0] == 401
    monkeypatch.setenv("LOG_SERVER_TOKEN", "b"*32)
    with pytest.raises(ValueError, match="401"):
        fetch_snapshot(port=server.server_port)

def test_atomic_snapshot_update(service):
    server, token = service
    original = server.payload
    assert request(server, "PUT", token, b"[{}]")[0] == 400
    assert server.payload == original
    replacement = encode_snapshot(generate_raw(101))
    assert request(server, "PUT", token, replacement)[0] == 204
    assert request(server, "PUT", token, replacement)[0] == 204
    assert server.payload == replacement
    assert request(server, "GET", token)[1] == replacement

def test_no_unauthorized_write(service):
    server, _ = service
    original = server.payload
    assert request(server, "PUT", None, b"[]")[0] == 401
    assert server.payload == original

@pytest.mark.parametrize("payload", [b"[]", b"[{\"account\":\"A\",\"account\":\"B\"}]", b"[{}]", b"{}"])
def test_invalid_json(payload):
    with pytest.raises(ValueError):
        decode_snapshot(payload)

def test_invalid_timestamp_rejected(service):
    server, token = service
    row = {"timestamp": "not-a-timestamp", "account": "A", "source_ip": "192.0.2.1",
           "device_id": "D1", "status": "success"}
    assert request(server, "PUT", token, json.dumps([row]).encode())[0] == 400
