import pytest
from unittest.mock import patch

from backend.crawler.crawler import WebsiteCrawler


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1",
        "http://localhost",
        "http://192.168.1.1",
        "http://10.0.0.1",
    ],
)
def test_private_addresses_are_rejected(url):
    with pytest.raises(ValueError):
        WebsiteCrawler(url)


def test_local_demo_is_disabled():
    with pytest.raises(ValueError):
        WebsiteCrawler(
            "https://example.com",
            allow_local_demo=True,
        )


def test_redirects_are_rejected():
    with patch(
        "backend.crawler.crawler._validate_public_host"
    ):
        crawler = WebsiteCrawler("https://example.com")

        class FakeResponse:
            status_code = 302

            def close(self):
                pass

        crawler.session.get = lambda *args, **kwargs: FakeResponse()

        with pytest.raises(Exception, match="Redirect detected"):
            crawler._safe_get("https://example.com/redirect")


def test_maximum_crawl_depth_is_limited():
    with patch(
        "backend.crawler.crawler._validate_public_host"
    ):
        crawler = WebsiteCrawler(
            "https://example.com",
            max_depth=100,
        )

        assert crawler.max_depth == 5
