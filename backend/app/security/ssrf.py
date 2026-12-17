"""SSRF protection for all outbound URL requests and crawlers."""
import ipaddress
import socket
from urllib.parse import urlparse

BLOCKED_HOSTNAMES = {
    "localhost",
    "localhost.localdomain",
    "metadata.google.internal",
    "metadata",
    "postgres",
    "redis",
    "backend",
    "frontend",
    "ollama",
    "nginx",
    "worker",
    "scheduler",
}


class SSRFError(ValueError):
    """Raised when a URL violates SSRF safety rules."""


def _is_forbidden_ip(ip_str: str) -> bool:
    ip = ipaddress.ip_address(ip_str)
    return (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
        or str(ip) == "169.254.169.254"
    )


def validate_public_url(url: str, resolve_dns: bool = True) -> str:
    """Validate that a URL is HTTP(S) and does not point to private, loopback, or metadata hosts."""
    if not url or len(url) > 2048:
        raise SSRFError("URL is empty or exceeds maximum length")

    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https"):
        raise SSRFError("Only http and https URLs are permitted")

    if not parsed.hostname:
        raise SSRFError("URL must include a valid hostname")

    hostname = parsed.hostname.lower().rstrip(".")
    if hostname in BLOCKED_HOSTNAMES or hostname.endswith(".local") or hostname.endswith(".internal"):
        raise SSRFError(f"Host '{hostname}' is not permitted")

    # Direct IP literal check
    ip_obj = None
    try:
        ip_obj = ipaddress.ip_address(hostname)
    except ValueError:
        ip_obj = None

    if ip_obj is not None:
        if _is_forbidden_ip(hostname):
            raise SSRFError(f"IP address '{hostname}' is in a restricted range")
        return url.strip()

    if resolve_dns:
        try:
            infos = socket.getaddrinfo(hostname, parsed.port or (443 if parsed.scheme == "https" else 80))
        except socket.gaierror as exc:
            raise SSRFError(f"Could not resolve hostname '{hostname}'") from exc

        for info in infos:
            ip_addr = info[4][0]
            if _is_forbidden_ip(ip_addr):
                raise SSRFError(f"Host '{hostname}' resolves to restricted IP '{ip_addr}'")

    return url.strip()
