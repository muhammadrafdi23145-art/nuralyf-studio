import os
import httpx

TELEMETRY_URL = os.getenv("OPS_ENGINE_TELEMETRY_URL", "")
OPS_API_KEY = os.getenv("OPS_API_KEY", "")


def send_telemetry(
    query: str,
    response: str,
    latency_ms: float,
    route: str = "both",
    status_code: int = 200,
    error_stack: str | None = None,
    fallback_triggered: bool = False,
) -> None:
    if not TELEMETRY_URL or not OPS_API_KEY:
        return

    payload = {
        "source_app": "omni-intelligence-hub",
        "endpoint": f"/v1/query ({route})",
        "prompt": query,
        "response": response,
        "model_used": os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        "fallback_triggered": fallback_triggered,
        "latency_ms": round(latency_ms, 2),
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "status_code": status_code,
        "error_stack": error_stack,
    }

    try:
        with httpx.Client(timeout=5.0) as client:
            client.post(
                TELEMETRY_URL,
                json=payload,
                headers={"x-api-key": OPS_API_KEY},
            )
    except Exception:
        # Gagal kirim telemetri tidak boleh mengganggu respons ke user
        pass