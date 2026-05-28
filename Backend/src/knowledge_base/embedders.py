from typing import Any
from config import EMBED_DIM
#purana
def light_embed(texts: list[str], dim: int = EMBED_DIM) -> list[list[float]]:
    import hashlib
    out = []
    for text in texts:
        vec = []
        for i in range((dim // 32) + 1):
            h = hashlib.sha256((text + f"_{i}").encode()).digest()
            vec.extend(b / 255.0 for b in h)
        out.append(vec[:dim])
    return out

#new
class HuggingFaceEmbedder:
    def __init__(self, model: str = "sentence-transformers/all-MiniLM-L6-v2", token: str | None = None):
        import os
        self.model = model
        self.token = token or os.getenv("HUGGINGFACE_TOKEN")
        self._dim = 384  # all-MiniLM-L6-v2
        self._client: Any = None

    @property
    def dimension(self) -> int:
        return self._dim

    def _get_client(self):
        if self._client is None:
            from huggingface_hub import InferenceClient
            if not self.token:
                raise RuntimeError(
                    "HUGGINGFACE_TOKEN is not set. Get a free token at https://huggingface.co/settings/tokens "
                    "(enable 'Inference API') and set it in .env."
                )
            self._client = InferenceClient(token=self.token)
        return self._client

    def embed(self, texts: list[str]) -> list[list[float]]:
        client = self._get_client()
        out = []
        #HF api ki limits hai
        batch_size = 8
        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]
            try:
                result = client.feature_extraction(text=batch, model=self.model)
                if not batch:
                    continue
                if len(batch) == 1 and result and isinstance(result[0], (int, float)):
                    out.append(result)
                elif result and isinstance(result[0], list):
                    out.extend(result)
                else:
                    out.append(result)
            except Exception as e:
                raise RuntimeError(
                    f"Hugging Face embedding failed: {e}. "
                    "Check HUGGINGFACE_TOKEN and that the model supports feature_extraction."
                ) from e
        return out
