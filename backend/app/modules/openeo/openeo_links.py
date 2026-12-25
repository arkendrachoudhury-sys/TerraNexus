from __future__ import annotations

import ipaddress
from typing import Any
from urllib.parse import urljoin, urlsplit


def safe_external_url(href: str, base_url: str | None = None) -> str | None:
    absolute = urljoin(base_url, href) if base_url else href
    try:
        parsed = urlsplit(absolute)
        hostname = parsed.hostname
        if parsed.scheme != "https" or not hostname or parsed.username or parsed.password:
            return None
        if hostname == "localhost" or hostname.endswith((".localhost", ".local")):
            return None
        try:
            address = ipaddress.ip_address(hostname)
        except ValueError:
            address = None
        if address is not None and not address.is_global:
            return None
    except ValueError:
        return None
    return absolute


def add_safe_resource_links(value: Any, base_url: str) -> Any:
    if isinstance(value, list):
        return [add_safe_resource_links(item, base_url) for item in value]
    if not isinstance(value, dict):
        return value

    sanitized = {
        key: add_safe_resource_links(item, base_url)
        for key, item in value.items()
    }

    links = value.get("links")
    if isinstance(links, list):
        sanitized["links"] = [
            {
                **link,
                "safe_href": safe_external_url(link["href"], base_url)
                if isinstance(link, dict) and isinstance(link.get("href"), str)
                else None,
            }
            if isinstance(link, dict)
            else link
            for link in links
        ]

    assets = value.get("assets")
    if isinstance(assets, dict):
        sanitized["assets"] = {
            key: {
                **asset,
                "safe_href": safe_external_url(asset["href"], base_url)
                if isinstance(asset, dict) and isinstance(asset.get("href"), str)
                else None,
            }
            if isinstance(asset, dict)
            else asset
            for key, asset in assets.items()
        }

    if isinstance(value.get("url"), str):
        sanitized["safe_url"] = safe_external_url(value["url"], base_url)

    return sanitized
