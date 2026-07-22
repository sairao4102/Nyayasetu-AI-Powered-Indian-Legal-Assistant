import json
import os
import ast

FOLDER = "."  # path to your law JSON files
files = [f for f in os.listdir(FOLDER) if f.endswith(".json")]

standardized_data = []

def flatten_content(entry):
    """Recursively collect all text from entry (clauses, subclauses, explanations)."""
    texts = []
    if isinstance(entry, dict):
        for k, v in entry.items():
            if isinstance(v, (dict, list)):
                texts.append(flatten_content(v))
            elif isinstance(v, str):
                if "desc" in k.lower() or "explanation" in k.lower():
                    texts.append(v.strip())
    elif isinstance(entry, list):
        for item in entry:
            texts.append(flatten_content(item))
    return " ".join([t for t in texts if t])

def normalize_entry(entry, law_type):
    if not isinstance(entry, dict):
        return {
            "type": law_type,
            "id": "",
            "title": "",
            "content": str(entry)
        }

    # Try mapping fields
    id_field = entry.get("section") or entry.get("ArtNo") or entry.get("ClauseNo") or ""
    title_field = entry.get("section_title") or entry.get("Name") or ""
    content_field = entry.get("section_desc") or entry.get("ArtDesc") or entry.get("ClauseDesc") or ""

    # Also collect nested content (clauses, subclauses, explanations)
    nested_text = flatten_content(entry)

    return {
        "type": law_type,
        "id": str(id_field).strip(),
        "title": str(title_field).strip(),
        "content": (str(content_field).strip() + " " + nested_text).strip()
    }

for file in files:
    law_type = file.replace(" ", "_").replace(".json", "").lower()
    file_path = os.path.join(FOLDER, file)

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        # If it's a string containing list/dict → parse
        if isinstance(data, str):
            try:
                data = ast.literal_eval(data)
            except:
                data = [{"RawText": data}]

        # Normalize
        if isinstance(data, list):
            for entry in data:
                standardized_data.append(normalize_entry(entry, law_type))
        elif isinstance(data, dict):
            standardized_data.append(normalize_entry(data, law_type))
        else:
            standardized_data.append(normalize_entry({"RawText": str(data)}, law_type))

        print(f"✅ Processed {file}")

    except Exception as e:
        print(f"⚠️ Could not process {file}: {e}")

# Save
with open("indian_law_dataset_clean.json", "w", encoding="utf-8") as f:
    json.dump(standardized_data, f, indent=4, ensure_ascii=False)

print(f"📂 Saved {len(standardized_data)} entries into 'indian_law_dataset_clean.json'")
