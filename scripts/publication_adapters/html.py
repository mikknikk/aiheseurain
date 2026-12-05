"""Turvallinen ja itsenäinen V2 HTML-julkaisuadapteri.

Adapteri hyväksyy vain tarkasti rajatun HTML-fragmentin. Se ei yritä
"korjata" virheellistä tai vaarallista sisältöä, eikä tee Git-kirjoituksia.
"""
from __future__ import annotations

import html
import re
import unicodedata
from datetime import datetime
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urlsplit

from scripts.v2_publication import ArtifactInput, PublicationError, PublicationPayload

ALLOWED_TAGS = {
    "a", "abbr", "article", "aside", "blockquote", "br", "caption",
    "code", "dd", "del", "div", "dl", "dt", "em", "figcaption",
    "figure", "footer", "h1", "h2", "h3", "h4", "h5", "h6", "header",
    "hr", "kbd", "li", "main", "mark", "ol", "p", "pre", "q",
    "s", "section", "small", "span", "strong", "sub", "sup",
    "table", "tbody", "td", "tfoot", "th", "thead", "time", "tr", "ul",
}
VOID_TAGS = {"br", "hr"}
BLOCK_TAGS = {
    "article", "aside", "blockquote", "caption", "dd", "div", "dl", "dt",
    "figcaption", "figure", "footer", "h1", "header", "hr", "li", "main", "ol",
    "p", "pre", "section", "table", "tbody", "td", "tfoot", "th",
    "thead", "tr", "ul",
}
INLINE_ONLY_PARENTS = {
    "a", "abbr", "code", "em", "h2", "h3", "h4", "h5", "h6",
    "p", "q", "small", "span", "strong", "sub", "sup",
}
GLOBAL_ATTRIBUTES = {
    "class", "dir", "id", "lang", "role", "title",
    "aria-label", "aria-labelledby", "aria-describedby",
}
TAG_ATTRIBUTES = {
    "a": {"href"},
    "blockquote": {"cite"},
    "li": {"value"},
    "ol": {"start"},
    "q": {"cite"},
    "td": {"colspan", "rowspan"},
    "th": {"colspan", "rowspan", "scope"},
    "time": {"datetime"},
}
SAFE_ROLES = {
    "article", "banner", "cell", "columnheader", "complementary",
    "contentinfo", "group", "list", "listitem", "main", "navigation",
    "note", "region", "row", "rowheader", "status",
}
IDENTIFIER = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{0,127}$")
PUBLICATION_UUID4 = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
PUBLICATION_SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
CLASS_LIST = re.compile(r"^[A-Za-z0-9_-]+(?: [A-Za-z0-9_-]+)*$")
LANGUAGE = re.compile(r"^[a-z]{2,3}(?:-[A-Z][a-z]{3})?(?:-[A-Z]{2})?$")


def _safe_url(value: str) -> bool:
    if not value or any(char.isspace() for char in value):
        return False
    if value.startswith("#"):
        return bool(IDENTIFIER.fullmatch(value[1:]))
    parsed = urlsplit(value)
    if parsed.scheme == "https":
        return bool(parsed.netloc) and parsed.username is None and parsed.password is None
    if parsed.scheme == "mailto":
        return bool(parsed.path and "@" in parsed.path) and not parsed.netloc
    if parsed.scheme or parsed.netloc or value.startswith(("/", "\\")):
        return False
    parts = value.split("/")
    return bool(value) and all(part not in ("", ".", "..") for part in parts)


def _publication_slug(title: str) -> str:
    normalized = unicodedata.normalize("NFKD", title.strip())
    ascii_title = normalized.encode("ascii", "ignore").decode("ascii").lower()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_title).strip("-")[:120].rstrip("-")
    return slug or "julkaisu"


def _valid_datetime(value: str) -> bool:
    try:
        if "T" in value or " " in value:
            datetime.fromisoformat(value.replace("Z", "+00:00"))
        else:
            date.fromisoformat(value)
        return True
    except ValueError:
        return False


class _StrictFragmentParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[str] = []
        self.rendered_tag_stack: list[str] = []
        self.output: list[str] = []
        self.heading_level: int | None = None
        self.anchor_text_flags: list[bool] = []

    def _fail(self, code: str) -> None:
        raise PublicationError(code)

    def _validate_attributes(self, tag: str, attrs: list[tuple[str, str | None]]) -> str:
        allowed = GLOBAL_ATTRIBUTES | TAG_ATTRIBUTES.get(tag, set())
        seen: set[str] = set()
        rendered: list[tuple[str, str]] = []
        for name, value in attrs:
            if name in seen:
                self._fail("html_duplicate_attribute")
            seen.add(name)
            if name not in allowed or value is None:
                self._fail("html_attribute_not_allowed")
            if len(value) > 2048:
                self._fail("html_attribute_too_long")
            if name == "id" and not IDENTIFIER.fullmatch(value):
                self._fail("html_invalid_id")
            if name == "class" and not CLASS_LIST.fullmatch(value):
                self._fail("html_invalid_class")
            if name == "dir" and value not in {"ltr", "rtl", "auto"}:
                self._fail("html_invalid_dir")
            if name == "lang" and not LANGUAGE.fullmatch(value):
                self._fail("html_invalid_language")
            if name == "role" and value not in SAFE_ROLES:
                self._fail("html_invalid_role")
            if name in {"aria-label", "aria-describedby", "aria-labelledby", "title"} and not value.strip():
                self._fail("html_empty_accessibility_attribute")
            if name in {"href", "cite"} and not _safe_url(value):
                self._fail("html_unsafe_url")
            if name in {"start", "value", "colspan", "rowspan"}:
                if not value.isdigit() or int(value) < 1:
                    self._fail("html_invalid_numeric_attribute")
            if name == "scope" and value not in {"row", "col", "rowgroup", "colgroup"}:
                self._fail("html_invalid_table_scope")
            if name == "datetime" and not _valid_datetime(value):
                self._fail("html_invalid_datetime")
            rendered.append((name, value))
        rendered.sort(key=lambda pair: pair[0])
        return "".join(
            f' {name}="{html.escape(value, quote=True)}"'
            for name, value in rendered
        )

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag not in ALLOWED_TAGS:
            self._fail("html_element_not_allowed")
        parent = self.stack[-1] if self.stack else None
        if parent in INLINE_ONLY_PARENTS and tag in BLOCK_TAGS:
            self._fail("html_invalid_nesting")
        if parent in {"ul", "ol"} and tag != "li":
            self._fail("html_invalid_list_structure")
        if tag == "li" and parent not in {"ul", "ol"}:
            self._fail("html_invalid_list_structure")
        if tag in {"td", "th"} and parent != "tr":
            self._fail("html_invalid_table_structure")
        if tag == "tr" and parent not in {"table", "thead", "tbody", "tfoot"}:
            self._fail("html_invalid_table_structure")
        if tag in {"thead", "tbody", "tfoot", "caption"} and parent != "table":
            self._fail("html_invalid_table_structure")
        if tag in {"dt", "dd"} and parent != "dl":
            self._fail("html_invalid_definition_list")
        if tag == "figcaption" and parent != "figure":
            self._fail("html_invalid_figure")
        if tag == "a" and "a" in self.stack:
            self._fail("html_nested_anchor")
        if tag == "h1":
            self._fail("html_fragment_h1_not_allowed")
        rendered_tag = tag
        if tag.startswith("h") and len(tag) == 2 and tag[1].isdigit():
            requested_level = int(tag[1])
            # The published page already has an h1 title. Start fragment
            # headings at h2 and compress skipped levels instead of rejecting
            # otherwise publishable content.
            level = 2 if self.heading_level is None else min(requested_level, self.heading_level + 1)
            rendered_tag = f"h{level}"
            self.heading_level = level
        rendered_attrs = self._validate_attributes(tag, attrs)
        if tag in VOID_TAGS:
            self.output.append(f"<{rendered_tag}{rendered_attrs}>")
            return
        self.output.append(f"<{rendered_tag}{rendered_attrs}>")
        self.stack.append(tag)
        self.rendered_tag_stack.append(rendered_tag)
        if tag == "a":
            self.anchor_text_flags.append(False)

    def handle_endtag(self, tag: str) -> None:
        if tag not in ALLOWED_TAGS or tag in VOID_TAGS:
            self._fail("html_invalid_closing_tag")
        if not self.stack or self.stack[-1] != tag:
            self._fail("html_malformed_nesting")
        if tag == "a":
            if not self.anchor_text_flags or not self.anchor_text_flags[-1]:
                self._fail("html_link_text_required")
            self.anchor_text_flags.pop()
        self.stack.pop()
        rendered_tag = self.rendered_tag_stack.pop()
        self.output.append(f"</{rendered_tag}>")

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag not in VOID_TAGS:
            self._fail("html_self_closing_element_not_allowed")
        self.handle_starttag(tag, attrs)

    def handle_data(self, data: str) -> None:
        parent = self.stack[-1] if self.stack else None
        if parent in {"ul", "ol", "table", "thead", "tbody", "tfoot", "tr"} and data.strip():
            self._fail("html_invalid_container_text")
        if data.strip() and "a" in self.stack and self.anchor_text_flags:
            self.anchor_text_flags[-1] = True
        self.output.append(html.escape(data, quote=False))

    def handle_comment(self, data: str) -> None:
        self._fail("html_comments_not_allowed")

    def handle_decl(self, decl: str) -> None:
        self._fail("html_declaration_not_allowed")

    def unknown_decl(self, data: str) -> None:
        self._fail("html_declaration_not_allowed")

    def handle_pi(self, data: str) -> None:
        self._fail("html_processing_instruction_not_allowed")

    def fragment(self, source: str) -> str:
        try:
            self.feed(source)
            self.close()
        except PublicationError:
            raise
        except Exception as error:
            raise PublicationError("html_parse_failed") from error
        if self.stack:
            self._fail("html_unclosed_element")
        return "".join(self.output)


def validate_html_fragment(content: bytes) -> str:
    """Tarkista, normalisoi otsikkohierarkia ja sarjoita HTML-fragmentti."""
    try:
        source = content.decode("utf-8")
    except UnicodeDecodeError as error:
        raise PublicationError("html_not_utf8") from error
    if not source.strip() or "\x00" in source:
        raise PublicationError("html_empty_or_invalid_text")
    return _StrictFragmentParser().fragment(source.replace("\r\n", "\n").replace("\r", "\n"))


class HtmlPublicationAdapter:
    """Muodosta itsenäinen, saavutettava HTML-sivu yhdestä HTML-artefaktista."""

    accumulates_existing_content = False

    def prepare(
        self,
        *,
        publication_id: str,
        request: dict[str, Any],
        target: dict[str, Any],
        artifacts: dict[str, ArtifactInput],
        existing_content: bytes | None = None,
    ) -> PublicationPayload:
        if len(artifacts) != 1:
            raise PublicationError("html_adapter_requires_single_artifact")
        artifact_id, artifact = next(iter(artifacts.items()))
        if artifact.manifest.get("media_type") != "text/html":
            raise PublicationError("html_adapter_requires_text_html")
        fragment = validate_html_fragment(artifact.content)
        settings = target.get("settings", {})
        if not isinstance(settings, dict):
            raise PublicationError("html_target_settings_invalid")
        unknown = set(settings) - {"title", "description", "language"}
        if unknown:
            raise PublicationError("html_target_setting_not_supported")
        topic_id = request.get("topic_id")
        task_type = request.get("task_type")
        if not isinstance(topic_id, str) or not re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,99}", topic_id):
            raise PublicationError("html_publication_topic_id_required")
        if not isinstance(task_type, str) or not re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,99}", task_type):
            raise PublicationError("html_publication_task_type_required")
        title = settings.get("title") or artifact.manifest.get("title")
        description = settings.get("description", artifact.manifest.get("description", ""))
        language = settings.get("language", "fi")
        if not isinstance(title, str) or not title.strip() or len(title) > 300:
            raise PublicationError("html_publication_title_required")
        if not isinstance(description, str) or len(description) > 2000:
            raise PublicationError("html_publication_description_invalid")
        if not isinstance(language, str) or not LANGUAGE.fullmatch(language):
            raise PublicationError("html_publication_language_invalid")
        if not isinstance(publication_id, str) or not (PUBLICATION_UUID4.fullmatch(publication_id) or (len(publication_id) <= 120 and PUBLICATION_SLUG.fullmatch(publication_id))):
            raise PublicationError("html_publication_id_invalid")
        if not PUBLICATION_UUID4.fullmatch(publication_id) and publication_id != _publication_slug(title):
            raise PublicationError("html_publication_id_title_mismatch")

        title_html = html.escape(title.strip(), quote=True)
        description_html = html.escape(description.strip(), quote=True)
        publication_id_html = html.escape(publication_id, quote=True)
        artifact_id_html = html.escape(artifact_id, quote=True)
        supersedes_id = request.get("supersedes_publication_id")
        if supersedes_id is not None and (
            not isinstance(supersedes_id, str)
            or not (PUBLICATION_UUID4.fullmatch(supersedes_id) or (len(supersedes_id) <= 120 and PUBLICATION_SLUG.fullmatch(supersedes_id)))
        ):
            raise PublicationError("html_supersedes_publication_id_invalid")
        supersedes_meta = (
            f'<meta name="aiheseurain:supersedes-publication-id" content="{html.escape(supersedes_id, quote=True)}">\n'
            if supersedes_id else ""
        )
        created_at = artifact.manifest.get("created_at")
        time_markup = ""
        if created_at:
            if not isinstance(created_at, str) or not _valid_datetime(created_at):
                raise PublicationError("html_artifact_created_at_invalid")
            safe_created_at = html.escape(created_at, quote=True)
            time_markup = f'<p class="publication-date"><time datetime="{safe_created_at}">{safe_created_at}</time></p>'

        document = (
            "<!doctype html>\n"
            f'<html lang="{html.escape(language, quote=True)}">\n'
            "<head>\n"
            '<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'">\n'
            f'<meta name="aiheseurain:publication-id" content="{publication_id_html}">\n'
            f'<meta name="aiheseurain:artifact-id" content="{artifact_id_html}">\n'
            f"{supersedes_meta}"
            f'<title>{title_html}</title>\n'
            f'<meta name="description" content="{description_html}">\n'
            "<style>\n"
            "body{margin:0;font-family:system-ui,sans-serif;line-height:1.6;color:#202124;background:#fff}"
            "main{max-width:72rem;margin:0 auto;padding:2rem 1.25rem}"
            "a{color:#0645ad;text-decoration:underline;text-underline-offset:.15em}"
            "a:focus-visible{outline:3px solid #005fcc;outline-offset:3px}"
            "pre{overflow-x:auto;padding:1rem;background:#f3f4f6}"
            "table{border-collapse:collapse;max-width:100%}"
            "th,td{border:1px solid #777;padding:.4rem .65rem;text-align:start}"
            ".skip-link{position:absolute;left:-10000px;top:auto}"
            ".skip-link:focus{left:1rem;top:1rem;background:#fff;padding:.5rem;z-index:10}"
            ".publication-meta{color:#555;font-size:.9rem}"
            "</style>\n"
            "</head>\n"
            "<body>\n"
            '<a class="skip-link" href="#main-content">Siirry sisältöön</a>\n'
            '<main id="main-content">\n'
            "<article>\n"
            "<header>\n"
            f"<h1>{title_html}</h1>\n"
            f"{time_markup}\n"
            f'<p class="publication-description">{description_html}</p>\n'
            "</header>\n"
            f'<section class="publication-content" aria-label="Julkaisun sisältö">{fragment}</section>\n'
            '<footer class="publication-meta">\n'
            f"<p>Julkaisutunniste: {publication_id_html}</p>\n"
            f"<p>Aineistotunniste: {artifact_id_html}</p>\n"
            "</footer>\n"
            "</article>\n"
            "</main>\n"
            "</body>\n"
            "</html>\n"
        )
        # A stable publication_id identifies the continuing research page.
        # A later run may expand that page in place; same-run retries are guarded
        # by the canonical publication_started event digest in v2_publication.
        if existing_content is not None:
            expected_heading = f"<h1>{html.escape(title)}</h1>".encode("utf-8")
            if expected_heading not in existing_content:
                raise PublicationError("html_publication_slug_collision")
        document_bytes = document.encode("utf-8")
        return PublicationPayload(
            path=f"publications/{topic_id}/{task_type}/{publication_id}/index.html",
            content=document_bytes,
            media_type="text/html",
        )


def register_html_adapter(registry: Any) -> None:
    """Rekisteröi HTML-adapteri yleiseen julkaisukerrokseen."""
    registry.register("html", HtmlPublicationAdapter())
