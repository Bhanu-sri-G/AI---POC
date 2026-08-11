"""
Post-process incremental crawl JSON files:
  1. Find the latest (or specified) incremental JSON
  2. Deduplicate by function name — keep the richest entry (most params, return type, description)
  3. Write output/final_apis_deduplicated.json  — clean, one entry per function
  4. Print a summary report
"""
import json
import sys
import re
from pathlib import Path


OUTPUT_DIR = Path(__file__).parent.parent / "output"
FINAL_FILE = OUTPUT_DIR / "final_apis_deduplicated.json"


def _richness_score(api: dict) -> int:
    """Score an entry by how complete its data is. Higher = better."""
    score = 0
    score += len(api.get("parameters", [])) * 10      # params weighted most
    score += bool(api.get("return_type")) * 5
    score += bool(api.get("return_description")) * 4
    score += bool(api.get("code_snippet")) * 3
    score += min(len(api.get("description", "")), 500) // 50  # up to 10pts for desc
    score += len(api.get("metadata", {}).get("notes", [])) * 2
    return score


def _merge(existing: dict, challenger: dict) -> dict:
    """Return the union of two entries for the same function — best fields win."""
    merged = dict(existing)

    # Parameters: take from whichever has more
    if len(challenger.get("parameters", [])) > len(existing.get("parameters", [])):
        merged["parameters"] = challenger["parameters"]

    # Scalar fields: take non-null / longer value
    for field in ("return_type", "return_description", "code_snippet"):
        ev = existing.get(field) or ""
        cv = challenger.get(field) or ""
        if len(cv) > len(ev):
            merged[field] = challenger[field]

    # Description: prefer longer
    if len(challenger.get("description", "")) > len(existing.get("description", "")):
        merged["description"] = challenger["description"]

    # Module: prefer non-underscore
    if existing.get("module") in (None, "_", "") and challenger.get("module") not in (None, "_", ""):
        merged["module"] = challenger["module"]

    # URL: prefer detail page (.h file or group page) over globals index
    eu = existing.get("url", "")
    cu = challenger.get("url", "")
    if "globals.html" in eu and "globals.html" not in cu:
        merged["url"] = cu

    # Metadata / notes: union
    e_notes = existing.get("metadata", {}).get("notes", [])
    c_notes = challenger.get("metadata", {}).get("notes", [])
    all_notes = list({n for n in e_notes + c_notes})
    if all_notes:
        merged.setdefault("metadata", {})["notes"] = all_notes

    # related_links: union
    e_links = existing.get("related_links", [])
    c_links = challenger.get("related_links", [])
    merged["related_links"] = list(dict.fromkeys(e_links + c_links))

    # deprecated: if either says True, mark True
    if challenger.get("deprecated"):
        merged["deprecated"] = True

    return merged


def find_latest_json() -> Path:
    """Find the latest API JSON file (supports both incremental and header-first formats)."""
    # Try incremental format first
    incremental_files = sorted(OUTPUT_DIR.glob("incremental_apis_p*.json"))
    # Also check for header-first format
    header_first_files = sorted(OUTPUT_DIR.glob("header_first_apis_*.json"))
    
    if not incremental_files and not header_first_files:
        print("ERROR: No API JSON files found in output/")
        print("  Expected: incremental_apis_p*.json or header_first_apis_*.json")
        sys.exit(1)
    
    # Find the most recent file from either format
    candidates = []
    
    for f in incremental_files:
        match = re.search(r'_p(\d+)_', f.name)
        if match:
            candidates.append((f, f.stat().st_mtime))
    
    for f in header_first_files:
        candidates.append((f, f.stat().st_mtime))
    
    # Return the most recently modified file
    latest = max(candidates, key=lambda x: x[1])[0]
    return latest


def process(input_file: Path) -> None:
    print(f"Reading: {input_file}")
    with open(input_file, encoding="utf-8") as f:
        data = json.load(f)

    raw_apis = data.get("apis", [])
    # Handle both formats: page_count (incremental) or statistics.pages_fetched (header-first)
    page_count = data.get("page_count") or data.get("statistics", {}).get("pages_fetched", "?")
    print(f"  Raw entries : {len(raw_apis):,}  (from {page_count} pages)")

    # --- Deduplicate with merging ---
    best: dict[str, dict] = {}
    for api in raw_apis:
        name = api.get("name", "").strip()
        if not name:
            continue
        if name not in best:
            best[name] = api
        else:
            best[name] = _merge(best[name], api)

    unique = list(best.values())

    # --- Clean up bad param names (direction labels used as names) ---
    _BAD_PARAM_NAMES = {'in', 'out', 'in,out', 'in/out', 'inout', '[in]', '[out]', '[in,out]', '[in/out]'}
    cleaned_params = 0
    for api in unique:
        params = api.get("parameters", [])
        good_params = [p for p in params if p.get("name", "").strip().lower().strip('[]') not in _BAD_PARAM_NAMES]
        if len(good_params) < len(params):
            cleaned_params += len(params) - len(good_params)
            api["parameters"] = good_params
    if cleaned_params:
        print(f"  Cleaned {cleaned_params} bad param name artifacts ([in]/[out] used as names)")

    # --- Stats ---
    with_params   = sum(1 for a in unique if a.get("parameters"))
    with_return   = sum(1 for a in unique if a.get("return_type"))
    with_snippet  = sum(1 for a in unique if a.get("code_snippet"))
    from_globals  = sum(1 for a in unique if "globals.html" in a.get("url", ""))
    from_detail   = sum(1 for a in unique if "globals.html" not in a.get("url", ""))

    print(f"\n  After dedup  : {len(unique):,} unique functions")
    print(f"  With params  : {with_params:,} ({with_params*100//len(unique)}%)")
    print(f"  With return  : {with_return:,} ({with_return*100//len(unique)}%)")
    print(f"  With snippet : {with_snippet:,} ({with_snippet*100//len(unique)}%)")
    print(f"  From index   : {from_globals:,} (stubs — no detail page crawled yet)")
    print(f"  From detail  : {from_detail:,} (fully documented)")

    # Sort: detail-page entries first, then stubs; within each group alphabetically
    unique.sort(key=lambda a: (
        1 if "globals.html" in a.get("url", "") and not a.get("parameters") else 0,
        a.get("module") or "ZZZ",
        a.get("name", "")
    ))

    output = {
        "generated_from": str(input_file.name),
        "page_count": page_count,
        "total_unique": len(unique),
        "stats": {
            "with_parameters": with_params,
            "with_return_type": with_return,
            "with_code_snippet": with_snippet,
            "fully_documented": from_detail,
            "stubs_only": from_globals,
        },
        "apis": unique,
    }

    OUTPUT_DIR.mkdir(exist_ok=True)
    with open(FINAL_FILE, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    print(f"\n  Saved → {FINAL_FILE}")
    print(f"\nDone. {len(unique):,} unique API entries ready for vector/graph DB ingestion.")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        input_file = Path(sys.argv[1])
    else:
        input_file = find_latest_json()
        print(f"No file specified — using latest: {input_file.name}")

    process(input_file)
