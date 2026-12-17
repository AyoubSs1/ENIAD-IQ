import json
import torch
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
from tqdm import tqdm

# ==========================
# 1. MODEL (mT5)
# ==========================

MODEL_NAME = "csebuetnlp/mT5_multilingual_XLSum"

print("Loading model...")

tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
model = AutoModelForSeq2SeqLM.from_pretrained(MODEL_NAME)

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
model = model.to(device)

print("Model loaded on:", device)

# ==========================
# 2. LOAD DATASET
# ==========================

documents = []

with open("/home/ayoub/Desktop/PFA/Resume-tache/ocr/ocr_output/dataset.jsonl", "r", encoding="utf-8") as f:
    for line in f:
        if line.strip():
            documents.append(json.loads(line))

print("Total documents:", len(documents))

compte_rendus = [
    doc for doc in documents
    if doc["doc_type"] == "compte_rendu"
]

documents = compte_rendus[:10]

print("Testing on:", len(documents))

# ==========================
# 3. PROMPT FUNCTION
# ==========================

def build_prompt(text):

    prompt = f"""
Summarize this administrative document in one short sentence

Document:
{text}

Summary:
"""

    return prompt

# ==========================
# 4. SUMMARIZATION FUNCTION
# ==========================

def summarize(text):

    prompt = build_prompt(text)

    inputs = tokenizer(
        prompt,
        return_tensors="pt",
        truncation=True,
        max_length=1024
    ).to(device)

    outputs = model.generate(
        **inputs,
        max_new_tokens=120,
        min_new_tokens=20,
        num_beams=6,
        repetition_penalty=2.0,
        length_penalty=1.2,
        early_stopping=True
    )

    summary = tokenizer.decode(
        outputs[0],
        skip_special_tokens=True
    )

    return summary

# ==========================
# 5. RUN ON DATASET
# ==========================

results = []

for doc in tqdm(documents):

    text = doc["text"]

    try:
        summary = summarize(text)

        results.append({
            "filename": doc["filename"],
            "doc_type": doc["doc_type"],
            "summary": summary
        })

    except Exception as e:
        print("Error on:", doc["filename"])
        print(e)

# ==========================
# 6. SAVE OUTPUT
# ==========================

with open("summaries_mt5.json", "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=4)

print("Saved -> summaries_mt5.json")

# ==========================
# 7. DISPLAY RESULTS
# ==========================

for r in results:
    print("\n" + "="*80)
    print("TYPE:", r["doc_type"])
    print("FILE:", r["filename"])
    print("SUMMARY:")
    print(r["summary"])