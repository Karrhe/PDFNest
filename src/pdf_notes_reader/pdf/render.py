"""Page rasterization with a bounded pixmap cache, a per-page pixel limit and error isolation.

Rasterizing is the expensive step of reading. The reader rebuilds its page widgets whenever the
visible page window moves; this cache makes sure a page is rasterized once per zoom level instead
of on every rebuild.
"""

from __future__ import annotations

import logging
from collections import OrderedDict
from dataclasses import dataclass

import fitz
from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPixmap

from pdf_notes_reader.pdf.render_worker import MAX_PAGE_PIXELS, RenderResult, page_render_scale

__all__ = ["MAX_PAGE_PIXELS", "PageRenderCache", "RenderedPage", "page_render_scale", "rasterize_page", "rendered_page_from_result"]

logger = logging.getLogger(__name__)

# Total device pixels kept for all open PDFs together (about 40 A4 pages at 125% zoom, 2x precision;
# at most roughly 480 MB of pixmaps).
DEFAULT_CACHE_PIXELS = 120_000_000


@dataclass
class RenderedPage:
    pixmap: QPixmap
    display_size: QSize
    error: str = ""

    @property
    def device_pixels(self) -> int:
        return self.pixmap.width() * self.pixmap.height()


def rendered_page_from_result(result: RenderResult, page_width_pt: float, page_height_pt: float, zoom: float) -> RenderedPage:
    """Turns a worker's raw RGB samples into a pixmap (main thread only: QPixmap is GUI-bound)."""
    image = QImage(result.samples, result.width, result.height, result.stride, QImage.Format_RGB888)
    pixmap = QPixmap.fromImage(image)
    del image
    pixmap.setDevicePixelRatio(result.scale)
    display_size = QSize(max(1, round(page_width_pt * zoom)), max(1, round(page_height_pt * zoom)))
    return RenderedPage(pixmap=pixmap, display_size=display_size)


def _zoom_key(value: float) -> int:
    return round(value * 10000)


class PageRenderCache:
    """Rendered pages of every open PDF, least recently used first, within one pixel budget.

    Like a browser keeping recently viewed tabs in memory, switching back to another open PDF shows
    its pages at once instead of rendering them again. A closed or re-opened document must be
    dropped with ``forget``; the cache keeps a reference to every document it holds pages of, so a
    closed document's identity cannot be reused by a new one while its pages are still here.
    """

    def __init__(self, *, max_pixels: int = DEFAULT_CACHE_PIXELS) -> None:
        self.max_pixels = max_pixels
        self._entries: OrderedDict[tuple[int, int, int, int], RenderedPage] = OrderedDict()
        self._documents: dict[int, fitz.Document] = {}
        self._pixels = 0
        self.rasterizations = 0

    def clear(self) -> None:
        self._entries.clear()
        self._documents.clear()
        self._pixels = 0

    def forget(self, document: fitz.Document | None) -> None:
        """Drops the pages of a document that was closed or replaced."""
        if document is None or self._documents.pop(id(document), None) is None:
            return
        doc_key = id(document)
        for key in [key for key in self._entries if key[0] == doc_key]:
            self._pixels -= self._entries.pop(key).device_pixels

    def _key(self, document: fitz.Document, page_index: int, zoom: float, render_scale: float) -> tuple[int, int, int, int]:
        return (id(document), page_index, _zoom_key(zoom), _zoom_key(render_scale))

    def _holds(self, document: fitz.Document | None) -> bool:
        return document is not None and self._documents.get(id(document)) is document

    def has(self, document: fitz.Document | None, page_index: int, zoom: float, render_scale: float) -> bool:
        """True when ``render`` would return a cached page without rasterizing."""
        return self._holds(document) and self._key(document, page_index, zoom, render_scale) in self._entries

    def documents(self) -> int:
        """How many documents have pages in the cache."""
        return len({key[0] for key in self._entries})

    def preview(self, document: fitz.Document | None, page_index: int) -> RenderedPage | None:
        """The most recent render of a page at any zoom, shown scaled while the exact one renders."""
        if not self._holds(document):
            return None
        doc_key = id(document)
        for (cached_doc, cached_page, _zoom, _scale), rendered in reversed(self._entries.items()):
            if cached_doc == doc_key and cached_page == page_index:
                return rendered
        return None

    def store(self, document: fitz.Document, page_index: int, zoom: float, render_scale: float, rendered: RenderedPage) -> None:
        """Adds a page rasterized elsewhere (a render worker)."""
        if rendered.error or document is None:
            return
        self._add(self._key(document, page_index, zoom, render_scale), document, rendered)

    def render(self, document: fitz.Document, page_index: int, zoom: float, render_scale: float) -> RenderedPage:
        key = self._key(document, page_index, zoom, render_scale)
        if self._holds(document):
            cached = self._entries.get(key)
            if cached is not None:
                self._entries.move_to_end(key)
                return cached
        rendered = rasterize_page(document, page_index, zoom, render_scale)
        self.rasterizations += 1
        if not rendered.error:
            self._add(key, document, rendered)
        return rendered

    def _add(self, key: tuple[int, int, int, int], document: fitz.Document, rendered: RenderedPage) -> None:
        held = self._documents.get(key[0])
        if held is not None and held is not document:
            self.forget(held)  # defensive: an id reused by a new document never shows old pages
        self._documents[key[0]] = document
        old = self._entries.pop(key, None)
        if old is not None:
            self._pixels -= old.device_pixels
        self._entries[key] = rendered
        self._pixels += rendered.device_pixels
        self._evict()

    def _evict(self) -> None:
        while self._pixels > self.max_pixels and len(self._entries) > 1:
            key, old = self._entries.popitem(last=False)
            self._pixels -= old.device_pixels
            if not any(other[0] == key[0] for other in self._entries):
                self._documents.pop(key[0], None)

    def __len__(self) -> int:
        return len(self._entries)

def rasterize_page(document: fitz.Document, page_index: int, zoom: float, render_scale: float) -> RenderedPage:
    """Renders one page. A broken page yields an error placeholder instead of raising."""
    try:
        page = document.load_page(page_index)
        rect = page.rect
        scale = page_render_scale(rect.width, rect.height, zoom, render_scale)
        render_zoom = zoom * scale
        pix = page.get_pixmap(matrix=fitz.Matrix(render_zoom, render_zoom), alpha=False, colorspace=fitz.csRGB)
        # The QImage wraps MuPDF's buffer without copying; fromImage makes the one copy we keep,
        # while ``pix`` is still alive.
        image = QImage(pix.samples_mv, pix.width, pix.height, pix.stride, QImage.Format_RGB888)
        pixmap = QPixmap.fromImage(image)
        del image, pix
        pixmap.setDevicePixelRatio(scale)
        display_size = QSize(max(1, round(rect.width * zoom)), max(1, round(rect.height * zoom)))
        return RenderedPage(pixmap=pixmap, display_size=display_size)
    except Exception as exc:  # MuPDF raises many error types for damaged content.
        logger.warning("Could not render page %s: %s", page_index + 1, exc)
        return error_page(document, page_index, zoom, str(exc) or type(exc).__name__)


def error_page(document: fitz.Document, page_index: int, zoom: float, message: str) -> RenderedPage:
    try:
        rect = document.load_page(page_index).rect
        width, height = rect.width, rect.height
    except Exception:
        width, height = 595.0, 842.0
    size = QSize(max(1, round(width * zoom)), max(1, round(height * zoom)))
    pixmap = QPixmap(size)
    pixmap.fill(QColor("#f3f0e8"))
    painter = QPainter(pixmap)
    painter.setPen(QColor("#8a5a00"))
    painter.drawText(pixmap.rect().adjusted(16, 16, -16, -16), Qt.AlignCenter | Qt.TextWordWrap, f"Page {page_index + 1} could not be displayed.\n\n{message}")
    painter.end()
    return RenderedPage(pixmap=pixmap, display_size=size, error=message)
