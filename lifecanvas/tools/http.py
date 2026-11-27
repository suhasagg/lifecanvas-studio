"""Transport with no automatic retries for potentially mutating requests."""
import httpx
from urllib.parse import urlsplit

class ProviderError(Exception):
    pass

class Transport:
    def __init__(self, client=None):
        self.client = client or httpx.Client(timeout=15, follow_redirects=False)
    def call(self, method, url, *, allow_list=False, **kwargs):
        if urlsplit(url).scheme != "https":
            raise ValueError("Provider endpoints must use HTTPS")
        try:
            r = self.client.request(method, url, **kwargs)
        except httpx.HTTPError as exc:
            raise ProviderError("Provider transport error; outcome may be unknown") from None
        if not 200 <= r.status_code < 300:
            raise ProviderError(f"Provider returned HTTP {r.status_code}")
        try:
            body = r.json() if r.content else {}
        except ValueError:
            raise ProviderError("Provider returned invalid JSON") from None
        if not isinstance(body, dict) and not (allow_list and isinstance(body,list)):
            raise ProviderError("Unexpected provider response shape")
        return body, r.headers
