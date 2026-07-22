import json
import os

# List of JSON files you uploaded
DATASETS = [
    "IPC.json",
    "JUVENILE_JUSTICE.json",
    "MINIMUM_WAGES_ACT.json",
    "MVA.json",
    "NDPC.json",
    "RTI.json",
    "EVIDENCE_ACT.json",
    "COI.json" ,
    "crpc.json" ,
    "iea.json",
    "INDUSTRIAL_DISPUTES_ACT.json",
    "IT_ACT.json"

]

# Map filenames to act types
LAW_TYPE_MAP = {
    "IPC.json": "ipc",
    "JUVENILE_JUSTICE.json": "juvenile_justice_act",
    "MINIMUM_WAGES_ACT.json": "minimum_wages_act",
    "MVA.json": "motor_vehicles_act",
    "NDPC.json": "ndps_act",
    "RTI.json": "rti_act",
    "EVIDENCE_ACT.json": "evidence_act",
    "COI.json":"coi_act",
    "crpc.json":"crpc_act",
    "iea.json":"iea_act",
    "INDUSTRIAL_DISPUTES_ACT.json": "industrial_disputes_act",
    "IT_ACT.json": "it_act"

}

merged_data = []

def normalize_entry(entry, law_type):
    """Convert any structure into standard schema"""
    if isinstance(entry, str):
        return {
            "type": law_type,
            "id": "",
            "title": "",
            "content": entry
        }
    if isinstance(entry, list):
        return {
            "type": law_type,
            "id": "",
            "title": "",
            "content": json.dumps(entry, ensure_ascii=False)
        }
    new_entry = {
        "type": law_type,
        "id": "",
        "title": "",
        "content": ""
    }

    # Try mapping based on common keys across your files
    if "Section" in entry:
        new_entry["id"] = entry.get("Section")
        new_entry["title"] = entry.get("Heading", entry.get("Title", entry.get("Section", "")))
        new_entry["content"] = entry.get("Content", entry.get("Text", ""))
    elif "Article" in entry:
        new_entry["id"] = entry.get("Article")
        new_entry["title"] = entry.get("Heading", entry.get("Article", ""))
        new_entry["content"] = entry.get("Content", entry.get("Text", ""))
    elif "chapter" in entry:
        new_entry["id"] = entry.get("chapter")
        new_entry["title"] = entry.get("chapter")
        new_entry["content"] = entry.get("description", "")
    elif "id" in entry and "content" in entry:
        new_entry["id"] = entry.get("id")
        new_entry["title"] = entry.get("title", entry.get("id"))
        new_entry["content"] = entry.get("content")
    else:
        # fallback → dump the whole entry into content
        new_entry["id"] = entry.get("id", "")
        new_entry["title"] = entry.get("title", "")
        new_entry["content"] = str(entry)

    return new_entry

# Process each file
for dataset_file in DATASETS:
    if not os.path.exists(dataset_file):
        print(f"⚠️ File not found: {dataset_file}, skipping...")
        continue

    with open(dataset_file, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
        except Exception as e:
            print(f"❌ Error reading {dataset_file}: {e}")
            continue

        law_type = LAW_TYPE_MAP.get(dataset_file, "other")
        for entry in data:
            clean_entry = normalize_entry(entry, law_type)
            merged_data.append(clean_entry)

print(f"✅ Loaded and normalized {len(merged_data)} total entries from {len(DATASETS)} files.")

# Save merged dataset
with open("indian_law_dataset.json", "w", encoding="utf-8") as f:
    json.dump(merged_data, f, indent=4, ensure_ascii=False)

print("📂 Saved merged dataset as 'indian_law_dataset.json'")
