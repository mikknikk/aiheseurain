"""Aiheseuraimen V2-julkaisumuotojen adapterit."""

from scripts.publication_adapters.html import HtmlPublicationAdapter, register_html_adapter
from scripts.publication_adapters.rss import RssPublicationAdapter, register_rss_adapter

__all__ = ["HtmlPublicationAdapter", "register_html_adapter", "RssPublicationAdapter", "register_rss_adapter"]
