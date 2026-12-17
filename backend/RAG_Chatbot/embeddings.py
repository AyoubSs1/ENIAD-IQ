"""
embeddings.py — Multilingual E5 (small) sentence embeddings via ONNX Runtime.

Why this exists:
  The project deliberately avoids PyTorch (see vector_store.py / summarize.py).
  ChromaDB's built-in ONNXMiniLM_L6_V2 is the *English-trained* all-MiniLM-L6-v2,
  which embeds French documents poorly. This module runs `intfloat/multilingual-e5-small`
  (exported to ONNX by the Xenova project) through onnxruntime — French-capable,
  384-dim, no torch.

E5 prefix convention (matters for quality):
  - documents  -> "passage: <text>"
  - queries    -> "query: <text>"
  We embed each side with the right prefix; see embed(is_query=...).

Model + tokenizer are downloaded once from the HuggingFace hub into the local
HF cache (huggingface_hub is already a ChromaDB dependency).
"""

import logging
import numpy as np

log = logging.getLogger(__name__)

HF_REPO        = "Xenova/multilingual-e5-small"
ONNX_FILE      = "onnx/model.onnx"
TOKENIZER_FILE = "tokenizer.json"
MAX_TOKENS     = 384          # e5 docs are short; 384 keeps memory/latency low
EMBED_DIM      = 384

_embedder = None             # lazy singleton


def get_embedder() -> "E5Embedder":
    """Return a process-wide singleton E5 embedder (loads model on first call)."""
    global _embedder
    if _embedder is None:
        _embedder = E5Embedder()
    return _embedder


class E5Embedder:
    def __init__(self):
        from huggingface_hub import hf_hub_download
        from tokenizers import Tokenizer
        import onnxruntime as ort

        log.info("[E5] Downloading / loading %s …", HF_REPO)
        model_path = hf_hub_download(repo_id=HF_REPO, filename=ONNX_FILE)
        tok_path   = hf_hub_download(repo_id=HF_REPO, filename=TOKENIZER_FILE)

        self.tokenizer = Tokenizer.from_file(tok_path)
        pad_id = self.tokenizer.token_to_id("<pad>")
        if pad_id is None:
            pad_id = 1
        self.tokenizer.enable_truncation(max_length=MAX_TOKENS)
        self.tokenizer.enable_padding(pad_id=pad_id, pad_token="<pad>")

        self.session = ort.InferenceSession(
            model_path, providers=["CPUExecutionProvider"]
        )
        self._input_names = {i.name for i in self.session.get_inputs()}
        log.info("[E5] Ready (inputs=%s).", sorted(self._input_names))

    def embed(self, texts: list[str], is_query: bool = False) -> np.ndarray:
        """Embed a batch of texts. Returns L2-normalized float32 array [n, 384]."""
        if not texts:
            return np.empty((0, EMBED_DIM), dtype=np.float32)

        prefix = "query: " if is_query else "passage: "
        encs = self.tokenizer.encode_batch([prefix + t for t in texts])

        input_ids      = np.array([e.ids for e in encs], dtype=np.int64)
        attention_mask = np.array([e.attention_mask for e in encs], dtype=np.int64)

        ort_inputs = {"input_ids": input_ids, "attention_mask": attention_mask}
        if "token_type_ids" in self._input_names:
            ort_inputs["token_type_ids"] = np.zeros_like(input_ids)

        last_hidden = self.session.run(None, ort_inputs)[0]   # [n, seq, dim]

        # Masked mean pooling
        mask   = attention_mask[..., None].astype(np.float32)
        summed = (last_hidden * mask).sum(axis=1)
        counts = np.clip(mask.sum(axis=1), 1e-9, None)
        mean   = summed / counts

        # L2 normalize (so cosine == dot product)
        norms = np.clip(np.linalg.norm(mean, axis=1, keepdims=True), 1e-9, None)
        return (mean / norms).astype(np.float32)

    def embed_one(self, text: str, is_query: bool = False) -> list[float]:
        return self.embed([text], is_query=is_query)[0].tolist()
