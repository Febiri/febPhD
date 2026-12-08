"""Supabase REST persistence mirror.

When a Supabase project URL and a *service_role* key are configured, synced
papers are upserted straight into the ``papers`` table over the PostgREST API.
The service_role key bypasses Row Level Security, which is required here because
the public ``anon`` role is denied access to ``public.papers``.

This module is intentionally dependency-light (only ``requests``) and is a
no-op unless fully configured, so it can never break the local/SQLite flow.
"""

import os
import re
import logging
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger("supabase_store")

TABLE = "papers"
_TIMEOUT = 20

# Column name -> value candidates we are willing to transmit. Anything not
# present in the live table is pruned automatically at runtime, so schema drift
# never causes a hard failure.
CANDIDATE_COLUMNS = [
    "zotero_item_key",
    "title",
    "authors",
    "abstract",
    "publication_year",
    "journal",
    "pdf_path",
    "has_pdf",
    "summary_text",
    "summary_problem",
    "summary_methodology",
    "summary_results",
    "summary_limitations",
    "full_text",
    "audio_mode",
    "audio_path",
    "audio_duration",
    "summary_audio_path",
    "summary_audio_duration",
    "full_audio_path",
    "full_audio_duration",
    "voice_used",
    "status",
    "error_message",
    "created_at",
    "updated_at",
]

# Never transmit these: server-managed id or derived/UI-only fields.
_NEVER_SEND = {"id", "has_full_text", "has_summary_audio", "has_full_audio"}

_COL_ERR_RE = re.compile(r"Could not find the '([^']+)' column")


def _is_privilege_error(text: str) -> bool:
    t = (text or "").lower()
    return "42501" in t or "permission denied" in t or "grant " in t


def get_config() -> Tuple[str, str]:
    """Return (project_url, service_key) from the environment."""
    url = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
    key = (
        os.getenv("SUPABASE_SERVICE_KEY", "").strip()
        or os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()
        or os.getenv("SUPABASE_SERVICE_ROLE", "").strip()
    )
    return url, key


def _base_url() -> str:
    url, _ = get_config()
    return f"{url}/rest/v1/{TABLE}"


def _headers(extra: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    _, key = get_config()
    headers = {
        "apikey": key,
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
    }
    if extra:
        headers.update(extra)
    return headers


def is_configured() -> bool:
    url, key = get_config()
    return bool(url and key)


def fetch_columns() -> Optional[set]:
    """Best-effort introspection of the live table columns.

    Returns a set of column names, or ``None`` if it cannot be determined
    (e.g. an empty table). In the ``None`` case callers fall back to
    candidate columns + prune-on-error.
    """
    if not is_configured():
        return None
    try:
        import requests

        r = requests.get(
            _base_url(),
            headers=_headers(),
            params={"select": "*", "limit": "1"},
            timeout=_TIMEOUT,
        )
        if r.status_code == 200:
            rows = r.json()
            if isinstance(rows, list) and rows:
                return set(rows[0].keys())
    except Exception as e:  # pragma: no cover - network best effort
        logger.warning(f"Supabase column introspection failed: {e}")
    return None


def _build_body(paper: Dict[str, Any], columns: Optional[set]) -> Dict[str, Any]:
    body: Dict[str, Any] = {}
    for col in CANDIDATE_COLUMNS:
        if col in _NEVER_SEND:
            continue
        if columns is not None and col not in columns:
            continue
        if col in paper:
            body[col] = paper[col]
    return body


def _prune_column(body: Dict[str, Any], text: str) -> bool:
    m = _COL_ERR_RE.search(text or "")
    if not m:
        return False
    col = m.group(1)
    if col in body:
        body.pop(col, None)
        logger.warning(f"Supabase table has no '{col}' column; pruning it and retrying.")
        return True
    return False


def _upsert_one(paper: Dict[str, Any], columns: Optional[set]) -> Tuple[str, Optional[str]]:
    """Insert or update a single paper. Returns (action, error)."""
    import requests

    body = _build_body(paper, columns)
    if not body:
        return "skipped", "no mappable columns"
    if not body.get("title"):
        return "skipped", "missing title"

    key = paper.get("zotero_item_key")

    # No stable key -> plain insert.
    if not key:
        for _ in range(6):
            r = requests.post(
                _base_url(),
                headers=_headers({"Prefer": "return=minimal"}),
                json=body,
                timeout=_TIMEOUT,
            )
            if r.status_code in (200, 201, 204):
                return "inserted", None
            if _prune_column(body, r.text):
                continue
            return "error", f"POST {r.status_code}: {r.text[:200]}"
        return "error", "too many unknown columns"

    # Try update first (works without needing a unique constraint).
    for _ in range(6):
        r = requests.patch(
            _base_url(),
            headers=_headers({"Prefer": "return=representation"}),
            params={"zotero_item_key": f"eq.{key}"},
            json=body,
            timeout=_TIMEOUT,
        )
        if r.status_code in (200, 201):
            try:
                data = r.json()
            except Exception:
                data = None
            if data:
                return "updated", None
            break  # no existing row -> fall through to insert
        if _prune_column(body, r.text):
            continue
        return "error", f"PATCH {r.status_code}: {r.text[:200]}"

    # Insert new row.
    for _ in range(6):
        r = requests.post(
            _base_url(),
            headers=_headers({"Prefer": "return=minimal"}),
            json=body,
            timeout=_TIMEOUT,
        )
        if r.status_code in (200, 201, 204):
            return "inserted", None
        if _prune_column(body, r.text):
            continue
        return "error", f"POST {r.status_code}: {r.text[:200]}"
    return "error", "too many unknown columns"


def count() -> Optional[int]:
    """Exact row count in the Supabase ``papers`` table (None if unavailable)."""
    if not is_configured():
        return None
    try:
        import requests

        r = requests.head(
            _base_url(),
            headers=_headers({"Prefer": "count=exact"}),
            params={"select": "id"},
            timeout=_TIMEOUT,
        )
        cr = r.headers.get("Content-Range", "")
        if "/" in cr:
            total = cr.split("/")[-1]
            if total not in ("*", ""):
                return int(total)
    except Exception as e:  # pragma: no cover
        logger.warning(f"Supabase count failed: {e}")
    return None


def status() -> Dict[str, Any]:
    url, key = get_config()
    role = None
    if key:
        try:
            import base64
            import json

            part = key.split(".")[1]
            part += "=" * (-len(part) % 4)
            role = json.loads(base64.urlsafe_b64decode(part)).get("role")
        except Exception:
            role = None
    result = {
        "configured": is_configured(),
        "project": url.split("//")[-1] if url else None,
        "key_role": role,
        "table": TABLE,
        "reachable": None,
        "count": None,
        "error": None,
        "needs_grant": False,
    }
    if is_configured():
        try:
            import requests

            r = requests.get(
                _base_url(),
                headers=_headers({"Prefer": "count=exact"}),
                params={"select": "*", "limit": "1"},
                timeout=_TIMEOUT,
            )
            if r.status_code == 200:
                result["reachable"] = True
                result["count"] = count()
            else:
                result["reachable"] = False
                result["error"] = (r.text or "")[:300]
                result["needs_grant"] = _is_privilege_error(r.text)
        except Exception as e:  # pragma: no cover
            result["reachable"] = False
            result["error"] = str(e)[:300]
    return result


def sync_papers(papers: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Upsert every paper into Supabase. Returns a summary dict."""
    if not is_configured():
        return {
            "enabled": False,
            "reason": "SUPABASE_URL + SUPABASE_SERVICE_KEY not configured",
            "synced": 0,
            "inserted": 0,
            "updated": 0,
            "errors": [],
            "total_in_supabase": None,
        }

    columns = fetch_columns()
    inserted = updated = skipped = 0
    errors: List[Dict[str, str]] = []
    needs_grant = False

    for paper in papers:
        try:
            action, err = _upsert_one(paper, columns)
        except Exception as e:  # pragma: no cover
            action, err = "error", str(e)
        if action == "inserted":
            inserted += 1
        elif action == "updated":
            updated += 1
        elif action == "skipped":
            skipped += 1
        else:
            if len(errors) < 10:
                errors.append({"title": (paper.get("title") or "")[:120], "error": err or "unknown"})
            logger.warning(f"Supabase upsert failed for '{paper.get('title')}': {err}")
            if _is_privilege_error(err or ""):
                # Every row will fail the same way; stop instead of hammering.
                needs_grant = True
                break

    total = None if needs_grant else count()
    synced = inserted + updated
    result = {
        "enabled": True,
        "synced": synced,
        "inserted": inserted,
        "updated": updated,
        "skipped": skipped,
        "errors": errors,
        "total_in_supabase": total,
        "needs_grant": needs_grant,
        "matched_all": total is not None and total >= len(papers) - skipped,
    }
    if needs_grant:
        result["hint"] = (
            "The service_role key is valid, but the papers table is missing GRANTs. "
            "Run once in the Supabase SQL Editor: "
            "GRANT USAGE ON SCHEMA public TO anon, authenticated, service_role; "
            "GRANT SELECT, INSERT, UPDATE, DELETE ON public.papers TO service_role, authenticated; "
            "GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO service_role, authenticated; "
            "GRANT SELECT ON public.papers TO anon;"
        )
    return result
