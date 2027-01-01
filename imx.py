import os
import re
import asyncio
import logging
import urllib.parse
from typing import Optional
import httpx

logger = logging.getLogger(__name__)

IMX_UPLOAD_URL = "https://api.imx.to/v1/upload.php"

RE_IMX_THUMB = re.compile(
    r"^(https?://(?:[^/]+\.)?(?:imx\.to|img\.yt))/t/(\d{4}/\d{2}/\d{2}/[^/?#]+)",
    re.IGNORECASE,
)
RE_IMX_DIRECT = re.compile(
    r"^https?://(?:[^/]+\.)?(?:imx\.to|img\.yt)/(?:u/)?i/\d{4}/\d{2}/\d{2}/[^/?#]+\.(?:jpg|jpeg|png|gif|webp)(?:\?.*)?$",
    re.IGNORECASE,
)
RE_IMX_VIEWER = re.compile(
    r"^https?://(?:www\.)?(?:imx\.to|img\.yt)/(?:i/|img-)(\w+)(?:\.html)?/?$",
    re.IGNORECASE,
)
RE_IMX_GALLERY = re.compile(
    r"^https?://(?:www\.)?imx\.to/g/([^/?#]+)/?",
    re.IGNORECASE,
)
RE_DIRECT_HREF = re.compile(
    r'<div\s+style="text-align:center;"\s*>\s*<a\s+href="([^"]+)"',
    re.IGNORECASE,
)
RE_CENTRED_IMG = re.compile(
    r'<img[^>]+class=["\']centred["\'][^>]+src=["\']([^"\']+)["\']',
    re.IGNORECASE,
)
RE_GALLERY_ITEM = re.compile(
    r'href=["\'](https?://(?:www\.)?imx\.to/i/\w+|/i/\w+)["\']',
    re.IGNORECASE,
)

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
    )
}


def get_imx_api_key(override_key: Optional[str] = None) -> str:
    """Return the provided IMX API key or fall back to IMX_API_KEY env var."""
    key = (override_key or "").strip() or os.getenv("IMX_API_KEY", "").strip()
    if not key:
        raise ValueError(
            "IMX.to API key is required. Set IMX_API_KEY in .env or provide it in the request."
        )
    return key


def is_imx_url(url: str) -> bool:
    """Check if a URL belongs to imx.to or img.yt."""
    try:
        host = (urllib.parse.urlparse(url).hostname or "").lower()
        return host == "imx.to" or host.endswith(".imx.to") or host == "img.yt" or host.endswith(".img.yt")
    except Exception:
        return False


def thumb_to_direct(url: str) -> Optional[str]:
    """Convert an imx.to thumbnail URL (/t/YYYY/MM/DD/id.ext) to a direct URL (/i/...)."""
    m = RE_IMX_THUMB.match(url.strip())
    if m:
        return f"{m.group(1)}/i/{m.group(2)}"
    return None


async def resolve_viewer_to_direct(
    url: str,
    client: Optional[httpx.AsyncClient] = None,
) -> str:
    """Resolve an imx.to viewer URL (https://imx.to/i/ID) to its direct image URL."""
    clean_url = url.strip().replace("img.yt", "imx.to")
    own_client = client is None
    if own_client:
        client = httpx.AsyncClient(follow_redirects=True, timeout=20.0, headers=DEFAULT_HEADERS)
    try:
        resp = await client.post(
            clean_url,
            data={"imgContinue": "Continue+to+image+...+"},
        )
        html = resp.text
        match = RE_DIRECT_HREF.search(html) or RE_CENTRED_IMG.search(html)
        if match:
            direct = match.group(1).strip()
            if direct.startswith("http://"):
                direct = "https://" + direct[7:]
            return direct
        raise ValueError(f"Could not extract direct image URL from {clean_url}")
    finally:
        if own_client:
            await client.aclose()


async def expand_gallery_to_viewer_urls(
    gallery_url: str,
    client: Optional[httpx.AsyncClient] = None,
) -> list[str]:
    """Expand an imx.to gallery URL (/g/ID) into viewer URLs (/i/ID)."""
    own_client = client is None
    if own_client:
        client = httpx.AsyncClient(follow_redirects=True, timeout=20.0, headers=DEFAULT_HEADERS)
    try:
        viewer_urls: list[str] = []
        seen: set[str] = set()
        page_num = 1
        base_url = gallery_url.split("?")[0].rstrip("/")

        while True:
            resp = await client.get(base_url, params={"page": page_num})
            html = resp.text
            found_on_page = 0
            for m in RE_GALLERY_ITEM.finditer(html):
                href = m.group(1)
                if href.startswith("/"):
                    href = f"https://imx.to{href}"
                if href not in seen:
                    seen.add(href)
                    viewer_urls.append(href)
                    found_on_page += 1

            if (
                found_on_page == 0
                or 'class="pagination' not in html
                or 'class="disabled">Last' in html
            ):
                break
            page_num += 1
        return viewer_urls
    finally:
        if own_client:
            await client.aclose()


async def convert_imx_to_direct(
    url: str,
    client: Optional[httpx.AsyncClient] = None,
) -> str:
    """Convert any single imx.to image/thumbnail URL to a direct image URL."""
    u = url.strip()
    if RE_IMX_DIRECT.match(u):
        return u

    thumb_converted = thumb_to_direct(u)
    if thumb_converted:
        return thumb_converted

    if RE_IMX_VIEWER.match(u):
        return await resolve_viewer_to_direct(u, client=client)

    # Fallback: if it's an imx.to URL with /t/ anywhere in path
    parsed = urllib.parse.urlparse(u)
    if is_imx_url(u) and "/t/" in parsed.path:
        new_path = parsed.path.replace("/t/", "/i/", 1)
        return urllib.parse.urlunparse(parsed._replace(path=new_path))

    return await resolve_viewer_to_direct(u, client=client)


async def convert_imx_links(urls: list[str]) -> dict:
    """
    Convert a list of imx.to URLs (viewer /i/, thumbnail /t/, /img-, or gallery /g/)
    into direct image URLs.
    """
    expanded_inputs: list[str] = []
    errors: list[str] = []

    async with httpx.AsyncClient(follow_redirects=True, timeout=25.0, headers=DEFAULT_HEADERS) as client:
        for raw in urls:
            u = raw.strip()
            if not u:
                continue
            if RE_IMX_GALLERY.match(u):
                try:
                    gallery_items = await expand_gallery_to_viewer_urls(u, client=client)
                    if not gallery_items:
                        errors.append(f"[{u}] No images found in gallery.")
                    else:
                        expanded_inputs.extend(gallery_items)
                except Exception as exc:
                    errors.append(f"[{u}] {exc}")
            else:
                expanded_inputs.append(u)

        sem = asyncio.Semaphore(6)

        async def _convert_one(source_url: str) -> tuple[Optional[dict], Optional[str]]:
            async with sem:
                try:
                    direct = await convert_imx_to_direct(source_url, client=client)
                    return {"source_url": source_url, "direct_url": direct}, None
                except Exception as exc:
                    return None, f"[{source_url}] {exc}"

        results = await asyncio.gather(*(_convert_one(u) for u in expanded_inputs))

    items: list[dict] = []
    for item, err in results:
        if item:
            items.append(item)
        elif err:
            errors.append(err)

    return {
        "items": items,
        "direct_urls": [item["direct_url"] for item in items],
        "errors": errors,
    }


def _guess_filename_and_mime(url: str, content_type: Optional[str]) -> tuple[str, str]:
    """Infer a valid filename and MIME type for IMX.to upload (JPG, PNG, GIF, WebP)."""
    parsed = urllib.parse.urlparse(url)
    name = os.path.basename(parsed.path) or "image.jpg"
    if "?" in name:
        name = name.split("?")[0]

    ct = (content_type or "").split(";")[0].strip().lower()
    ext_map = {
        "image/jpeg": ".jpg",
        "image/jpg": ".jpg",
        "image/png": ".png",
        "image/gif": ".gif",
        "image/webp": ".webp",
    }
    mime_map = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".gif": "image/gif",
        ".webp": "image/webp",
    }

    _, current_ext = os.path.splitext(name.lower())
    if ct in ext_map:
        mime = ct if ct != "image/jpg" else "image/jpeg"
        if current_ext not in mime_map:
            name = f"{os.path.splitext(name)[0] or 'image'}{ext_map[ct]}"
        return name, mime

    if current_ext in mime_map:
        return name, mime_map[current_ext]

    return f"{name}.jpg", "image/jpeg"


async def _download_source_image(url: str, client: httpx.AsyncClient) -> tuple[bytes, str, str]:
    """Download an image from source URL, adding Referer for hotlink-protected CDNs."""
    headers = dict(DEFAULT_HEADERS)
    parsed = urllib.parse.urlparse(url)
    if parsed.hostname and "imagefap.com" in parsed.hostname:
        headers["Referer"] = "https://www.imagefap.com/"

    resp = await client.get(url, headers=headers)
    if resp.status_code != 200:
        raise ValueError(f"Failed to download image (HTTP {resp.status_code})")

    filename, mime = _guess_filename_and_mime(url, resp.headers.get("content-type"))
    return resp.content, filename, mime


async def upload_single_to_imx(
    source_url: str,
    api_key: str,
    client: httpx.AsyncClient,
    *,
    thumbnail_size: int = 2,
    thumbnail_format: int = 1,
    strip_exif: bool = False,
    create_gallery: bool = False,
    gallery_name: Optional[str] = None,
    gallery_id: Optional[str] = None,
    resolve_direct: bool = True,
) -> dict:
    """Download an image from source_url and upload it to IMX.to."""
    image_bytes, filename, mime = await _download_source_image(source_url, client)

    form_data: dict[str, str] = {
        "thumbnail_size": str(thumbnail_size),
        "thumbnail_format": str(thumbnail_format),
        "strip_exif": "1" if strip_exif else "0",
        "format": "json",
    }
    if create_gallery:
        form_data["create_gallery"] = "1"
        if gallery_name and gallery_name.strip():
            form_data["gallery_name"] = gallery_name.strip()[:100]
    elif gallery_id and gallery_id.strip():
        form_data["gallery_id"] = gallery_id.strip()

    resp = await client.post(
        IMX_UPLOAD_URL,
        headers={"X-API-Key": api_key},
        data=form_data,
        files={"image": (filename, image_bytes, mime)},
    )

    try:
        payload = resp.json()
    except Exception:
        raise ValueError(f"Invalid JSON from IMX.to (HTTP {resp.status_code})")

    if payload.get("status") != "success":
        raise ValueError(payload.get("message") or "IMX.to upload failed")

    data = payload.get("data") or {}
    image_url = data.get("image_url", "")
    thumbnail_url = data.get("thumbnail_url", "")

    direct_url = ""
    if resolve_direct and image_url:
        try:
            direct_url = await resolve_viewer_to_direct(image_url, client=client)
        except Exception as exc:
            logger.debug("Fallback to thumbnail->direct conversion for %s: %s", image_url, exc)

    if not direct_url and thumbnail_url:
        direct_url = thumb_to_direct(thumbnail_url) or thumbnail_url.replace("/t/", "/i/", 1)

    return {
        "source_url": source_url,
        "image_url": image_url,
        "image_id": data.get("image_id", ""),
        "thumbnail_url": thumbnail_url,
        "direct_url": direct_url or image_url,
        "gallery_id": data.get("gallery_id"),
        "gallery_name": data.get("gallery_name"),
    }


async def upload_urls_to_imx(
    urls: list[str],
    api_key: Optional[str] = None,
    *,
    thumbnail_size: int = 2,
    thumbnail_format: int = 1,
    strip_exif: bool = False,
    create_gallery: bool = False,
    gallery_name: Optional[str] = None,
    gallery_id: Optional[str] = None,
) -> dict:
    """Upload multiple image URLs to IMX.to and return direct links."""
    resolved_key = get_imx_api_key(api_key)
    clean_urls = [u.strip() for u in urls if u and u.strip()]
    if not clean_urls:
        raise ValueError("No URLs provided for IMX.to upload.")

    items: list[dict] = []
    errors: list[str] = []
    created_gallery_id: Optional[str] = gallery_id.strip() if gallery_id else None
    created_gallery_name: Optional[str] = None

    async with httpx.AsyncClient(follow_redirects=True, timeout=60.0) as client:
        start_index = 0
        # If create_gallery is requested, upload the first image sequentially to obtain gallery_id.
        if create_gallery and not created_gallery_id:
            for idx, first_url in enumerate(clean_urls):
                try:
                    res = await upload_single_to_imx(
                        first_url,
                        resolved_key,
                        client,
                        thumbnail_size=thumbnail_size,
                        thumbnail_format=thumbnail_format,
                        strip_exif=strip_exif,
                        create_gallery=True,
                        gallery_name=gallery_name,
                    )
                    items.append(res)
                    created_gallery_id = res.get("gallery_id")
                    created_gallery_name = res.get("gallery_name")
                    start_index = idx + 1
                    break
                except Exception as exc:
                    errors.append(f"[{first_url}] {exc}")
                    start_index = idx + 1

        remaining = clean_urls[start_index:]
        if remaining:
            sem = asyncio.Semaphore(4)

            async def _upload_one(u: str) -> tuple[Optional[dict], Optional[str]]:
                async with sem:
                    try:
                        res = await upload_single_to_imx(
                            u,
                            resolved_key,
                            client,
                            thumbnail_size=thumbnail_size,
                            thumbnail_format=thumbnail_format,
                            strip_exif=strip_exif,
                            create_gallery=False,
                            gallery_id=created_gallery_id,
                        )
                        return res, None
                    except Exception as exc:
                        return None, f"[{u}] {exc}"

            results = await asyncio.gather(*(_upload_one(u) for u in remaining))
            for res, err in results:
                if res:
                    items.append(res)
                elif err:
                    errors.append(err)

    return {
        "items": items,
        "direct_urls": [item["direct_url"] for item in items],
        "gallery_id": created_gallery_id,
        "gallery_name": created_gallery_name,
        "gallery_url": f"https://imx.to/g/{created_gallery_id}" if created_gallery_id else None,
        "errors": errors,
    }
