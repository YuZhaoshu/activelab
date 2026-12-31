"""Prepare one All40 SDK submission directory from the reviewed M2 release."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import tempfile


HERE = Path(__file__).resolve().parent
PROTOCOL = HERE.parents[1] / "config/protocol.json"
EXPECTED = "0e9d5bb52187b456421a9866b80f1364bfb703e54191a5ada430e8a25ed54409"
MODELS = {
    "pi05": ("99999", "Pi0.5 All40", "_CHECKPOINT_METADATA"),
    "history": ("60000", "ActiveLab-VLA All40", "metadata.json"),
}


def save(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")


def inspect_source(source, path):
    if path.resolve(strict=True) != path or source not in path.parents:
        raise ValueError(f"Source must be a real path under the release: {path.name}")
    if not (path.is_dir() or path.is_file()):
        raise ValueError(f"Expected directory or regular file: {path.name}")


def copy_layer(source, path, target):
    inspect_source(source, path)

    def check(directory, names):
        for name in names:
            mode = (Path(directory) / name).lstat().st_mode
            if not (stat.S_ISREG(mode) or stat.S_ISDIR(mode)):
                raise ValueError(f"Links and non-regular files are not permitted: {name}")
        return []

    if path.is_file():
        shutil.copy2(path, target)
    else:
        shutil.copytree(path, target, ignore=check)


def describe(source, mode, horizon):
    raw = PROTOCOL.read_bytes()
    if hashlib.sha256(raw).hexdigest() != EXPECTED:
        raise ValueError("Unexpected Challenge protocol")
    rows = json.loads(raw)["tasks"]
    prompts = {task["instruction"]: task["id"] for task in rows}
    if len(prompts) != 16:
        raise ValueError("Expected 16 distinct Challenge instructions")
    # Both releases use the same All40 dataset. Only the history checkpoint
    # ships its instructions. The pi05-only installation uses group membership
    # as a declared estimate and labels it separately in adapter.json.
    catalogue = source / "weights/60000/assets/tasks.json"
    if mode == "history" or catalogue.is_file():
        inspect_source(source, catalogue)
        known = {t["instruction"] for t in json.loads(catalogue.read_bytes())}
        if len(known) != 40:
            raise ValueError("Expected the All40 instruction catalogue")
        evidence = "All40 tasks.json" if mode == "history" else "shared All40 tasks.json"
    else:
        known = {t["instruction"] for t in rows if t["group"] == "atomic"}
        evidence = "All40 atomic group assumption"
    return dict(mode=mode, horizon=horizon, native_window=50, source_step=50,
                offline_only=True, task_by_prompt=prompts, coverage_source=evidence,
                all40_tasks=[t for p, t in prompts.items() if p in known],
                ood_tasks=[t for p, t in prompts.items() if p not in known])


def prepare(mode, source, dest, horizon=15, submission_id=None, version="v1", without_python=False):
    step, label, metadata = MODELS[mode]
    source = Path(source).resolve(strict=True)
    dest = Path(dest).absolute()
    if dest.resolve() != dest or dest.is_symlink() or dest.exists():
        raise ValueError("Use a new output directory without symlinks")
    if source in dest.parents:
        raise ValueError("Keep the new package outside the read-only M2 release")
    submission_id = submission_id or f"ALL40-{mode.upper()}-{step}"
    if not all(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,63}", item) for item in (submission_id, version)):
        raise ValueError("Invalid submission ID or version")
    if horizon not in (15, 50):
        raise ValueError("Use K=15 or K=50")
    info = describe(source, mode, horizon)
    ckpt = source / "weights" / step
    env = source / "runtime"
    layers = ["src", "third_party", "var"]
    if not without_python:
        layers.append("python")
        interpreter = env / "python/bin/python3.11"
        inspect_source(source, interpreter)
        if not os.access(interpreter, os.X_OK):
            raise ValueError("Missing executable bit on the packed interpreter")
    for path in (ckpt / metadata, ckpt / "assets", ckpt / "params",
                 env / "var/weights/paligemma_tokenizer.model", *(env / key for key in layers)):
        inspect_source(source, path)
    manifest = dict(schema="activelab.challenge.package/1", submission_id=submission_id,
                    version=version, kind="internal-adapter", policy=f"{label} {step}",
                    protocol_sha256=EXPECTED, horizon=horizon, tasks=list(info["task_by_prompt"].values()))
    print(json.dumps(dict(policy=manifest["policy"], horizon=horizon, all40=info["all40_tasks"],
                          ood=info["ood_tasks"], basis=info["coverage_source"])), flush=True)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".prepare-", dir=dest.parent) as tmp:
        package = Path(tmp) / "package"
        weights = package / "weights" / step
        runtime = package / "runtime"
        weights.mkdir(parents=True)
        runtime.mkdir()
        for key in layers:
            print("Copying runtime/" + key, flush=True)
            copy_layer(source, env / key, runtime / key)
        for key in ("assets", metadata, "params"):
            print("Copying weights/" + step + "/" + key, flush=True)
            copy_layer(source, ckpt / key, weights / key)
        shutil.copyfile(HERE / "policy.py", package / "policy.py")
        shutil.copyfile(HERE / (mode + ".py"), runtime / "adapter_native.py")
        save(runtime / "adapter.json", info)
        save(package / "manifest.json", manifest)
        if dest.exists() or dest.is_symlink():
            raise FileExistsError(dest)
        package.rename(dest)
    return dest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=MODELS)
    parser.add_argument("source", type=Path, help="Unpacked All40 M2 root with weights/ and runtime/")
    parser.add_argument("dest", type=Path, help="New package directory outside the source")
    parser.add_argument("--horizon", type=int, choices=(15, 50), default=15)
    parser.add_argument("--submission-id")
    parser.add_argument("--version", default="v1")
    parser.add_argument("--without-python", action="store_true",
                        help="Only when staging the same reviewed Python layer separately")
    args = parser.parse_args()
    os.umask(0o077)
    try:
        print("Prepared", prepare(**vars(args)))
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"Unable to prepare checkpoint: {exc}\n")


if __name__ == "__main__":
    main()
