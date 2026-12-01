"""Read a fixed loopback endpoint and reuse existing AI detection pipeline."""
import http.client
from src.log_protocol import HOST, PORT, PATH, MAX_BYTES, TIMEOUT, get_token, decode_snapshot
from src.raw_logs import aggregate_logs, generate_raw
from src.detection import train, detect

def fetch_snapshot(*, port=PORT):
    token = get_token()
    # No arbitrary URL, redirects, proxy, or browser-supplied destination.
    # port is injectable only for local integration tests; host is fixed.
    conn = http.client.HTTPConnection(HOST, port, timeout=TIMEOUT)
    try:
        conn.request("GET", PATH, headers={"Authorization": "Bearer " + token,
                                           "Accept": "application/json", "Connection": "close"})
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError(f"Log Server returned HTTP {response.status}")
        if response.getheader("Content-Type", "").split(";")[0].strip().lower() != "application/json":
            raise ValueError("Unexpected content type")
        lengths = [v for k, v in response.getheaders() if k.lower() == "content-length"]
        if (len(lengths) != 1 or not lengths[0].isascii() or not lengths[0].isdigit()
                or len(lengths[0]) > 8 or response.getheader("Transfer-Encoding") is not None):
            raise ValueError("Invalid response framing")
        size = int(lengths[0])
        if not 1 <= size <= MAX_BYTES:
            raise ValueError("Snapshot size exceeds limits")
        payload = response.read(size)
        if len(payload) != size:
            raise ValueError("Incomplete snapshot")
        return decode_snapshot(payload)
    except (OSError, http.client.HTTPException) as exc:
        raise ValueError("Cannot read local Log Server; check service and configuration") from exc
    finally:
        conn.close()

def build_reference_model():
    reference = aggregate_logs(generate_raw(3000, seed=42))
    return train(reference[reference.label == 0])

def analyze_snapshot(source, model):
    return detect(model, aggregate_logs(source))
