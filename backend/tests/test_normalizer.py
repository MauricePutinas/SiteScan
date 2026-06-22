"""SSRF-Schutz & Normalisierung – offline (nur numerische IPs / lokale Namen)."""

from __future__ import annotations

import pytest

from app.services.normalizer import (
    InvalidURLError,
    SSRFError,
    normalize_and_validate,
)


def test_blocks_loopback_ip():
    with pytest.raises(SSRFError):
        normalize_and_validate("http://127.0.0.1/")


def test_blocks_private_ip():
    with pytest.raises(SSRFError):
        normalize_and_validate("http://192.168.0.1/")


def test_blocks_cloud_metadata():
    with pytest.raises(SSRFError):
        normalize_and_validate("http://169.254.169.254/latest/meta-data/")


def test_blocks_localhost_name():
    with pytest.raises(SSRFError):
        normalize_and_validate("localhost")


def test_rejects_non_http_scheme():
    with pytest.raises(InvalidURLError):
        normalize_and_validate("ftp://8.8.8.8/")


def test_rejects_empty():
    with pytest.raises(InvalidURLError):
        normalize_and_validate("   ")


def test_adds_scheme_and_path_for_public_ip():
    target = normalize_and_validate("8.8.8.8")
    assert target.normalized_url == "https://8.8.8.8/"
    assert target.domain == "8.8.8.8"
    assert "8.8.8.8" in target.resolved_ips
