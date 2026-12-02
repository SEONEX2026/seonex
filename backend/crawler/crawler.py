from __future__ import annotations

import ipaddress
import socket
import time
from collections import deque
from dataclasses import dataclass, field
from urllib import robotparser
from urllib.parse import (
    parse_qsl,
    urlencode,
    urljoin,
    urlparse,
    urlunparse,
)

import requests
from bs4 import BeautifulSoup

from backend.analysis.seo_extractor import extract_page_features


USER_AGENT = "SEONEX/2.0 (+authorized SEO diagnostics)"
REDIRECT_CODES = {301, 302, 303, 307, 308}


def normalize_url(url: str) -> str:
    """Normalize an HTTP(S) URL and remove tracking parameters."""
    parsed = urlparse(url.strip())

    if parsed.scheme.lower() not in {"http", "https"}:
        raise ValueError("Only HTTP and HTTPS URLs are supported.")

    if not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Enter a valid public website URL.")

    try:
        port_number = parsed.port
    except ValueError as exc:
        raise ValueError("The URL contains an invalid port.") from exc

    host = parsed.hostname.lower().rstrip(".")
    port = f":{port_number}" if port_number else ""

    # Keep standard ports in their normalized form.
    if (parsed.scheme.lower(), port_number) in {
        ("http", 80),
        ("https", 443),
    }:
        port = ""

    path = parsed.path or "/"
    if path != "/":
        path = path.rstrip("/")

    query = urlencode(
        sorted(
            (key, value)
            for key, value in parse_qsl(
                parsed.query,
                keep_blank_values=True,
            )
            if not key.lower().startswith("utm_")
        )
    )

    return urlunparse(
        (
            parsed.scheme.lower(),
            host + port,
            path,
            "",
            query,
            "",
        )
    )


def _validate_public_host(host: str) -> None:
    """Reject hostnames that resolve to non-public IP addresses."""
    try:
        literal_ip = ipaddress.ip_address(host)
        addresses = {literal_ip}
    except ValueError:
        try:
            records = socket.getaddrinfo(
                host,
                None,
                type=socket.SOCK_STREAM,
            )
            addresses = {
                ipaddress.ip_address(record[4][0].split("%")[0])
                for record in records
            }
        except (socket.gaierror, ValueError) as exc:
            raise ValueError(
                f"Could not safely resolve website host: {host}"
            ) from exc

    if not addresses:
        raise ValueError("The website host did not resolve to an IP address.")

    if any(not address.is_global for address in addresses):
        raise ValueError(
            "The website resolves to a private or non-public IP address. "
            "Only publicly accessible websites can be scanned."
        )


@dataclass
class CrawlResult:
    pages: list[dict] = field(default_factory=list)
    errors: list[dict] = field(default_factory=list)
    log: list[str] = field(default_factory=list)


class WebsiteCrawler:
    """Polite, same-origin crawler for authorized public websites."""

    def __init__(
        self,
        base_url: str,
        max_pages: int = 20,
        timeout: int = 10,
        delay: float = 0.5,
        max_depth: int = 3,
        allow_local_demo: bool = False,
        progress_callback=None,
    ):
        if allow_local_demo:
            raise ValueError(
                "Local-demo scanning is disabled in this public crawler."
            )

        self.base_url = normalize_url(base_url)
        parsed = urlparse(self.base_url)

        self.host = parsed.hostname or ""
        self.origin = (
            parsed.scheme,
            parsed.netloc.lower(),
        )

        _validate_public_host(self.host)

        self.max_pages = max(1, min(int(max_pages), 50))
        self.timeout = max(2, min(int(timeout), 30))
        self.delay = max(0.5, float(delay))
        self.max_depth = max(0, min(int(max_depth), 5))
        self.progress_callback = progress_callback

        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": USER_AGENT,
                "Accept": "text/html,application/xhtml+xml",
            }
        )

    def _allowed(self, url: str) -> bool:
        try:
            parsed = urlparse(url)
            return (
                parsed.scheme in {"http", "https"}
                and (parsed.scheme, parsed.netloc.lower()) == self.origin
            )
        except ValueError:
            return False

    def _safe_get(self, url: str) -> requests.Response:
        """Validate the destination and never follow redirects automatically."""
        normalized = normalize_url(url)

        if not self._allowed(normalized):
            raise ValueError("Request is outside the authorized website origin.")

        parsed = urlparse(normalized)
        _validate_public_host(parsed.hostname or "")

        response = self.session.get(
            normalized,
            timeout=self.timeout,
            allow_redirects=False,
            stream=False,
        )

        if response.status_code in REDIRECT_CODES:
            response.close()
            raise requests.RequestException(
                "Redirect detected. Automatic redirects are disabled "
                "for security."
            )

        return response

    def _robots(self) -> robotparser.RobotFileParser:
        """Retrieve robots.txt using the same timeout and safety checks."""
        robots_url = urljoin(self.base_url, "/robots.txt")
        robots = robotparser.RobotFileParser()
        robots.set_url(robots_url)

        try:
            response = self._safe_get(robots_url)

            if response.status_code == 404:
                robots.parse([])
                return robots

            if response.status_code in {401, 403}:
                robots.parse(["User-agent: *", "Disallow: /"])
                return robots

            if response.status_code >= 500:
                raise requests.RequestException(
                    f"robots.txt returned HTTP {response.status_code}"
                )

            if response.status_code >= 400:
                robots.parse([])
                return robots

            robots.parse(response.text.splitlines())
            return robots

        except (requests.RequestException, ValueError):
            # Fail closed if robots.txt cannot be safely checked.
            robots.parse(["User-agent: *", "Disallow: /"])
            return robots

    def crawl(self) -> CrawlResult:
        result = CrawlResult()
        visited = set()
        queued = {self.base_url}
        queue = deque([(self.base_url, 0)])

        robots = self._robots()

        while queue and len(result.pages) < self.max_pages:
            raw_url, depth = queue.popleft()

            try:
                url = normalize_url(raw_url)
            except ValueError:
                continue

            if url in visited or not self._allowed(url):
                continue

            visited.add(url)

            if depth > self.max_depth:
                continue

            if not robots.can_fetch(USER_AGENT, url):
                result.log.append(f"Skipped by robots.txt: {url}")
                continue

            try:
                response = self._safe_get(url)

                if response.status_code >= 400:
                    raise requests.HTTPError(
                        f"HTTP {response.status_code}"
                    )

                content_type = response.headers.get(
                    "content-type",
                    "",
                ).lower()

                if "html" not in content_type:
                    result.log.append(f"Skipped non-HTML: {url}")
                    continue

                final_url = normalize_url(response.url)

                if not self._allowed(final_url):
                    raise ValueError(
                        "Response URL is outside the authorized origin."
                    )

                page = extract_page_features(
                    response.text,
                    final_url,
                )

                page["status"] = response.status_code
                page["internal_links"] = []

                soup = BeautifulSoup(
                    response.text,
                    "html.parser",
                )

                for anchor in soup.find_all("a", href=True):
                    try:
                        link = normalize_url(
                            urljoin(final_url, anchor["href"])
                        )
                    except ValueError:
                        continue

                    if not self._allowed(link):
                        continue

                    page["internal_links"].append(link)

                    if (
                        link not in visited
                        and link not in queued
                        and depth < self.max_depth
                    ):
                        queue.append((link, depth + 1))
                        queued.add(link)

                page["internal_links"] = sorted(
                    set(page["internal_links"])
                )

                result.pages.append(page)
                message = (
                    f"Crawled {len(result.pages)}/"
                    f"{self.max_pages}: {final_url}"
                )
                result.log.append(message)

            except (
                requests.RequestException,
                ValueError,
            ) as exc:
                message = f"Failed: {url} — {exc}"
                result.errors.append(
                    {
                        "url": url,
                        "error": str(exc),
                    }
                )
                result.log.append(message)

            if self.progress_callback:
                self.progress_callback(
                    len(result.pages),
                    self.max_pages,
                    result.log[-1],
                )

            time.sleep(self.delay)

        return result
