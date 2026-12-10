import asyncio
import ipaddress
import socket
from urllib.parse import urlsplit, urlunsplit

import httpcore
import httpx
from httpcore._backends.anyio import AnyIOBackend

from app.core.config import get_settings
from app.core.errors import AppError


def validate_endpoint(value: str) -> str:
    try:
        url = urlsplit(value.strip().rstrip("/"))
        _ = url.port
        origin = f"{url.scheme}://{url.netloc}"
        allowed = origin in get_settings().model_endpoint_allowlist
        if (
            not url.hostname
            or url.username
            or url.password
            or url.query
            or url.fragment
            or url.scheme not in ("https", "http")
            or (url.scheme != "https" and not allowed)
            or url.path.rstrip("/").endswith(("/chat/completions", "/responses"))
        ):
            raise ValueError
        if not allowed:
            try:
                address = ipaddress.ip_address(url.hostname)
            except ValueError:
                if url.hostname.lower() == "localhost":
                    raise ValueError
            else:
                if not address.is_global:
                    raise ValueError
        return urlunsplit((url.scheme, url.netloc.lower(), url.path, "", ""))
    except ValueError:
        raise AppError(
            "ENDPOINT_NOT_ALLOWED",
            "Enter a valid HTTPS base URL. Local endpoints require explicit server authorization.",
            422,
        ) from None


class GuardedBackend(httpcore.AsyncNetworkBackend):
    """Resolve at connection time, validate every address, then connect to the pinned IP.

    TLS still uses the original hostname supplied by httpcore (SNI/certificate validation).
    """

    def __init__(self, host: str, port: int, allow_private: bool):
        self.host, self.port, self.allow_private = host, port, allow_private
        self.backend = AnyIOBackend()

    async def connect_tcp(self, host, port, timeout=None, local_address=None, socket_options=None):
        if host != self.host or port != self.port:
            raise AppError(
                "ENDPOINT_NOT_ALLOWED",
                "The model connection target does not match the configured endpoint.",
                422,
            )
        records = await asyncio.wait_for(
            asyncio.to_thread(socket.getaddrinfo, host, port, type=socket.SOCK_STREAM),
            timeout=timeout or 10,
        )
        addresses = list(dict.fromkeys(record[4][0] for record in records))
        if not addresses or (
            not self.allow_private
            and any(not ipaddress.ip_address(address).is_global for address in addresses)
        ):
            raise AppError(
                "ENDPOINT_NOT_ALLOWED",
                "The endpoint resolves to a restricted address. Connection denied.",
                422,
            )
        return await self.backend.connect_tcp(
            addresses[0],
            port,
            timeout=timeout,
            local_address=local_address,
            socket_options=socket_options,
        )

    async def sleep(self, seconds):
        await self.backend.sleep(seconds)


def guarded_client(base_url: str, timeout: int) -> httpx.AsyncClient:
    base_url = validate_endpoint(base_url)
    url = urlsplit(base_url)
    origin = f"{url.scheme}://{url.netloc}"
    transport = httpx.AsyncHTTPTransport(retries=0)
    # httpx doesn't expose a network_backend argument. Replacing its empty pool is
    # isolated here and tested with real HTTP; locked httpx/httpcore versions apply.
    transport._pool = httpcore.AsyncConnectionPool(
        network_backend=GuardedBackend(
            url.hostname,
            url.port or (443 if url.scheme == "https" else 80),
            origin in get_settings().model_endpoint_allowlist,
        ),
        retries=0,
    )
    return httpx.AsyncClient(
        transport=transport,
        timeout=timeout,
        follow_redirects=False,
        trust_env=False,
    )
