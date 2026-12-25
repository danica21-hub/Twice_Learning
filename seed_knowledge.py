from pathlib import Path

from document_loader import load_document
from rag_service import index_document


if __name__ == "__main__":
    samples = Path(__file__).resolve().parent / "knowledge_samples"
    for path in sorted(p for p in samples.iterdir() if p.suffix.lower() in {".md", ".txt", ".pdf"} and p.is_file()):
        raw = path.read_bytes()
        count = index_document(path.name, pages=load_document(path.name, raw), original=raw)
        print(f"{path.name}：已索引 {count} 个片段")
