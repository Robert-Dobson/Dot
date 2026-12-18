from types import SimpleNamespace

import pytest
import requests

import dot_bot.services.link_fixer as link_fixer
from dot_bot.services.link_fixer import LinkFixer

VALID_HTML = '<meta property="og:title"><meta property="og:type"><meta property="og:image"><meta property="og:url">'


@pytest.fixture
def all_links_are_valid(monkeypatch):
    def fake_get(url, **kwargs):
        return SimpleNamespace(status_code=200, text=VALID_HTML)

    monkeypatch.setattr(link_fixer.requests, "get", fake_get)


def test_replace_link_replaces_domain(all_links_are_valid):
    fixer = LinkFixer(
        name="Test",
        original_domain="example.com",
        replacement_domains=["replacement.com"],
    )
    original_link = "https://example.com/path/to/resource"
    expected_link = "https://replacement.com/path/to/resource"
    assert fixer.replace_link(original_link) == expected_link


def test_replace_link_does_not_replace_if_domain_not_found(all_links_are_valid):
    fixer = LinkFixer(
        name="Test",
        original_domain="example.com",
        replacement_domains=["replacement.com"],
    )
    original_link = "https://google.com/path/to/resource"
    assert fixer.replace_link(original_link) is None


def test_replace_link_does_not_replace_if_domain_is_not_exact_match(all_links_are_valid):
    fixer = LinkFixer(
        name="Test",
        original_domain="example.com",
        replacement_domains=["replacement.com"],
    )
    original_link = "https://notexample.com/path/to/resource"
    assert fixer.replace_link(original_link) is None


def test_replace_link_accepts_subdomains(all_links_are_valid):
    fixer = LinkFixer(
        name="Test",
        original_domain="example.com",
        replacement_domains=["replacement.com"],
    )
    original_link = "https://sub.example.com/path/to/resource"
    expected_link = "https://sub.replacement.com/path/to/resource"
    assert fixer.replace_link(original_link) == expected_link


def test_replace_link_tries_next_replacement_when_validation_fails(monkeypatch):
    requested_urls = []

    def fake_get(url, **kwargs):
        requested_urls.append(url)
        if "first.com" in url:
            raise requests.Timeout("timed out")
        return SimpleNamespace(status_code=200, text=VALID_HTML)

    monkeypatch.setattr(link_fixer.requests, "get", fake_get)
    fixer = LinkFixer("Test", "example.com", ["first.com", "second.com"])

    result = fixer.replace_link("https://example.com/page")

    assert result == "https://second.com/page"
    assert requested_urls == [
        "https://first.com/page",
        "https://second.com/page",
    ]


def test_replace_link_returns_none_if_all_replacements_fail(monkeypatch):
    def fake_get(url, **kwargs):
        raise requests.Timeout("timed out")

    monkeypatch.setattr(link_fixer.requests, "get", fake_get)
    fixer = LinkFixer("Test", "example.com", ["first.com", "second.com"])

    result = fixer.replace_link("https://example.com/page")

    assert result is None


def test_replace_link_returns_none_if_not_embed(monkeypatch):
    def fake_get(url, **kwargs):
        return SimpleNamespace(status_code=200, text="<html></html>")

    monkeypatch.setattr(link_fixer.requests, "get", fake_get)
    fixer = LinkFixer("Test", "example.com", ["replacement.com"])

    result = fixer.replace_link("https://example.com/page")

    assert result is None


def test_replace_all_links_replaces_multiple_links(all_links_are_valid):
    fixer = LinkFixer(
        name="Test",
        original_domain="example.com",
        replacement_domains=["replacement.com"],
    )
    text = "Check these links: https://example.com/path1 and https://example.com/path2"
    expected_links = [
        "https://replacement.com/path1",
        "https://replacement.com/path2",
    ]
    assert fixer.replace_all_links(text) == expected_links


def test_replace_all_links_handles_spoiler_tags(all_links_are_valid):
    fixer = LinkFixer(
        name="Test",
        original_domain="example.com",
        replacement_domains=["replacement.com"],
    )
    text = "Check this link: ||https://example.com/path||"
    expected_links = ["|| https://replacement.com/path ||"]
    assert fixer.replace_all_links(text) == expected_links


def test_replace_all_links_handles_multiple_spoiler_tags(all_links_are_valid):
    fixer = LinkFixer(
        name="Test",
        original_domain="example.com",
        replacement_domains=["replacement.com"],
    )
    text = "Check these links: ||https://example.com/path1|| and ||https://example.com/path2||"
    expected_links = [
        "|| https://replacement.com/path1 ||",
        "|| https://replacement.com/path2 ||",
    ]
    assert fixer.replace_all_links(text) == expected_links


def test_replace_all_links_handles_multiple_links_in_one_spoiler_tag(all_links_are_valid):
    fixer = LinkFixer(
        name="Test",
        original_domain="example.com",
        replacement_domains=["replacement.com"],
    )
    text = "Check this link: ||https://example.com/path1 and https://example.com/path2||"
    expected_links = ["|| https://replacement.com/path1 ||", "|| https://replacement.com/path2 ||"]
    assert fixer.replace_all_links(text) == expected_links


def test_replace_all_links_returns_empty_list_if_no_links(all_links_are_valid):
    fixer = LinkFixer(
        name="Test",
        original_domain="example.com",
        replacement_domains=["replacement.com"],
    )
    text = "No links here!"
    assert fixer.replace_all_links(text) == []
