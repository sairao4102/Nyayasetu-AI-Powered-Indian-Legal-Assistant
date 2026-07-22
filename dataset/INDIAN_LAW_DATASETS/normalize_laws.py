# normalize_laws.py
import json, os, ast, re
from typing import Any

FOLDER = "."                       # change if your json files are elsewhere
OUTFILE = "indian_law_dataset_standardized_v2.json"

def try_parse_text(s: str):
    """Try multiple safe ways to convert a string to python object (json or python literal).
       Returns parsed object or None if not parseable."""
    if not isinstance(s, str):
        return s
    t = s.strip()
    # quick JSON attempt
    try:
        return json.loads(t)
    except Exception:
        pass
    # try python literal eval (safe for literals)
    try:
        return ast.literal_eval(t)
    except Exception:
        pass
    # heuristic: replace single quotes with double quotes and try json
    if (t.startswith("[") or t.startswith("{")) and ("'" in t):
        try:
            cand = t.replace("'", '"')
            return json.loads(cand)
        except Exception:
            pass
    # last resort: extract first {...} or [...] substring and try to parse that
    m = re.search(r'([\[\{].*[\]\}])', t, flags=re.S)
    if m:
        snippet = m.group(1)
        try:
            return ast.literal_eval(snippet)
        except Exception:
            try:
                return json.loads(snippet.replace("'", '"'))
            except Exception:
                pass
    return None

def flatten_text(obj: Any) -> str:
    """Recursively extract most useful textual content from nested dicts/lists/strings."""
    if obj is None:
        return ""
    if isinstance(obj, str):
        return obj.strip()
    if isinstance(obj, (int, float)):
        return str(obj)
    parts = []
    if isinstance(obj, dict):
        # prefer the obvious fields first (order matters for nice output)
        prefer_keys = ["ArtDesc", "section_desc", "ClauseDesc", "ClauseDesc", "ArtDesc",
                       "description", "text", "content", "Clause", "FollowUp", "Explanations"]
        for k in prefer_keys:
            if k in obj:
                parts.append(flatten_text(obj[k]))
        # then any other values
        for v in obj.values():
            parts.append(flatten_text(v))
    elif isinstance(obj, list):
        for item in obj:
            parts.append(flatten_text(item))
    return "\n".join(p for p in (p.strip() for p in parts) if p)

def get_id_and_title(entry: dict, law_type: str, auto_index: int):
    """Try many possible keys to determine id and title; returns (id_str, title_str)."""
    id_keys = [
        ("section", "Section "),
        ("Section", "Section "),
        ("ArtNo", "Article "),
        ("artno", "Article "),
        ("ClauseNo", "Clause "),
        ("clauseno", "Clause "),
        ("PartNo", "Part "),
        ("partno", "Part "),
        ("chapter", "Chapter "),
        ("id", ""),
        ("Id", "")
    ]
    for k, prefix in id_keys:
        if k in entry and entry[k] not in (None, ""):
            return (f"{prefix}{str(entry[k]).strip()}", str(entry.get("section_title") or entry.get("Name") or entry.get("title") or "").strip())
    # fallback: if entry has numeric 'chapter' and a 'section_title'
    if "section_title" in entry and "chapter" in entry:
        return (f"Chapter {entry.get('chapter')}", str(entry.get("section_title") or ""))
    # Last fallback: generate an id based on law_type and index to keep uniqueness
    return (f"{law_type}_{auto_index}", str(entry.get("Name") or entry.get("title") or ""))

def process_entry(entry: Any, law_type: str, source_file: str, idx_counter: dict):
    """Return list of normalized entries (sometimes one source entry can yield multiple).
       idx_counter is a dict used to generate deterministic fallback ids."""
    out = []
    # If entry is raw string that contains a nested list/dict, try parse
    if isinstance(entry, str):
        parsed = try_parse_text(entry)
        if isinstance(parsed, (list, dict)):
            # recursively process parsed
            if isinstance(parsed, list):
                for item in parsed:
                    out.extend(process_entry(item, law_type, source_file, idx_counter))
            else:
                out.extend(process_entry(parsed, law_type, source_file, idx_counter))
            return out
        else:
            # just a text blob -> create one record
            idx_counter['i'] += 1
            return [{
                "type": law_type,
                "id": f"{law_type}_{idx_counter['i']}",
                "title": "",
                "content": entry.strip(),
                "source": source_file
            }]

    if not isinstance(entry, dict):
        # a plain value -> wrap
        idx_counter['i'] += 1
        return [{
            "type": law_type,
            "id": f"{law_type}_{idx_counter['i']}",
            "title": "",
            "content": str(entry),
            "source": source_file
        }]

    # If dict only has 'text' key -> try parse the text inside it
    if set(entry.keys()) == {"text"} and isinstance(entry.get("text"), str):
        nested = try_parse_text(entry["text"])
        if isinstance(nested, (list, dict)):
            return process_entry(nested, law_type, source_file, idx_counter)
        # else fallback to using the text itself
        idx_counter['i'] += 1
        return [{
            "type": law_type,
            "id": f"{law_type}_{idx_counter['i']}",
            "title": "",
            "content": entry["text"].strip(),
            "source": source_file
        }]

    # Normal dict: build id/title/content
    idx_counter['i'] += 1
    id_val, title_val = get_id_and_title(entry, law_type, idx_counter['i'])
    # Build content: combine common fields and nested lists dicts
    content_parts = []
    # common descriptive fields
    for k in ("ArtDesc", "section_desc", "ClauseDesc", "description", "text", "content", "ArtDesc"):
        if k in entry and entry[k]:
            content_parts.append(str(entry[k]).strip())

    # handle nested lists such as Clauses, SubClauses, Explanations etc
    nested_keys = ["Clauses", "clauses", "SubClauses", "SubClauses", "Explanations", "SubClause", "clauses_list"]
    for nk in nested_keys:
        if nk in entry and entry[nk]:
            content_parts.append(flatten_text(entry[nk]))

    # as a last resort, flatten entire entry (this avoids losing data)
    if not content_parts:
        content_parts.append(flatten_text(entry))

    content = "\n\n".join(p for p in content_parts if p)

    out.append({
        "type": law_type,
        "id": id_val or f"{law_type}_{idx_counter['i']}",
        "title": title_val or "",
        "content": content,
        "source": source_file
    })
    return out

def main():
    files = [f for f in os.listdir(FOLDER) if f.lower().endswith(".json")]
    all_normalized = []
    report = {"files_processed": 0, "entries_created": 0, "files_with_issues": []}

    for fname in files:
        path = os.path.join(FOLDER, fname)
        law_type = fname.replace(" ", "_").replace(".json", "").lower()
        try:
            with open(path, "r", encoding="utf-8") as fh:
                raw = json.load(fh)
        except Exception as e:
            # try reading as text and attempt to parse it
            try:
                with open(path, "r", encoding="utf-8") as fh:
                    txt = fh.read()
                parsed = try_parse_text(txt)
                if parsed is None:
                    report["files_with_issues"].append((fname, "unparseable"))
                    continue
                raw = parsed
            except Exception as e2:
                report["files_with_issues"].append((fname, str(e2)))
                continue

        report["files_processed"] += 1
        idx_counter = {'i': 0}
        # If raw itself is a str that contains a list/dict, try parse
        if isinstance(raw, str):
            maybe = try_parse_text(raw)
            if maybe is not None:
                raw = maybe

        # now raw can be list, dict, or something else
        if isinstance(raw, list):
            for item in raw:
                items = process_entry(item, law_type, fname, idx_counter)
                all_normalized.extend(items)
                report["entries_created"] += len(items)
        elif isinstance(raw, dict):
            items = process_entry(raw, law_type, fname, idx_counter)
            all_normalized.extend(items)
            report["entries_created"] += len(items)
        else:
            # primitive
            items = process_entry(raw, law_type, fname, idx_counter)
            all_normalized.extend(items)
            report["entries_created"] += len(items)

    # Save
    with open(OUTFILE, "w", encoding="utf-8") as outf:
        json.dump(all_normalized, outf, indent=2, ensure_ascii=False)

    print("DONE")
    print(f"Files processed: {report['files_processed']}")
    print(f"Entries created: {report['entries_created']}")
    if report["files_with_issues"]:
        print("Files with issues (check manually):")
        for f, reason in report["files_with_issues"]:
            print(" -", f, ":", reason)
    print("Saved to", OUTFILE)

if __name__ == "__main__":
    main()
