"""Persistent, offline Korean character n-gram search over a local corpus."""

import hashlib
import json
import math
import re
import unicodedata
from pathlib import Path



# High-frequency conversational fragments often match unrelated topics.
_STOP_GRAMS = {"우리", "오늘", "어때", "너무", "에서", "하는", "같아", "하면", "할까"}


def _grams(text: str) -> set[str]:
    words = re.findall(r"\w+", unicodedata.normalize("NFC", text).casefold())
    return {
        word[i : i + n]
        for word in words
        for n in (2, 3)
        for i in range(len(word) - n + 1)
    } - _STOP_GRAMS


def _embed(grams: set[str]) -> list[float]:
    # Stable across Python processes. Signed hashing reduces collision bias.
    vector = [0.0] * 2048
    for gram in grams:
        value = int.from_bytes(hashlib.blake2s(gram.encode(), digest_size=2).digest())
        vector[value % len(vector)] += 1.0 if value & 0x8000 else -1.0
    return vector


def _chunks(data_dir: Path):
    splitter = None
    for path in sorted(data_dir.rglob("*")):
        if path.suffix.lower() not in {".md", ".txt"} or not path.is_file():
            continue
        if not path.resolve().is_relative_to(data_dir.resolve()):
            continue
        name = path.relative_to(data_dir).as_posix()
        body = path.read_text(encoding="utf-8-sig").strip()
        title = path.stem
        source = name
        if body.startswith("# "):
            heading, _, body = body.partition("\n")
            title = heading[2:].strip() or title
        if match := re.search(r"(?m)^출처:[ \t]*(https://\S+)$", body):
            source = match[1]
            body = body[: match.start()] + body[match.end() :]
        body = body.strip()
        if not body:
            continue
        if len(body) > 600:
            if splitter is None:
                from langchain_text_splitters import RecursiveCharacterTextSplitter
                splitter = RecursiveCharacterTextSplitter(chunk_size=600, chunk_overlap=80)
            chunks = splitter.split_text(body)
        else:
            chunks = [body]
        for i, chunk in enumerate(chunks):
            key = f"{name}\0{i}\0{title}\0{source}\0{chunk}"
            yield hashlib.sha256(key.encode()).hexdigest(), chunk, {
                "title": title, "source": source,
            }


COLLECTION = "relationship_ngrams_v2"
SEED = Path(__file__).with_name(COLLECTION + ".json")


def build_seed(data_dir: Path):
    vectors = {}
    for key, chunk, metadata in _chunks(data_dir):
        grams = _grams(metadata["title"] + " " + chunk)
        if grams:
            vectors[key] = [[i, int(v)] for i, v in enumerate(_embed(grams)) if v]
    return vectors


if __name__ == "__main__":
    vectors = build_seed(SEED.parents[1] / "data")
    SEED.write_text(json.dumps(vectors, sort_keys=True) + "\n", encoding="utf-8")


class KnowledgeBase:
    def __init__(self, data_dir: Path, db_dir: Path):
        import chromadb
        from chromadb.config import Settings

        if not data_dir.is_dir():
            raise FileNotFoundError(data_dir)
        self.client = chromadb.PersistentClient(
            path=str(db_dir.resolve()), settings=Settings(anonymized_telemetry=False)
        )
        self.collection = self.client.get_or_create_collection(
            COLLECTION,
            embedding_function=None,
            configuration={"hnsw": {"space": "cosine"}},
        )
        # Content-addressed IDs let unchanged chunks survive restarts.
        stale = set(self.collection.get(include=[])["ids"])
        seed = None
        pending = []
        for key, chunk, metadata in _chunks(data_dir):
            if key in stale:
                stale.remove(key)
                continue
            if seed is None:
                seed = json.loads(SEED.read_text(encoding="utf-8")) if SEED.exists() else {}
            if key in seed:
                vector = [0.0] * 2048
                for i, value in seed[key]:
                    vector[i] = float(value)
            else:
                grams = _grams(metadata["title"] + " " + chunk)
                if not grams:
                    continue
                vector = _embed(grams)
            pending.append((key, vector, chunk, metadata))
            if len(pending) == 256:
                self._write(pending)
                pending.clear()
        if pending:
            self._write(pending)
        if stale:
            self.collection.delete(ids=list(stale))

    def _write(self, rows):
        ids, vectors, documents, metadata = map(list, zip(*rows))
        self.collection.upsert(ids=ids, embeddings=vectors, documents=documents, metadatas=metadata)

    def count(self) -> int:
        return self.collection.count()

    def search(self, query: str, k: int) -> list[dict[str, str]]:
        grams = _grams(query)
        limit = min(self.count(), k * 4)
        if not grams or limit <= 0:
            return []
        results = self.collection.query(
            query_embeddings=[_embed(grams)], n_results=limit,
            include=["documents", "metadatas"],
        )
        # Rerank Chroma candidates by exact cosine to remove hash collisions.
        hits = []
        for chunk, metadata in zip(results["documents"][0], results["metadatas"][0]):
            terms = _grams(metadata["title"] + " " + chunk)
            score = len(grams & terms) / math.sqrt(len(grams) * len(terms))
            # Short topics such as "위로" would disappear in a long paragraph.
            title = _grams(metadata["title"])
            if title:
                topical = len(grams & title) / math.sqrt(len(grams) * len(title))
                score = max(score, 0.75 * topical)
            if score >= 0.06:
                hits.append((score, {**metadata, "excerpt": chunk}))
        hits.sort(key=lambda hit: hit[0], reverse=True)
        return [doc for score, doc in hits[:k] if score >= hits[0][0] * 0.5]
