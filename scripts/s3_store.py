"""A small client for S3-compatible storage: put, get, list and delete one object at a time.

It signs requests with AWS Signature Version 4, which Cloudflare R2, Backblaze B2, MinIO and AWS
itself accept, and needs only the standard library. Used by offsite_backup.py. A message never
contains the secret key.
"""

import hashlib
import hmac
import http.client
import re
import urllib.error
import urllib.request
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from urllib.parse import quote, urlsplit
from xml.etree import ElementTree

LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}
TIMEOUT_SECONDS = 60


class StorageError(RuntimeError):
    """The storage did not do what was asked. The message can be shown."""


def _sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _sign(key: bytes, text: str) -> bytes:
    return hmac.new(key, text.encode(), hashlib.sha256).digest()


def authorization(
    *,
    method: str,
    path: str,
    query: Mapping[str, str],
    headers: Mapping[str, str],
    content_hash: str,
    region: str,
    key_id: str,
    secret: str,
) -> str:
    """The Authorization header of Signature Version 4. ``headers`` holds every signed one."""
    signed = {name.lower(): " ".join(value.split()) for name, value in headers.items()}
    names = ";".join(sorted(signed))
    canonical = "\n".join(
        (
            method,
            path,
            canonical_query(query),
            *(f"{name}:{signed[name]}" for name in sorted(signed)),
            "",
            names,
            content_hash,
        )
    )
    moment = signed["x-amz-date"]
    scope = f"{moment[:8]}/{region}/s3/aws4_request"
    text = f"AWS4-HMAC-SHA256\n{moment}\n{scope}\n{_sha256(canonical.encode())}"
    key = f"AWS4{secret}".encode()
    for part in (moment[:8], region, "s3", "aws4_request"):
        key = _sign(key, part)
    signature = _sign(key, text).hex()
    return (
        f"AWS4-HMAC-SHA256 Credential={key_id}/{scope},SignedHeaders={names},Signature={signature}"
    )


def canonical_query(query: Mapping[str, str]) -> str:
    pairs = sorted(
        (quote(name, safe="-_.~"), quote(value, safe="-_.~")) for name, value in query.items()
    )
    return "&".join(f"{name}={value}" for name, value in pairs)


class _NoRedirects(urllib.request.HTTPRedirectHandler):
    """A redirect would send the content and the signature to another address."""

    def redirect_request(self, *_arguments: object) -> None:
        return None


@dataclass(frozen=True)
class S3Store:
    """One bucket, and the objects whose names start with the prefix."""

    endpoint: str
    bucket: str
    key_id: str
    secret: str = field(repr=False)
    prefix: str = ""
    region: str = "auto"

    def __post_init__(self) -> None:
        parts = urlsplit(self.endpoint)
        if parts.scheme != "https" and parts.hostname not in LOCAL_HOSTS:
            raise StorageError("The address of the storage must start with https://.")
        if not parts.hostname or parts.path.strip("/") or parts.query or parts.username:
            raise StorageError("The address of the storage must be https:// and a host name only.")

    def _request(
        self, method: str, name: str = "", *, query: Mapping[str, str] | None = None, content=b""
    ) -> bytes:
        query = query or {}
        address = urlsplit(self.endpoint)
        path = quote(f"/{self.bucket}/{name}" if name else f"/{self.bucket}", safe="/-_.~")
        content_hash = _sha256(content)
        headers = {
            "Host": address.netloc,
            "x-amz-content-sha256": content_hash,
            "x-amz-date": datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ"),
        }
        headers["Authorization"] = authorization(
            method=method,
            path=path,
            query=query,
            headers=headers,
            content_hash=content_hash,
            region=self.region,
            key_id=self.key_id,
            secret=self.secret,
        )
        url = f"{address.scheme}://{address.netloc}{path}"
        if query:
            url += f"?{canonical_query(query)}"
        request = urllib.request.Request(
            url, data=content if method == "PUT" else None, headers=headers, method=method
        )
        opener = urllib.request.build_opener(_NoRedirects)
        try:
            with opener.open(request, timeout=TIMEOUT_SECONDS) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            raise StorageError(_reason(error)) from None
        except http.client.HTTPException:
            raise StorageError(
                f"The answer of the storage at {address.hostname} broke off."
            ) from None
        except OSError as error:
            reason = getattr(error, "reason", error)
            raise StorageError(
                f"The storage at {address.hostname} does not answer: {reason}."
            ) from None

    def put(self, name: str, content: bytes) -> None:
        self._request("PUT", self.prefix + name, content=content)

    def get(self, name: str) -> bytes:
        return self._request("GET", self.prefix + name)

    def delete(self, name: str) -> None:
        self._request("DELETE", self.prefix + name)

    def names(self) -> list[str]:
        found: list[str] = []
        query = {"list-type": "2", "prefix": self.prefix}
        while True:
            try:
                page = ElementTree.fromstring(self._request("GET", query=query))
            except ElementTree.ParseError:
                raise StorageError("The storage gave a list that cannot be read.") from None
            space = match[0] if (match := re.match(r"\{.*\}", page.tag)) else ""
            found += [
                item.text.removeprefix(self.prefix)
                for item in page.iterfind(f"{space}Contents/{space}Key")
                if item.text
            ]
            following = page.findtext(f"{space}NextContinuationToken")
            if page.findtext(f"{space}IsTruncated") != "true" or not following:
                return found
            query = {**query, "continuation-token": following}


def _reason(error: urllib.error.HTTPError) -> str:
    try:
        answer = ElementTree.fromstring(error.read())
        code = next((item.text for item in answer.iter() if item.tag.endswith("Code")), None)
    except (ElementTree.ParseError, OSError):
        code = None
    text = f"The storage refused the request: {error.code} {code or error.reason}."
    if error.code in {401, 403}:
        text += " Check the key, its secret and its permissions for this bucket."
    elif error.code == 404:
        text += " Check the name of the bucket."
    return text
