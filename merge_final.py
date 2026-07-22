import json

# Input files
STRUCTURED_FILE = "law_structured.json"
RAW_FILE = "indian_law_dataset.json"
OUTPUT_FILE = "final_dataset.json"

merged_data = []

# Load structured dataset
with open(STRUCTURED_FILE, "r", encoding="utf-8") as f:
    structured_data = json.load(f)
    print(f"✅ Loaded {len(structured_data)} structured entries")
    merged_data.extend(structured_data)

# Load raw dataset (unstructured)
with open(RAW_FILE, "r", encoding="utf-8") as f:
    raw_data = json.load(f)
    print(f"✅ Loaded {len(raw_data)} raw entries")

    # Wrap unstructured entries in fallback format
    for i, entry in enumerate(raw_data):
        merged_data.append({
            "type": entry.get("type", "raw_fallback"),
            "id": entry.get("id", f"raw_{i}"),
            "title": entry.get("title", "Raw Entry"),
            "content": entry.get("content", str(entry))
        })

# Save merged dataset
with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    json.dump(merged_data, f, indent=4, ensure_ascii=False)

print(f"📂 Final dataset created with {len(merged_data)} entries → {OUTPUT_FILE}")
