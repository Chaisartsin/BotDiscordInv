"""Validated, multilingual RAG index for the investing-learning bot."""

from __future__ import annotations

import csv
import json
import os
import re
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

import faiss
import numpy as np


PROJECT_DIR = Path(__file__).resolve().parents[1]
KNOWLEDGE_DIR = PROJECT_DIR / "data" / "knowledge"
DATA_DIR = PROJECT_DIR / "data" / "rag"
DATA_DIR.mkdir(parents=True, exist_ok=True)

INDEX_PATH = DATA_DIR / "index.faiss"
META_PATH = DATA_DIR / "meta.json"
MODEL_ID = os.getenv(
    "RAG_EMBEDDING_MODEL",
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
)
MIN_SCORE = float(os.getenv("RAG_MIN_SCORE", "0.34"))
REVIEW_MAX_AGE_DAYS = max(30, int(os.getenv("RAG_REVIEW_MAX_AGE_DAYS", "365")))
SCHEMA_VERSION = 2
EMBEDDING_DIMENSION = 384
LINK_CHECK_PATH = DATA_DIR / "citation_links.json"
DEFAULT_SOURCE_OWNER = "curriculum-owner"
REVIEW_WARNING_DAYS = max(7, int(os.getenv("RAG_REVIEW_WARNING_DAYS", "45")))

REQUIRED_COLUMNS = {
    "id",
    "category",
    "level",
    "title",
    "text",
    "key_points",
    "common_mistake",
    "example",
    "questions",
    "tags",
    "source_name",
    "source_url",
    "reviewed_on",
    "language",
    "approved_for_rag",
    "version",
}

_MODEL = None
_INDEX = None
_META = None
_LAST_LOAD_ERROR = ""


def _model():
    """Load the embedding model only when indexing or retrieval is requested."""
    global _MODEL
    if _MODEL is None:
        from sentence_transformers import SentenceTransformer

        _MODEL = SentenceTransformer(MODEL_ID)
    return _MODEL


def _encode(texts: List[str]) -> np.ndarray:
    embeddings = _model().encode(
        texts,
        show_progress_bar=False,
        normalize_embeddings=True,
    )
    return np.asarray(embeddings, dtype=np.float32)


def _empty_index(dimension: int = EMBEDDING_DIMENSION) -> faiss.Index:
    # Normalized vectors + inner product produce cosine-similarity scores.
    return faiss.IndexFlatIP(dimension)


def _save(index: faiss.Index, meta: Dict[str, Any]) -> None:
    """Atomically replace both index files so interrupted rebuilds stay usable."""
    index_tmp = INDEX_PATH.with_suffix(".faiss.tmp")
    meta_tmp = META_PATH.with_suffix(".json.tmp")
    faiss.write_index(index, str(index_tmp))
    with meta_tmp.open("w", encoding="utf-8") as handle:
        json.dump(meta, handle, ensure_ascii=False, indent=2)
    os.replace(index_tmp, INDEX_PATH)
    os.replace(meta_tmp, META_PATH)


def _load() -> Tuple[faiss.Index, Dict[str, Any]]:
    global _INDEX, _META, _LAST_LOAD_ERROR

    if _INDEX is not None and _META is not None:
        return _INDEX, _META

    if INDEX_PATH.exists() and META_PATH.exists():
        try:
            index = faiss.read_index(str(INDEX_PATH))
            with META_PATH.open("r", encoding="utf-8") as handle:
                meta = json.load(handle)

            docs = meta.get("docs")
            if meta.get("schema_version") != SCHEMA_VERSION:
                raise ValueError("index schema is outdated")
            if meta.get("emb_model") != MODEL_ID:
                raise ValueError("index was created with a different embedding model")
            if not isinstance(docs, list) or len(docs) != index.ntotal:
                raise ValueError("index and metadata counts do not match")

            _INDEX, _META = index, meta
            _LAST_LOAD_ERROR = ""
            return _INDEX, _META
        except Exception as exc:
            _LAST_LOAD_ERROR = str(exc)

    _INDEX = _empty_index()
    _META = {
        "schema_version": SCHEMA_VERSION,
        "emb_model": MODEL_ID,
        "count": 0,
        "docs": [],
    }
    return _INDEX, _META


def _clean(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def _load_link_checks() -> dict[str, dict]:
    if not LINK_CHECK_PATH.exists():
        return {}
    try:
        payload = json.loads(LINK_CHECK_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    links = payload.get("links", {}) if isinstance(payload, dict) else {}
    return links if isinstance(links, dict) else {}


def _review_governance(reviewed_on: object) -> dict[str, Any]:
    reviewed_text = _clean(reviewed_on)
    try:
        reviewed_date = date.fromisoformat(reviewed_text)
        age_days = (datetime.now(timezone.utc).date() - reviewed_date).days
    except ValueError:
        return {
            "review_status": "invalid",
            "review_age_days": None,
            "review_due_on": "",
        }
    due_on = reviewed_date.fromordinal(reviewed_date.toordinal() + REVIEW_MAX_AGE_DAYS)
    status = "future" if age_days < 0 else "outdated" if age_days > REVIEW_MAX_AGE_DAYS else "current"
    return {
        "review_status": status,
        "review_age_days": age_days,
        "review_due_on": due_on.isoformat(),
    }


def _document_with_governance(
    doc: Dict[str, Any],
    link_checks: dict[str, dict] | None = None,
) -> Dict[str, Any]:
    checks = link_checks if link_checks is not None else _load_link_checks()
    review = _review_governance(doc.get("reviewed_on"))
    link = checks.get(str(doc.get("source_url", "")), {})
    link_status = str(link.get("status", "not_checked"))
    source_outdated = review["review_status"] != "current" or link_status == "broken"
    return {
        **doc,
        "version": _clean(doc.get("version")) or "1.0",
        **review,
        "link_status": link_status,
        "link_checked_on": str(link.get("checked_at", ""))[:32],
        "link_http_status": link.get("http_status"),
        "source_outdated": source_outdated,
    }


def _document_from_row(row: Dict[str, str], dataset_file: str) -> Dict[str, str]:
    title = _clean(row["title"])
    language = _clean(row["language"]).lower()
    is_thai = language in {"th", "thai"}
    if is_thai:
        text = "\n".join(
            [
                f"หัวข้อ: {title}",
                f"คำอธิบาย: {_clean(row['text'])}",
                f"ประเด็นสำคัญ: {_clean(row['key_points'])}",
                f"ข้อผิดพลาดที่พบบ่อย: {_clean(row['common_mistake'])}",
                f"ตัวอย่าง: {_clean(row['example'])}",
                f"คำถามที่เกี่ยวข้อง: {_clean(row['questions'])}",
            ]
        )
    else:
        text = "\n".join(
            [
                f"Title: {title}",
                f"Explanation: {_clean(row['text'])}",
                f"Key points: {_clean(row['key_points'])}",
                f"Common mistake: {_clean(row['common_mistake'])}",
                f"Example: {_clean(row['example'])}",
                f"Related questions: {_clean(row['questions'])}",
            ]
        )
    return {
        "id": _clean(row["id"]),
        "category": _clean(row["category"]),
        "level": _clean(row["level"]),
        "title": title,
        "text": text,
        "tags": _clean(row["tags"]),
        "questions": _clean(row["questions"]),
        "source": _clean(row["source_name"]),
        "source_url": _clean(row["source_url"]),
        "reviewed_on": _clean(row["reviewed_on"]),
        "language": "thai" if is_thai else "english",
        "dataset_file": dataset_file,
        "version": _clean(row["version"]),
        "source_owner": _clean(row.get("source_owner")) or DEFAULT_SOURCE_OWNER,
    }


def _embedding_text(doc: Dict[str, str]) -> str:
    if doc.get("language") == "thai":
        keyword_line = f"คำค้นและ English keywords: {doc['tags']}"
        question_line = f"ตัวอย่างคำถาม: {doc['questions']}"
    else:
        keyword_line = f"Search keywords: {doc['tags']}"
        question_line = f"Sample questions: {doc['questions']}"
    return "\n".join(
        [
            doc["title"],
            doc["text"],
            keyword_line,
            question_line,
        ]
    )


def _read_approved_documents() -> Tuple[List[Path], List[Dict[str, str]]]:
    files = sorted(KNOWLEDGE_DIR.glob("RAG_Approved_*.csv"))
    docs: List[Dict[str, str]] = []
    seen_ids = set()
    errors: List[str] = []

    for file_path in files:
        try:
            with file_path.open("r", encoding="utf-8-sig", newline="") as handle:
                reader = csv.DictReader(handle)
                columns = set(reader.fieldnames or [])
                missing_columns = sorted(REQUIRED_COLUMNS - columns)
                if missing_columns:
                    errors.append(
                        f"{file_path.name}: missing columns {', '.join(missing_columns)}"
                    )
                    continue

                for line_number, row in enumerate(reader, start=2):
                    if _clean(row.get("approved_for_rag")).lower() != "yes":
                        continue

                    missing_values = sorted(
                        column
                        for column in REQUIRED_COLUMNS
                        if not _clean(row.get(column))
                    )
                    if missing_values:
                        errors.append(
                            f"{file_path.name}:{line_number}: empty "
                            + ", ".join(missing_values)
                        )
                        continue

                    doc_id = _clean(row["id"])
                    if doc_id in seen_ids:
                        errors.append(
                            f"{file_path.name}:{line_number}: duplicate id {doc_id}"
                        )
                        continue
                    if not _clean(row["source_url"]).startswith("https://"):
                        errors.append(
                            f"{file_path.name}:{line_number}: source_url must use https"
                        )
                        continue
                    try:
                        reviewed_date = date.fromisoformat(_clean(row["reviewed_on"]))
                    except ValueError:
                        errors.append(
                            f"{file_path.name}:{line_number}: reviewed_on must use YYYY-MM-DD"
                        )
                        continue
                    if reviewed_date > datetime.now(timezone.utc).date():
                        errors.append(
                            f"{file_path.name}:{line_number}: reviewed_on cannot be in the future"
                        )
                        continue
                    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,31}", _clean(row["version"])):
                        errors.append(
                            f"{file_path.name}:{line_number}: invalid version"
                        )
                        continue

                    seen_ids.add(doc_id)
                    docs.append(_document_from_row(row, file_path.name))
        except (OSError, csv.Error) as exc:
            errors.append(f"{file_path.name}: {exc}")

    if not files:
        errors.append(f"no approved datasets found in {KNOWLEDGE_DIR}")
    if errors:
        raise ValueError("Dataset validation failed:\n" + "\n".join(errors))
    return files, docs


def rebuild_index() -> Tuple[int, int]:
    """Validate approved CSV rows and rebuild a row-level cosine index."""
    global _INDEX, _META, _LAST_LOAD_ERROR

    files, docs = _read_approved_documents()
    if not docs:
        raise ValueError("No rows marked approved_for_rag=yes were found")

    embeddings = _encode([_embedding_text(doc) for doc in docs])
    index = _empty_index(int(embeddings.shape[1]))
    index.add(embeddings)
    meta: Dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "emb_model": MODEL_ID,
        "dimension": int(embeddings.shape[1]),
        "count": len(docs),
        "dataset_files": [path.name for path in files],
        "docs": docs,
    }
    _save(index, meta)
    _INDEX, _META = index, meta
    _LAST_LOAD_ERROR = ""
    return len(files), len(docs)


def _search_features(text: str) -> set[str]:
    normalized = _clean(text).lower()
    features = set(re.findall(r"[a-z0-9][a-z0-9._-]*", normalized))
    for thai_run in re.findall(r"[ก-๙]+", normalized):
        if len(thai_run) <= 3:
            features.add(thai_run)
        for size in (2, 3):
            features.update(
                thai_run[index : index + size]
                for index in range(max(0, len(thai_run) - size + 1))
            )
    return features


def _lexical_score(query: str, doc: Dict[str, str]) -> float:
    query_features = _search_features(query)
    if not query_features:
        return 0.0

    searchable = " ".join(
        [doc["title"], doc["questions"], doc["tags"], doc["text"]]
    ).lower()
    doc_features = _search_features(searchable)
    overlap = len(query_features & doc_features) / len(query_features)
    exact_bonus = 0.15 if _clean(query).lower() in searchable else 0.0
    return min(1.0, overlap + exact_bonus)


def _title_match_bonus(query: str, title: str) -> float:
    """Reward a clear concept phrase found in the title."""
    normalized_query = _clean(query).lower()
    normalized_title = _clean(re.sub(r"\([^)]*\)", " ", title)).lower()
    question_prefixes = ("what is ", "why should ", "how does ", "ทำไม")
    question_suffixes = ("ต่างกันอย่างไร", "คืออะไร", "อย่างไร")
    core = normalized_query
    for prefix in question_prefixes:
        if core.startswith(prefix):
            core = core[len(prefix) :].strip()
    for suffix in question_suffixes:
        if core.endswith(suffix):
            core = core[: -len(suffix)].strip()
    return 0.12 if len(core) >= 4 and core in normalized_title else 0.0


def retrieve(
    query: str,
    k: int = 6,
    min_score: float | None = None,
    *,
    language: str | None = None,
    include_outdated: bool = False,
) -> List[Dict]:
    """Return grounded rows, ranked by multilingual cosine + lexical overlap.

    When ``language`` is set, only same-language approved entries are returned so
    English and Thai corpora are evaluated independently.
    """
    query = _clean(query)
    if not query or k <= 0:
        return []

    index, meta = _load()
    docs = meta.get("docs", [])
    if index.ntotal == 0 or len(docs) != index.ntotal:
        return []

    language_key = None
    if language is not None:
        language_key = "thai" if str(language).strip().lower() == "thai" else "english"

    candidate_count = min(index.ntotal, max(k * 8, 24))
    distances, indices = index.search(_encode([query]), candidate_count)
    threshold = MIN_SCORE if min_score is None else float(min_score)
    ranked = []

    for cosine, doc_index in zip(distances[0], indices[0]):
        if doc_index < 0 or doc_index >= len(docs):
            continue
        doc = _document_with_governance(docs[int(doc_index)])
        if language_key and doc.get("language") != language_key:
            continue
        if not include_outdated and doc.get("source_outdated"):
            continue
        semantic = max(0.0, min(1.0, float(cosine)))
        lexical = _lexical_score(query, doc)
        title_bonus = _title_match_bonus(query, doc["title"])
        score = min(1.0, (semantic * 0.88) + (lexical * 0.12) + title_bonus)
        if score < threshold:
            continue
        ranked.append((score, title_bonus, semantic, lexical, doc))

    ranked.sort(key=lambda item: (item[0], item[1], item[3], item[2]), reverse=True)
    results: List[Dict] = []
    for rank, (score, title_bonus, semantic, lexical, doc) in enumerate(
        ranked[:k], start=1
    ):
        results.append(
            {
                **doc,
                "rank": rank,
                "score": round(score, 4),
                "semantic_score": round(semantic, 4),
                "lexical_score": round(lexical, 4),
                "title_match_bonus": round(title_bonus, 4),
            }
        )
    return results


FRESHNESS_REPORT_PATH = DATA_DIR / "freshness_report.json"


def monitor_source_freshness(*, write_report: bool = True) -> dict[str, Any]:
    """Automatically summarize review freshness by language without network calls."""
    checks = _load_link_checks()
    try:
        _, docs = _read_approved_documents()
    except ValueError:
        index, meta = _load()
        docs = list(meta.get("docs", []))
        _ = index
    governed = [_document_with_governance(doc, checks) for doc in docs]
    by_language = {
        "english": {"total": 0, "current": 0, "outdated": 0, "due_soon": 0, "broken_links": 0},
        "thai": {"total": 0, "current": 0, "outdated": 0, "due_soon": 0, "broken_links": 0},
    }
    warnings = []
    for doc in governed:
        language = "thai" if doc.get("language") == "thai" else "english"
        row = by_language[language]
        row["total"] += 1
        if doc.get("review_status") == "current":
            row["current"] += 1
        else:
            row["outdated"] += 1
        if doc.get("link_status") == "broken":
            row["broken_links"] += 1
        from .RAG_Reliability import days_until_review_due

        remaining = days_until_review_due(doc.get("review_due_on"))
        if remaining is not None and remaining <= REVIEW_WARNING_DAYS:
            if remaining >= 0:
                row["due_soon"] += 1
            warnings.append(
                {
                    "id": doc.get("id"),
                    "language": language,
                    "title": str(doc.get("title", ""))[:120],
                    "source_owner": doc.get("source_owner") or DEFAULT_SOURCE_OWNER,
                    "reviewed_on": doc.get("reviewed_on"),
                    "review_due_on": doc.get("review_due_on"),
                    "days_remaining": remaining,
                    "status": "overdue" if remaining < 0 else "due_soon",
                }
            )
    warnings.sort(key=lambda item: (item["days_remaining"], item["id"]))
    report = {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "review_max_age_days": REVIEW_MAX_AGE_DAYS,
        "review_warning_days": REVIEW_WARNING_DAYS,
        "by_language": by_language,
        "warning_count": len(warnings),
        "warnings": warnings[:50],
        "approval_gate": "approved_for_rag=yes required for index inclusion",
        "human_approval_required": True,
    }
    if write_report:
        temp_path = FRESHNESS_REPORT_PATH.with_suffix(".json.tmp")
        with temp_path.open("w", encoding="utf-8") as handle:
            json.dump(report, handle, ensure_ascii=False, indent=2)
        os.replace(temp_path, FRESHNESS_REPORT_PATH)
    return report


def corpus_language_counts() -> dict[str, Any]:
    """Count approved knowledge rows independently for English and Thai."""
    files, docs = _read_approved_documents()
    counts = {"english": 0, "thai": 0}
    categories: dict[str, dict[str, int]] = {"english": {}, "thai": {}}
    for doc in docs:
        language = "thai" if doc.get("language") == "thai" else "english"
        counts[language] += 1
        category = str(doc.get("category") or "unknown")
        categories[language][category] = categories[language].get(category, 0) + 1
    return {
        "files": [path.name for path in files],
        "counts": counts,
        "categories": categories,
        "parity_gap": abs(counts["english"] - counts["thai"]),
    }


def _request_citation(url: str, timeout: float) -> dict:
    checked_at = datetime.now(timezone.utc).isoformat()
    headers = {
        "User-Agent": "InvestLearningBot-CitationValidator/1.0",
        "Accept": "text/html,application/pdf,*/*;q=0.8",
    }
    for method in ("HEAD", "GET"):
        request_headers = dict(headers)
        if method == "GET":
            request_headers["Range"] = "bytes=0-1023"
        request = urllib.request.Request(url, headers=request_headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                status = int(getattr(response, "status", 200) or 200)
            return {
                "status": "valid" if status < 400 else "unavailable",
                "http_status": status,
                "checked_at": checked_at,
                "error": "",
            }
        except urllib.error.HTTPError as exc:
            status = int(exc.code)
            if status in {401, 403}:
                return {
                    "status": "restricted",
                    "http_status": status,
                    "checked_at": checked_at,
                    "error": "access restricted",
                }
            if method == "HEAD":
                continue
            if status in {404, 410}:
                return {
                    "status": "broken",
                    "http_status": status,
                    "checked_at": checked_at,
                    "error": str(exc.reason)[:160],
                }
            return {
                "status": "unavailable",
                "http_status": status,
                "checked_at": checked_at,
                "error": str(exc.reason)[:160],
            }
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            if method == "HEAD":
                continue
            return {
                "status": "unavailable",
                "http_status": None,
                "checked_at": checked_at,
                "error": str(exc)[:160],
            }
    return {
        "status": "unavailable",
        "http_status": None,
        "checked_at": checked_at,
        "error": "citation could not be checked",
    }


def validate_citation_links(timeout: float = 6.0, workers: int = 8) -> dict:
    """Check each unique approved HTTPS citation and cache non-blocking results."""
    global _META
    _, docs = _read_approved_documents()
    urls = sorted({str(doc["source_url"]) for doc in docs})
    results: dict[str, dict] = {}
    with ThreadPoolExecutor(max_workers=max(1, min(16, int(workers)))) as pool:
        futures = {
            pool.submit(_request_citation, url, max(1.0, float(timeout))): url
            for url in urls
        }
        for future in as_completed(futures):
            url = futures[future]
            try:
                results[url] = future.result()
            except Exception as exc:
                results[url] = {
                    "status": "unavailable",
                    "http_status": None,
                    "checked_at": datetime.now(timezone.utc).isoformat(),
                    "error": str(exc)[:160],
                }
    payload = {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "links": results,
    }
    temp_path = LINK_CHECK_PATH.with_suffix(".json.tmp")
    with temp_path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True)
    os.replace(temp_path, LINK_CHECK_PATH)
    if _META is not None:
        _META["docs"] = [
            _document_with_governance(doc, results)
            for doc in _META.get("docs", [])
        ]
    counts = {status: 0 for status in ("valid", "restricted", "broken", "unavailable")}
    for result in results.values():
        status = str(result.get("status", "unavailable"))
        counts[status if status in counts else "unavailable"] += 1
    return {
        "checked_at": payload["checked_at"],
        "total": len(results),
        **counts,
    }


def get_knowledge_governance_status() -> Dict[str, Any]:
    index, meta = _load()
    checks = _load_link_checks()
    docs = [
        _document_with_governance(doc, checks)
        for doc in meta.get("docs", [])
    ]
    review_counts: dict[str, int] = {}
    link_status_by_url: dict[str, str] = {}
    owner_counts: dict[str, int] = {}
    for doc in docs:
        review_counts[doc["review_status"]] = review_counts.get(doc["review_status"], 0) + 1
        link_status_by_url[str(doc.get("source_url", ""))] = doc["link_status"]
        owner = str(doc.get("source_owner") or DEFAULT_SOURCE_OWNER)
        owner_counts[owner] = owner_counts.get(owner, 0) + 1
    link_counts: dict[str, int] = {}
    for status in link_status_by_url.values():
        link_counts[status] = link_counts.get(status, 0) + 1
    from .RAG_Reliability import review_expiry_warning

    expiry_warnings = review_expiry_warning(
        docs,
        warning_days=REVIEW_WARNING_DAYS,
    )
    try:
        language_counts = corpus_language_counts()
    except ValueError:
        language_counts = {"counts": {"english": 0, "thai": 0}}
    return {
        "ready": index.ntotal > 0 and len(docs) == index.ntotal,
        "entries": len(docs),
        "versions": sorted({str(doc.get("version", "")) for doc in docs}),
        "review_max_age_days": REVIEW_MAX_AGE_DAYS,
        "review_warning_days": REVIEW_WARNING_DAYS,
        "review_counts": review_counts,
        "link_counts": link_counts,
        "owner_counts": owner_counts,
        "outdated_entries": sum(bool(doc.get("source_outdated")) for doc in docs),
        "review_expiry_warnings": expiry_warnings[:20],
        "review_expiry_warning_count": len(expiry_warnings),
        "freshness_monitor": monitor_source_freshness(write_report=False),
        "corpus_language_counts": language_counts,
        "last_link_check": max(
            (str(doc.get("link_checked_on", "")) for doc in docs),
            default="",
        ),
        "human_approval_required": True,
    }


def get_index_status() -> Dict[str, Any]:
    index, meta = _load()
    return {
        "ready": index.ntotal > 0 and len(meta.get("docs", [])) == index.ntotal,
        "count": int(index.ntotal),
        "dataset_files": meta.get("dataset_files", []),
        "model": meta.get("emb_model", MODEL_ID),
        "schema_version": meta.get("schema_version"),
        "load_error": _LAST_LOAD_ERROR,
        "governance": get_knowledge_governance_status(),
    }
