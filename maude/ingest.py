"""Download the openFDA MAUDE snapshot and generate atomic UTF-8 TSV shards.

Run from an empty working directory with Python 3.12 and ijson 3.6.
Each line contains mdr_report_key, text_type_code, narrative, without a header.
Keep download.json and manifest.json with the run. To resume use the same cwd.
"""
import fcntl
import gzip
import hashlib
import json
import os
import subprocess
import time
import zipfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import ijson


def download(url, dest):
    if dest.exists():
        return
    tmp = dest.with_suffix(".part")
    for attempt in range(8):
        while True:
            with open("next-download", "a+") as gate:
                fcntl.flock(gate, fcntl.LOCK_EX)
                gate.seek(0)
                delay = float(gate.read() or 0) - time.time()
                if delay <= 0:
                    gate.truncate(0)
                    gate.write(str(time.time() + 7))
                    break
            time.sleep(delay)
        proc = subprocess.run(["curl", "--silent", "--show-error", "--max-time", "600",
                               "--write-out", "%{http_code} %{header_json}",
                               "--output", str(tmp), url], capture_output=True, text=True)
        status, _, raw = proc.stdout.partition(" ")
        if not proc.returncode and status == "200":
            tmp.replace(dest)
            return
        if not proc.returncode and status not in ("429", "503", "502", "504", "500"):
            raise ValueError(f"HTTP {status} at {url}")
        pause = min(900, 90 * 2**attempt)
        if raw:
            retry = json.loads(raw).get("retry-after", ["0"])[0]
            if retry.isdecimal():
                pause = max(pause, int(retry))
        with open("next-download", "a+") as gate:
            fcntl.flock(gate, fcntl.LOCK_EX)
            gate.seek(0)
            next_at = max(float(gate.read() or 0), time.time() + pause)
            gate.truncate(0)
            gate.write(str(next_at))
        print(f"HTTP {status}, waiting {pause}s", url, flush=True)
    raise RuntimeError(f"Cannot fetch {url}")


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def slug_for(part):
    url = part["file"]
    if not url.startswith("https://download.open.fda.gov/device/event/"):
        raise ValueError(url)
    slug = url.split("/")[-2] + "-" + url.split("/")[-1].split("-")[2]
    if not slug.replace("-", "").replace("_", "").isalnum():
        raise ValueError(slug)
    return slug


def process(part):
    url = part["file"]
    slug = slug_for(part)
    archive = Path("zips") / (slug + ".zip")
    shard = Path("shards") / (slug + ".tsv.gz")
    receipt = Path("receipts") / (slug + ".json")
    if receipt.is_file() and shard.is_file():
        result = json.loads(receipt.read_text())
        if all(result.get(k) == v for k, v in part.items()) and result["shard_sha256"] == digest(shard):
            return slug, result
        raise ValueError(f"Different input or corrupt shard {slug}")
    download(url, archive)
    tmp = shard.with_suffix(".partial")
    n = lines = empty = no_text = 0
    with zipfile.ZipFile(archive) as z, gzip.GzipFile(str(tmp), "wb", compresslevel=1, mtime=0) as out:
        name, = z.namelist()
        with z.open(name) as check:
            version = next(ijson.items(check, "meta.last_updated"))
            if version != part["export_date"]:
                raise ValueError(f"Export changed for {slug}")
        with z.open(name) as data:
            for row in ijson.items(data, "results.item"):
                report = str(row["mdr_report_key"])
                if not report.isdecimal():
                    raise ValueError(f"Invalid key in {slug}")
                n += 1
                before = lines
                for block in row.get("mdr_text") or []:
                    text = " ".join((block.get("text") or "").split())
                    if not text:
                        empty += 1
                        continue
                    kind = " ".join((block.get("text_type_code") or "unspecified").split())
                    out.write(f"{report}\t{kind}\t{text}\n".encode())
                    lines += 1
                no_text += lines == before
    if n != part["records"]:
        raise ValueError(f"{slug} expected {part['records']} records, found {n}")
    result = {**part, "rows": lines, "empty_blocks": empty, "without_text": no_text,
              "zip_sha256": digest(archive), "shard_sha256": digest(tmp)}
    tmp.replace(shard)
    receipt.with_suffix(".tmp").write_text(json.dumps(result))
    receipt.with_suffix(".tmp").replace(receipt)
    return slug, result


def main():
    for directory in ("zips", "receipts", "shards"):
        Path(directory).mkdir(exist_ok=True)
    src = Path("download.json")
    download("https://api.fda.gov/download.json", src)
    dataset = json.loads(src.read_text())["results"]["device"]["event"]
    parts = [dict(p, export_date=dataset["export_date"]) for p in dataset["partitions"]]
    manifest = {"export_date": dataset["export_date"], "expected_records": dataset["total_records"],
                "expected_parts": len(parts), "completed": {}, "errors": []}
    parts.sort(key=lambda p: (not Path(f"zips/{slug_for(p)}.zip").exists(), float(p["size_mb"])))
    with ProcessPoolExecutor(int(os.environ.get("WORKERS", "4"))) as pool:
        pending = {pool.submit(process, p): p["file"] for p in parts}
        for future in as_completed(pending):
            try:
                slug, result = future.result()
                manifest["completed"][slug] = result
                print(len(manifest["completed"]), slug, result["rows"], flush=True)
            except Exception as err:
                print(pending[future], repr(err), flush=True)
                manifest["errors"].append([pending[future], str(err)])
            Path("manifest.tmp").write_text(json.dumps(manifest, sort_keys=True, indent=2))
            Path("manifest.tmp").replace("manifest.json")
    if len(manifest["completed"]) != len(parts) or sum(r["records"] for r in manifest["completed"].values()) != dataset["total_records"]:
        raise SystemExit("Incomplete export. See manifest.json")


if __name__ == "__main__":
    main()
