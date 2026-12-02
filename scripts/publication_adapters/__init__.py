"""Aiheseuraimen V2-julkaisumuotojen adapterit."""

from scripts.publication_adapters.html import HtmlPublicationAdapter, register_html_adapter

__all__ = ["HtmlPublicationAdapter", "register_html_adapter"]
