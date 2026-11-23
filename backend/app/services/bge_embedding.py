# -*- coding: utf-8 -*-
"""中文向量模型 bge-small-zh-v1.5（ONNX 版）

不依赖 torch，加载只要几秒；模型文件放在 backend/models/bge-small-zh-v1.5-onnx。
第一次用需要把模型文件放好，代码不会自动下载。
"""

from pathlib import Path

import numpy as np
import onnxruntime as ort
from chromadb.api.types import Documents, EmbeddingFunction, Embeddings
from tokenizers import Tokenizer

MODEL_DIR = Path(__file__).resolve().parent.parent.parent / "models" / "bge-small-zh-v1.5-onnx"


class OnnxBgeEmbeddingFunction(EmbeddingFunction[Documents]):
    def __init__(self, model_dir: Path = MODEL_DIR, max_length: int = 512) -> None:
        self._tokenizer = Tokenizer.from_file(str(model_dir / "tokenizer.json"))
        self._tokenizer.enable_truncation(max_length=max_length)
        self._session = ort.InferenceSession(
            str(model_dir / "model.onnx"), providers=["CPUExecutionProvider"]
        )
        self._input_names = {item.name for item in self._session.get_inputs()}

    def __call__(self, input: Documents) -> Embeddings:
        if not input:
            return []

        encodings = [self._tokenizer.encode(doc) for doc in input]
        max_len = max(len(enc.ids) for enc in encodings)
        input_ids = np.zeros((len(encodings), max_len), dtype=np.int64)
        attention_mask = np.zeros_like(input_ids)
        for row, enc in enumerate(encodings):
            input_ids[row, : len(enc.ids)] = enc.ids
            attention_mask[row, : len(enc.ids)] = enc.attention_mask

        feeds = {"input_ids": input_ids, "attention_mask": attention_mask}
        if "token_type_ids" in self._input_names:
            feeds["token_type_ids"] = np.zeros_like(input_ids)

        hidden = self._session.run(None, feeds)[0]
        # bge 系列用 CLS 池化，再做 L2 归一化
        cls = hidden[:, 0]
        norm = np.linalg.norm(cls, axis=1, keepdims=True)
        norm[norm == 0] = 1e-12
        return (cls / norm).astype(np.float32).tolist()

    @staticmethod
    def name() -> str:
        return "onnx-bge-small-zh-v1.5"
