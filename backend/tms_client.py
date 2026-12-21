import asyncio
import hashlib
import random
import time

from collections import deque
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import quote

import httpx


class TMSError(Exception):
    pass


class RateLimiter:
    def __init__(self, limit=30):
        self.limit = min(30, max(1, limit))
        self.requests = deque()
        self.lock = asyncio.Lock()

    async def acquire(self):
        while True:
            async with self.lock:
                now = time.monotonic()

                while (
                    self.requests
                    and now - self.requests[0] >= 60
                ):
                    self.requests.popleft()

                if len(self.requests) < self.limit:
                    self.requests.append(now)
                    return

                wait = 60 - (now - self.requests[0])

            await asyncio.sleep(max(wait, 0.05))


_limiters = {}


def retry_delay(response, attempt):
    fallback = min(30, 2 ** attempt) + random.random()

    if response is None:
        return fallback

    value = response.headers.get("Retry-After")

    if not value:
        return fallback

    try:
        return max(0, float(value))
    except ValueError:
        try:
            retry_at = parsedate_to_datetime(value)

            if retry_at.tzinfo is None:
                retry_at = retry_at.replace(
                    tzinfo=timezone.utc
                )

            return max(
                0,
                (
                    retry_at - datetime.now(timezone.utc)
                ).total_seconds(),
            )

        except (ValueError, TypeError, OverflowError):
            return fallback


class TMSClient:
    def __init__(
        self,
        base_url,
        api_key,
        requests_per_minute=30,
        max_retries=5,
        transport=None,
    ):
        if not api_key:
            raise ValueError("TMS API key is required")

        self.base_url = base_url.rstrip("/")
        self.max_retries = max(0, max_retries)

        fingerprint = hashlib.sha256(
            api_key.encode()
        ).hexdigest()

        limiter_key = (self.base_url, fingerprint)

        self.limiter = _limiters.setdefault(
            limiter_key,
            RateLimiter(requests_per_minute),
        )

        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Accept": "application/json",
            },
            timeout=httpx.Timeout(20.0),
            transport=transport,
            follow_redirects=False,
        )

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        await self.client.aclose()

    async def close(self):
        await self.client.aclose()

    async def request(
        self,
        method,
        path,
        params=None,
        payload=None,
        idempotency_key=None,
    ):
        method = method.upper()
        headers = {}

        if method in {
            "POST", "PUT", "PATCH", "DELETE"
        }:
            if not idempotency_key:
                raise ValueError(
                    "Write operations require "
                    "an idempotency key"
                )

            headers["Idempotency-Key"] = idempotency_key

        for attempt in range(self.max_retries + 1):
            await self.limiter.acquire()

            response = None

            try:
                response = await self.client.request(
                    method,
                    path,
                    params=params,
                    json=payload,
                    headers=headers,
                )

                if response.is_success:
                    if response.status_code == 204:
                        return {}

                    try:
                        return response.json()

                    except ValueError:
                        # A malformed response may follow
                        # a successful write.
                        # Preserve the same idempotency key.
                        pass

                elif (
                    response.status_code != 429
                    and response.status_code < 500
                ):
                    raise TMSError(
                        f"TMS rejected request: HTTP "
                        f"{response.status_code}"
                    )

            except httpx.TransportError:
                # A successful write may have lost
                # its response.
                pass

            if attempt >= self.max_retries:
                break

            await asyncio.sleep(
                retry_delay(response, attempt)
            )

        raise TMSError(
            "TMS unavailable or outcome uncertain; "
            "reconciliation required."
        )

    async def get_ndr_page(
        self,
        page=1,
        per_page=50,
        status="open",
        awb=None,
    ):
        params = {
            "page": page,
            "per_page": min(50, max(1, per_page)),
            "status": status,
        }

        if awb:
            params["awb"] = awb

        return await self.request(
            "GET",
            "/v1/ndr",
            params=params,
        )

    async def iter_ndr_events(self, status="open"):
        page = 1
        visited = set()

        while page is not None:
            if page in visited:
                raise TMSError(
                    "Pagination cycle detected"
                )

            visited.add(page)

            result = await self.get_ndr_page(
                page=page,
                status=status,
            )

            for event in result["data"]:
                yield event

            page = result.get("next_page")

    async def get_ndr(self, awb):
        for status in ("open", "closed"):
            result = await self.get_ndr_page(
                status=status,
                awb=awb,
            )

            for event in result["data"]:
                if event["awb"] == awb:
                    return event

        return None

    def shipment_path(self, awb, action=None):
        path = (
            f"/v1/shipments/"
            f"{quote(str(awb), safe='')}"
        )

        if action:
            path += f"/{action}"

        return path

    async def get_shipment(self, awb):
        return await self.request(
            "GET",
            self.shipment_path(awb),
        )

    async def check_pincode(self, pincode):
        return await self.request(
            "GET",
            f"/v1/pincodes/"
            f"{quote(str(pincode), safe='')}",
        )

    async def schedule_reattempt(
        self,
        awb,
        date,
        slot,
        note,
        operation_key,
    ):
        return await self.request(
            "POST",
            self.shipment_path(awb, "reattempt"),
            payload={
                "date": date,
                "slot": slot,
                "note": note,
            },
            idempotency_key=operation_key,
        )

    async def update_address(
        self,
        awb,
        address,
        operation_key,
    ):
        return await self.request(
            "POST",
            self.shipment_path(awb, "address"),
            payload=address,
            idempotency_key=operation_key,
        )

    async def switch_to_prepaid(
        self, awb, operation_key
    ):
        return await self.request(
            "POST",
            self.shipment_path(awb, "payment-mode"),
            payload={"mode": "prepaid"},
            idempotency_key=operation_key,
        )

    async def confirm_rto(
        self, awb, reason, operation_key
    ):
        return await self.request(
            "POST",
            self.shipment_path(awb, "rto"),
            payload={"reason": reason},
            idempotency_key=operation_key,
        )

    async def opt_out(
        self, awb, operation_key
    ):
        return await self.request(
            "POST",
            self.shipment_path(awb, "opt-out"),
            payload={},
            idempotency_key=operation_key,
        )
