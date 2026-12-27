import importlib
import os
from pathlib import Path

import numpy as np


class OnnxModel:
    def __init__(self, directory, max_length):
        runtime = importlib.import_module("onnxruntime")

        options = runtime.SessionOptions()
        options.intra_op_num_threads = int(os.getenv("ONNX_THREADS", "2"))
        options.inter_op_num_threads = 1
        options.graph_optimization_level = runtime.GraphOptimizationLevel.ORT_ENABLE_ALL

        path = Path(directory)

        self.session = runtime.InferenceSession(
            str(path / "onnx/model_quantized.onnx"),
            sess_options=options,
            providers=["CPUExecutionProvider"],
        )

        self.tokenizer = importlib.import_module("tokenizers").Tokenizer.from_file(
            str(path / "tokenizer.json")
        )

        pad_token = "<pad>"
        pad_id = self.tokenizer.token_to_id(pad_token)
        if pad_id is None:
            pad_token = "[PAD]"
            pad_id = self.tokenizer.token_to_id(pad_token)

        if pad_id is None:
            raise RuntimeError("Tokenizer padding token missing.")

        self.tokenizer.enable_padding(
            pad_id=pad_id,
            pad_token=pad_token,
        )

        self.tokenizer.enable_truncation(max_length=max_length)

    def run(self, inputs):
        encoded = self.tokenizer.encode_batch(inputs)

        available = {
            "input_ids": np.asarray([row.ids for row in encoded], dtype=np.int64),
            "attention_mask": np.asarray(
                [row.attention_mask for row in encoded],
                dtype=np.int64,
            ),
            "token_type_ids": np.asarray(
                [row.type_ids for row in encoded],
                dtype=np.int64,
            ),
        }

        feed = {item.name: available[item.name] for item in self.session.get_inputs()}

        return self.session.run(None, feed)[0]


class OnnxEmbedding(OnnxModel):
    def encode(self, text, normalize_embeddings=True):
        output = self.run([text])

        if output.ndim == 3:
            vector = output[0, 0, :]
        else:
            vector = output[0]

        vector = np.asarray(vector, dtype=np.float32)

        if vector.shape != (1024,):
            raise RuntimeError(f"Unexpected embedding shape: {vector.shape}")

        if normalize_embeddings:
            norm = np.linalg.norm(vector)

            if norm <= 0:
                raise RuntimeError("Invalid embedding norm.")

            vector = vector / norm

        return vector


class OnnxReranker(OnnxModel):
    def predict(self, pairs, batch_size=8, show_progress_bar=False):
        scores = []

        for start in range(0, len(pairs), batch_size):
            batch = pairs[start : start + batch_size]

            logits = self.run(batch).reshape(-1)

            values = 1 / (1 + np.exp(-np.clip(logits, -80, 80)))

            scores.extend(values.tolist())

        return scores


def SentenceTransformer(model_name, device="cpu"):
    if os.getenv("PATHFORGE_INFERENCE") == "onnx":
        if model_name != "BAAI/bge-m3":
            raise ValueError("Unsupported ONNX embedding model.")

        root = Path(os.getenv("ONNX_MODEL_DIR", "/models"))

        return OnnxEmbedding(
            root / "bge-m3",
            max_length=8192,
        )

    module = importlib.import_module("sentence_transformers")

    return module.SentenceTransformer(model_name, device=device)


def CrossEncoder(model_name, device="cpu", max_length=512):
    if os.getenv("PATHFORGE_INFERENCE") == "onnx":
        directories = {
            "BAAI/bge-reranker-base": "bge-reranker-base",
            "cross-encoder/ms-marco-MiniLM-L-6-v2": "minilm",
        }

        if model_name not in directories:
            raise ValueError(f"Unsupported ONNX reranker: {model_name}")

        root = Path(os.getenv("ONNX_MODEL_DIR", "/models"))

        if model_name == "cross-encoder/ms-marco-MiniLM-L-6-v2":
            max_length = int(os.getenv("PATHFORGE_RERANK_MAX_LENGTH", str(max_length)))

            if not 64 <= max_length <= 512:
                raise ValueError("Invalid reranker context length.")

        return OnnxReranker(
            root / directories[model_name],
            max_length=max_length,
        )

    module = importlib.import_module("sentence_transformers")
    return module.CrossEncoder(
        model_name,
        device=device,
        max_length=max_length,
    )
