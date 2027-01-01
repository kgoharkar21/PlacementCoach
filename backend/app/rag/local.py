"""Optional CPU adapters. Load only pinned local artifacts, lazily and without network calls."""

import json
from collections.abc import Callable
from functools import cached_property
from pathlib import Path
from threading import Lock

from app.core.config import Settings
from app.rag.providers import Completion, Evidence, Providers, Quote
from app.services.resume_parser import LABELS

WEIGHTS = Path(__file__).resolve().parents[3] / ".local/models"


class MiniLM:
    model_id = "local:all-MiniLM-L6-v2@1110a243-onnx-mean-v1"
    dimensions = 384

    def __init__(self) -> None:
        self.lock = Lock()

    @cached_property
    def tokenizer(self):
        from tokenizers import Tokenizer

        tokenizer = Tokenizer.from_file(str(WEIGHTS / "tokenizer.json"))
        tokenizer.no_truncation()
        tokenizer.no_padding()
        return tokenizer

    def prefix_length(self, text: str) -> int:
        with self.lock:
            offsets = self.tokenizer.encode(text, add_special_tokens=False).offsets
        return len(text) if len(offsets) <= 254 else offsets[253][1]

    @cached_property
    def session(self):
        import onnxruntime as ort

        options = ort.SessionOptions()
        options.intra_op_num_threads = 4
        return ort.InferenceSession(
            str(WEIGHTS / "model.onnx"),
            sess_options=options,
            providers=["CPUExecutionProvider"],
        )

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        import numpy as np

        with self.lock:
            tokens = self.tokenizer.encode_batch(texts)
            width = max(len(t.ids) for t in tokens)
            if width > 256:
                raise ValueError("Token budget exceeded")
            ids = np.zeros((len(texts), width), dtype=np.int64)
            mask = np.zeros_like(ids)
            for i, t in enumerate(tokens):
                ids[i, : len(t.ids)] = t.ids
                mask[i, : len(t.ids)] = 1
            hidden = self.session.run(
                None,
                {
                    "input_ids": ids,
                    "attention_mask": mask,
                    "token_type_ids": np.zeros_like(ids),
                },
            )[0]
            pooled = (hidden * mask[:, :, None]).sum(axis=1) / mask.sum(
                axis=1, keepdims=True
            )
            return (pooled / np.linalg.norm(pooled, axis=1, keepdims=True)).tolist()

    def embed_query(self, query: str) -> list[float]:
        return self.embed_documents([query])[0]


class Qwen:
    """Local grammar-constrained inference. QA remains extractive."""

    def __init__(
        self, on_usage: Callable[[dict[str, int]], None] | None = None
    ) -> None:
        self.lock = Lock()
        self.on_usage = on_usage

    @cached_property
    def model(self):
        from llama_cpp import Llama

        return Llama(
            model_path=str(WEIGHTS / "qwen.gguf"),
            n_ctx=4096,
            n_threads=4,
            n_threads_batch=4,
            verbose=False,
            seed=42,
            n_gpu_layers=0,
        )

    def classify_lines(
        self, instructions: str, lines: list[str], labels: list[str]
    ) -> str:
        """One constrained category per source span. The model cannot generate claims."""
        records = {str(i): line for i, line in enumerate(lines, 1)}
        schema = {
            "type": "object",
            "properties": {key: {"enum": labels} for key in records},
            "required": list(records),
            "additionalProperties": False,
        }
        return self.structured(instructions, records, schema, 32 + 12 * len(records))

    def structured(
        self, instructions: str, records: dict, schema: dict, budget: int
    ) -> str:
        """Run a server-defined grammar over delimited, untrusted data."""
        from llama_cpp import LlamaGrammar

        data = (
            json.dumps(records, ensure_ascii=False)
            .replace("<", "\\u003c")
            .replace(">", "\\u003e")
        )
        prompt = (
            "<|im_start|>system\n" + instructions + "<|im_end|>\n"
            "<|im_start|>user\n" + data + "<|im_end|>\n<|im_start|>assistant\n"
        )
        with self.lock:
            if len(self.model.tokenize(prompt.encode(), special=True)) + budget > 4096:
                return "{}"
            try:
                output = self.model.create_completion(
                    prompt,
                    temperature=0,
                    max_tokens=budget,
                    grammar=LlamaGrammar.from_json_schema(
                        json.dumps(schema), verbose=False
                    ),
                )
            finally:
                self.model.reset()
        if self.on_usage:
            self.on_usage(output["usage"])
        return output["choices"][0]["text"]

    def generate_answer(
        self, instructions: str, query: str, evidence: list[Evidence]
    ) -> Completion:
        from llama_cpp import LlamaGrammar

        lines = [
            (item.chunk_id, line.strip())
            for item in evidence
            for line in item.text.splitlines()
            if line.strip() and line.strip().rstrip(":").casefold() not in LABELS
        ]
        if not lines:
            return Completion(quotes=[])
        records = {str(i): line for i, (_, line) in enumerate(lines, 1)}
        data = json.dumps(
            {"question": query, "source_lines": records}, ensure_ascii=False
        )
        # Escape special token delimiters in untrusted input, including ChatML control strings.
        data = data.replace("<", "\\u003c").replace(">", "\\u003e")
        prompt = (
            "<|im_start|>system\n"
            + instructions
            + " Return a JSON object with line, the number of the single most directly supporting line."
            " Return 0 when missing. Never select a section heading alone.<|im_end|>\n"
            "<|im_start|>user\n" + data + "<|im_end|>\n<|im_start|>assistant\n"
        )
        schema = {
            "type": "object",
            "properties": {"line": {"type": "integer"}},
            "required": ["line"],
            "additionalProperties": False,
        }
        with self.lock:
            if len(self.model.tokenize(prompt.encode(), special=True)) > 4050:
                return Completion(quotes=[])
            try:
                output = self.model.create_completion(
                    prompt,
                    temperature=0,
                    max_tokens=20,
                    grammar=LlamaGrammar.from_json_schema(
                        json.dumps(schema), verbose=False
                    ),
                )
            finally:
                self.model.reset()
        if self.on_usage:
            self.on_usage(output["usage"])
        number = json.loads(output["choices"][0]["text"])["line"]
        if type(number) is not int or not 0 <= number <= len(lines):
            raise ValueError("Invalid evidence index")
        if number == 0:
            return Completion(quotes=[])
        chunk_id, text = lines[number - 1]
        return Completion(quotes=[Quote(chunk_id=chunk_id, text=text)])


def configured(cfg: Settings) -> Providers:
    if cfg.app_env == "test":
        return Providers()
    if (
        cfg.rag_embedding_provider == "local"
        and cfg.rag_embedding_model != "all-MiniLM-L6-v2"
    ):
        raise ValueError("Unsupported local embedding model")
    return Providers(
        MiniLM() if cfg.rag_embedding_provider == "local" else None,
        Qwen() if cfg.rag_llm_provider == "local" else None,
    )


async def warm_up(providers: Providers) -> None:
    from app.rag.providers import invoke, vectors

    embed, llm = providers.embedding, providers.llm
    if not isinstance(embed, MiniLM) or not isinstance(llm, Qwen):
        raise TypeError("Missing local providers")
    vectors([await invoke(embed.embed_query, "ready")], 1, 384)
    raw = await invoke(
        llm.classify_lines, "Assign the only allowed label.", ["ready"], ["ok"]
    )
    if json.loads(raw) != {"1": "ok"}:
        raise RuntimeError("Local generation probe failed")
