import socket
import ssl
import time
from urllib.parse import urlparse
import dns.resolver
import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="NetLens Network Tracer")

# Allow your React frontend to talk to this Python backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/trace")
def trace_url(url: str):
    # Ensure the URL starts with http:// or https://
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    parsed = urlparse(url)
    hostname = parsed.hostname
    is_https = parsed.scheme == "https"
    port = parsed.port or (443 if is_https else 80)

    if not hostname:
        raise HTTPException(status_code=400, detail="Invalid URL provided")

    stages = []

    # --- STAGE 1: URL PARSING ---
    stages.append({
        "step": 1,
        "name": "URL Parsing",
        "layer": "Application Layer",
        "duration_ms": 0.1,
        "details": {
            "scheme": parsed.scheme,
            "hostname": hostname,
            "port": port,
            "path": parsed.path or "/",
        },
    })

    # --- STAGE 2: DNS RESOLUTION (UDP Port 53) ---
    try:
        t0 = time.perf_counter()
        answers = dns.resolver.resolve(hostname, "A")
        dns_ms = round((time.perf_counter() - t0) * 1000, 2)
        ip_address = answers[0].to_text()
        ttl = answers.rrset.ttl

        stages.append({
            "step": 2,
            "name": "DNS Resolution",
            "layer": "Application Layer (UDP/53)",
            "duration_ms": dns_ms,
            "details": {
                "resolved_ip": ip_address,
                "record_type": "A (IPv4)",
                "ttl_seconds": ttl,
            },
        })
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"DNS Lookup failed: {str(e)}")

    # --- STAGE 3: TCP 3-WAY HANDSHAKE ---
    try:
        t0 = time.perf_counter()
        raw_sock = socket.create_connection((ip_address, port), timeout=5)
        tcp_ms = round((time.perf_counter() - t0) * 1000, 2)
        local_ip, local_port = raw_sock.getsockname()

        stages.append({
            "step": 3,
            "name": "TCP 3-Way Handshake",
            "layer": "Transport Layer (TCP)",
            "duration_ms": tcp_ms,
            "details": {
                "client_ephemeral_port": local_port,
                "server_port": port,
                "flags": "SYN -> SYN-ACK -> ACK",
            },
        })
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"TCP Connection failed: {str(e)}")

    # --- STAGE 4: TLS HANDSHAKE (If HTTPS) ---
    if is_https:
        try:
            t0 = time.perf_counter()
            context = ssl.create_default_context()
            tls_sock = context.wrap_socket(raw_sock, server_hostname=hostname)
            tls_ms = round((time.perf_counter() - t0) * 1000, 2)
            cert = tls_sock.getpeercert()
            cipher = tls_sock.cipher()
            tls_sock.close()

            issuer = dict(x[0] for x in cert.get("issuer", []))
            stages.append({
                "step": 4,
                "name": "TLS Security Handshake",
                "layer": "Presentation / Session Layer",
                "duration_ms": tls_ms,
                "details": {
                    "tls_version": cipher[1],
                    "cipher_suite": cipher[0],
                    "issued_by": issuer.get("organizationName", "Unknown CA"),
                },
            })
        except Exception as e:
            raw_sock.close()
            raise HTTPException(status_code=400, detail=f"TLS Handshake failed: {str(e)}")
    else:
        raw_sock.close()

    # --- STAGE 5: HTTP GET REQUEST & RESPONSE ---
    try:
        t0 = time.perf_counter()
        with httpx.Client(follow_redirects=True, timeout=10) as client:
            response = client.get(url)
        http_ms = round((time.perf_counter() - t0) * 1000, 2)

        stages.append({
            "step": 5,
            "name": "HTTP Request & Response",
            "layer": "Application Layer (HTTP)",
            "duration_ms": http_ms,
            "details": {
                "status_code": response.status_code,
                "http_version": response.http_version,
                "content_type": response.headers.get("content-type", "unknown"),
                "payload_bytes": len(response.content),
            },
        })
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"HTTP Request failed: {str(e)}")

    total_ms = round(sum(s["duration_ms"] for s in stages), 2)
    return {"url": url, "total_duration_ms": total_ms, "stages": stages}