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
    url = url.strip()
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
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/605.1.15 (KHTML, like Gecko) "
                "Version/17.0 Safari/605.1.15"
            )
        }
        t0 = time.perf_counter()
        with httpx.Client(follow_redirects=True, timeout=15.0) as client:
            response = client.get(url, headers=headers)
        http_ms = round((time.perf_counter() - t0) * 1000, 2)

        final_url = str(response.url)
        final_hostname = urlparse(final_url).hostname
        redirect_count = len(response.history)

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
                "redirects": redirect_count,
                "final_url": final_url,
            },
        })
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"HTTP Request failed: {str(e)}")

    total_ms = round(sum(s["duration_ms"] for s in stages), 2)

    # --- EVERYDAY SPEED DOCTOR ---
    if total_ms < 400:
        speed_status = "Fast"
        speed_verdict = "Everything loaded quickly. Both your network and the website server are healthy."
    elif dns_ms > 200:
        speed_status = "Slow DNS"
        speed_verdict = f"DNS lookup took {dns_ms} ms. Your Wi-Fi or ISP DNS may be slow—switching to 1.1.1.1 or 8.8.8.8 usually helps."
    elif tcp_ms > 150:
        speed_status = "High Latency"
        speed_verdict = f"TCP handshake took {tcp_ms} ms. Your connection is slow or the server is physically far away."
    elif http_ms > 800:
        speed_status = "Slow Server"
        speed_verdict = f"Your internet connected quickly, but the website server took {http_ms} ms to respond."
    else:
        speed_status = "Moderate"
        speed_verdict = "The page loaded in a normal range with no major bottleneck."

    # --- IS THIS LINK SAFE? ---
    safety_warnings = []
    if not is_https:
        safety_warnings.append("Uses unencrypted HTTP (data can be intercepted on public Wi-Fi).")
    if redirect_count >= 2:
        safety_warnings.append(f"Redirects {redirect_count} times before reaching the final page.")
    if final_hostname and hostname and final_hostname.replace("www.", "") != hostname.replace("www.", ""):
        safety_warnings.append(f"Redirects to a different domain: {final_hostname}")
    if response.status_code >= 400:
        safety_warnings.append(f"Returned an HTTP error status ({response.status_code}).")

    if not is_https or len(safety_warnings) >= 2:
        safety_level = "Caution"
        safety_summary = "Be careful before entering passwords or personal info on this link."
    elif len(safety_warnings) == 1:
        safety_level = "Check Details"
        safety_summary = "Encrypted, but notice the minor warning below."
    else:
        safety_level = "Looks Safe"
        safety_summary = "Encrypted with HTTPS, no suspicious redirects detected."

    return {
        "url": url,
        "total_duration_ms": total_ms,
        "speed_doctor": {
            "status": speed_status,
            "verdict": speed_verdict,
        },
        "link_safety": {
            "level": safety_level,
            "summary": safety_summary,
            "warnings": safety_warnings,
        },
        "stages": stages,
    }