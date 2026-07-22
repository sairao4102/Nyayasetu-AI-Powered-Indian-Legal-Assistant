import json
import os
import ast

FOLDER = "."   # path to your law JSON files
files = [f for f in os.listdir(FOLDER) if f.endswith(".json")]

standardized_data = []

def normalize_entry(entry, law_type):
    """Convert any entry into the standard schema"""
    if not isinstance(entry, dict):
        return {
            "type": law_type,
            "id": "",
            "title": "",
            "content": str(entry)
        }

    # Pick best fields for id, title, content
    id_field = entry.get("section") or entry.get("ArtNo") or entry.get("ClauseNo") or ""
    title_field = entry.get("section_title") or entry.get("Name") or ""
    content_field = entry.get("section_desc") or entry.get("ArtDesc") or entry.get("ClauseDesc") or ""

    return {
        "type": law_type,
        "id": f"{id_field}".strip(),
        "title": f"{title_field}".strip(),
        "content": f"{content_field}".strip()
    }

for file in files:
    file_path = os.path.join(FOLDER, file)
    law_type = file.replace(" ", "_").replace(".json", "").lower()

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

            # If JSON is stringified (e.g., "[{...}]")
            if isinstance(data, str):
                try:
                    data = ast.literal_eval(data)
                except:
                    data = [{"text": data}]

            # Normalize depending on list/dict
            if isinstance(data, list):
                for entry in data:
                    standardized_data.append(normalize_entry(entry, law_type))
            elif isinstance(data, dict):
                standardized_data.append(normalize_entry(data, law_type))
            else:
                standardized_data.append({
                    "type": law_type,
                    "id": "",
                    "title": "",
                    "content": str(data)
                })

        print(f"✅ Processed {file}")

    except Exception as e:
        print(f"⚠️ Could not process {file}: {e}")

# Save standardized dataset
with open("indian_law_dataset_standardized.json", "w", encoding="utf-8") as f:
    json.dump(standardized_data, f, indent=4, ensure_ascii=False)

print(f"📂 Saved {len(standardized_data)} entries into 'indian_law_dataset_standardized.json'")
