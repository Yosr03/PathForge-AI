import argparse
import json
import os
import shutil
import zipfile
from pathlib import Path

from huggingface_hub import snapshot_download


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / ".deployment"


def copy_file(source, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)

    if destination.exists():
        if destination.stat().st_size == source.stat().st_size:
            return

    temporary = destination.with_name(destination.name + ".part")
    shutil.copy2(source, temporary)
    temporary.replace(destination)


def extract_file(archive, member, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)

    temporary = destination.with_name(destination.name + ".part")

    with archive.open(member) as source:
        with temporary.open("wb") as target:
            shutil.copyfileobj(source, target)

    temporary.replace(destination)


def prepare_esco(archive_path):
    print("=== ESCO ASSETS ===")

    with zipfile.ZipFile(archive_path) as archive:

        snapshots = [
            name for name in archive.namelist()
            if name.endswith(".snapshot")
        ]

        corpora = [
            name for name in archive.namelist()
            if Path(name).name == "esco_documents_clean.json"
        ]

        assert len(snapshots) == 1
        assert len(corpora) == 1

        extract_file(
            archive,
            snapshots[0],
            ASSETS / "qdrant.snapshot"
        )

        extract_file(
            archive,
            corpora[0],
            ASSETS / "esco_documents_clean.json"
        )

    documents = json.loads(
        (ASSETS / "esco_documents_clean.json")
        .read_text(encoding="utf-8-sig")
    )

    assert len(documents) == 3039

    print("ESCO documents:", len(documents))
    print("Snapshot extracted: OK")


def prepare_hf():
    print("\n=== HUGGING FACE MODELS ===")

    for model in [
        "BAAI/bge-m3",
        "cross-encoder/ms-marco-MiniLM-L-6-v2",
    ]:

        snapshot = Path(
            snapshot_download(
                repo_id=model,
                local_files_only=True
            )
        )

        repository = (
            ASSETS / "hf" / "hub" /
            ("models--" + model.replace("/", "--"))
        )

        destination = (
            repository / "snapshots" / snapshot.name
        )

        count = 0
        size = 0

        for source in snapshot.rglob("*"):
            if source.is_file():
                target = destination / source.relative_to(snapshot)
                copy_file(source, target)

                count += 1
                size += source.stat().st_size

        refs = repository / "refs"
        refs.mkdir(parents=True, exist_ok=True)

        (refs / "main").write_text(
            snapshot.name,
            encoding="ascii"
        )

        assert count > 0

        print("Model:", model)
        print("Files:", count)
        print("Size GB:", round(size / 1e9, 3))
        print("Local model copied: OK")



def prepare_onnx():
    """Prepare pinned ONNX models outside the backend image."""

    models = [
        (
            "Xenova/bge-m3",
            "39a50ffa2f27e804ff4070689c5503830f6c31ed",
            "bge-m3",
        ),
        (
            "Xenova/ms-marco-MiniLM-L-6-v2",
            "a09144355adeed5f58c8ed011d209bf8ee5a1fec",
            "minilm",
        ),
    ]

    for repository, revision, directory in models:

        target = ASSETS / "onnx-models" / directory

        snapshot_download(
            repo_id=repository,
            revision=revision,
            local_dir=str(target),
            allow_patterns=[
                "config.json",
                "tokenizer.json",
                "tokenizer_config.json",
                "special_tokens_map.json",
                "onnx/model_quantized.onnx",
            ],
        )

        assert (target / "tokenizer.json").is_file()
        assert (target / "onnx/model_quantized.onnx").is_file()

        print("ONNX model ready:", repository, revision)


def prepare_ollama():
    print("\n=== OLLAMA MODEL ===")

    source_root = Path(
        os.environ.get("OLLAMA_MODELS")
        or Path.home() / ".ollama" / "models"
    )

    relative_manifest = Path(
        "manifests/registry.ollama.ai/library/gemma2/2b"
    )

    source_manifest = source_root / relative_manifest
    destination_root = ASSETS / "ollama-models"

    manifest = json.loads(
        source_manifest.read_text(encoding="utf-8")
    )

    entries = [manifest["config"], *manifest["layers"]]
    total = 0

    for entry in entries:
        digest = entry["digest"]

        assert digest.startswith("sha256:")

        blob = digest.replace(":", "-", 1)

        source = source_root / "blobs" / blob
        destination = destination_root / "blobs" / blob

        assert source.is_file(), f"Missing blob: {blob}"
        assert source.stat().st_size == entry["size"]

        copy_file(source, destination)

        total += entry["size"]

    copy_file(
        source_manifest,
        destination_root / relative_manifest
    )

    print("Model: gemma2:2b")
    print("Model size GB:", round(total / 1e9, 3))
    print("Ollama assets copied: OK")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--archive",
        type=Path,
        required=True
    )

    args = parser.parse_args()

    ASSETS.mkdir(exist_ok=True)

    prepare_esco(args.archive)
    prepare_onnx()
    prepare_ollama()

    print("\nPRODUCTION ASSETS READY")
