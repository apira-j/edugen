"""Turns a text into 256 numbers, so that texts with a similar meaning get similar numbers.

The model is WordLlama (MIT licence): one vector for each of 32,000 word pieces, taken from a large
language model and trained again for this use. The vector of a text is the average of its pieces.
It needs 16 MB and no PyTorch, so it runs on a free server.

The files come with the wordllama package. Its own loader is not used, because it tries to download
the tokenizer again.
"""

from functools import lru_cache
from importlib.util import find_spec
from pathlib import Path

import numpy as np
from safetensors.numpy import load_file
from tokenizers import Tokenizer


@lru_cache(maxsize=1)
def model():
    folder = Path(find_spec("wordllama").origin).parent
    vectors = load_file(folder / "weights" / "l2_supercat_256.safetensors")["embedding.weight"]
    return vectors, Tokenizer.from_file(str(folder / "tokenizers" / "l2_supercat_tokenizer_config.json"))


def embed(texts):
    """One row of 256 numbers per text."""
    vectors, tokenizer = model()
    rows = []
    for text in texts:
        pieces = tokenizer.encode(text, add_special_tokens=False).ids
        rows.append(
            vectors[pieces].astype(np.float32).mean(axis=0) if pieces else np.zeros(vectors.shape[1], np.float32)
        )
    return np.array(rows)
