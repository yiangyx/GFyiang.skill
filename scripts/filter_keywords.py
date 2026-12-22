"""Screen local keyword exports. No network access or ranking predictions."""
import argparse
import csv
import io
import json
import math
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path
from zipfile import BadZipFile


def clean(value):
    return "" if value is None else " ".join(str(value).split())


def key(value):
    return unicodedata.normalize("NFKC", clean(value)).casefold()


def table(path, sheet):
    if path.suffix.lower() == ".xlsx":
        try:
            import openpyxl
        except ImportError:
            raise ValueError("XLSX requires openpyxl. Alternatively export CSV.")
        book = openpyxl.load_workbook(path, read_only=True, data_only=True)
        try:
            if sheet and sheet not in book.sheetnames:
                raise ValueError(f"Unknown sheet. Available: {book.sheetnames}")
            ws = book[sheet] if sheet else book.active
            for line, row in enumerate(ws.iter_rows(), 1):
                values = []
                for c in row:
                    v = c.value
                    if isinstance(v, (float, int)) and "%" in c.number_format:
                        v = f"{v * 100:.12g}%"
                    values.append(clean(v))
                yield ws.title, line, values
        finally:
            book.close()
        return
    if path.suffix.lower() not in (".csv", ".tsv", ".txt"):
        raise ValueError("Expected CSV, TSV, TXT or XLSX")
    data = path.read_bytes()
    enc = "utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    body = data.decode(enc)
    header = next((s for s in body.splitlines() if s.strip()), "")
    try:
        delim = csv.Sniffer().sniff(header, delimiters=",;\t").delimiter
    except csv.Error:
        delim = "\t" if path.suffix.lower() == ".tsv" else ","
    reader = csv.reader(io.StringIO(body, newline=""), delimiter=delim, strict=True)
    for row in reader:
        yield None, reader.line_num, [clean(v) for v in row]


def number(value, metric):
    # Do not turn unknown metrics into zero or guess a decimal-comma locale.
    s = key(value)
    if metric == "kd":
        s = s.removesuffix("%").strip()
    if metric == "cpc":
        s = re.sub(r"^(?:us\$|usd|\$)\s*|\s*usd$", "", s).strip()
    m = re.fullmatch(r"((?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?|\.\d+)\s*([km]?)", s)
    if not m or (m[2] and metric != "volume"):
        return None
    n = float(m[1].replace(",", "")) * {"": 1, "k": 1000, "m": 1000000}[m[2]]
    if not math.isfinite(n) or (metric == "kd" and n > 100):
        return None
    if metric == "volume":
        return round(n) if abs(n - round(n)) < 1e-6 else None
    return n


def columns(headers, assume_usd):
    names = [re.sub(r"[\s_()]+", "", key(h)) for h in headers]

    def find(*aliases):
        return next((names.index(a) for a in aliases if a in names), None)

    idx = {
        "keyword": find("keyword", "keywords", "关键词", "关键字", "搜索词"),
        "market": find("database", "country", "market", "国家", "地区", "数据库", "国家/地区"),
        "volume": find("volume", "searchvolume", "monthlysearchvolume", "搜索量", "月搜索量"),
        "kd": find("keyworddifficulty", "keyworddifficulty%", "kd%", "kd", "关键词难度", "难度"),
        "cpc": find("cpcusd", "cpc$", "cpc美元", "每次点击费用美元", "每次点击成本美元"),
        "currency": find("currency", "币种", "货币"),
    }
    if idx["keyword"] is None:
        raise ValueError("Missing Keyword / 关键词 column in first non-empty row")
    if idx["cpc"] is None and (assume_usd or idx["currency"] is not None):
        idx["cpc"] = find("cpc", "每次点击费用", "每次点击成本")
    return idx


def screen(args):
    groups = {}
    total = 0
    for path in args.files:
        idx = None
        for sheet, line, row in table(path, args.sheet):
            if not any(row):
                continue
            if idx is None:
                idx = columns(row, args.assume_usd)
                width = len(row)
                continue
            if len(row) > width and any(row[width:]):
                raise ValueError(f"{path.name}:{line} extra fields; check CSV quoting")
            fields = {k: row[i] if i is not None and i < len(row) else "" for k, i in idx.items()}
            word = fields["keyword"]
            if not word:
                raise ValueError(f"{path.name}:{line} missing keyword")
            market = fields["market"] if idx["market"] is not None else clean(args.default_market)
            vol = number(fields["volume"], "volume")
            kd = number(fields["kd"], "kd")
            usd = idx["currency"] is None or key(fields["currency"]) in ("usd", "美元", "us$")
            cpc = number(fields["cpc"], "cpc") if usd else None
            total += 1
            group = (key(market), key(word)) if market else ("", total)
            item = groups.setdefault(group, dict(keyword=word, market=market or None,
                                                volume=vol, kd=kd, cpc_usd=cpc, sources=[]))
            if (item["volume"], item["kd"], item["cpc_usd"]) != (vol, kd, cpc):
                item["conflict"] = True
            item["sources"].append({"file": path.name, "sheet": sheet, "row": line})
        if idx is None:
            raise ValueError(f"{path.name} has no header")

    rows = list(groups.values())
    for item in rows:
        missing = [k for k in ("market", "volume", "kd", "cpc_usd") if item[k] is None]
        if item.pop("conflict", False):
            item.update(status="review", reasons=["conflicting_metrics"], volume=None, kd=None, cpc_usd=None)
        elif missing:
            item.update(status="review", reasons=["check_" + k for k in missing])
        elif item["volume"] == 0 and not args.min_volume:
            item.update(status="review", reasons=["zero_volume"])
        else:
            reasons = []
            if item["kd"] > args.max_kd:
                reasons.append("high_kd")
            if item["cpc_usd"] < args.min_cpc:
                reasons.append("low_cpc")
            if item["volume"] < args.min_volume:
                reasons.append("low_volume")
            item.update(status="excluded" if reasons else "candidate", reasons=reasons)
    rows.sort(key=lambda r: (key(r["market"]), ("candidate", "review", "excluded").index(r["status"]),
                             -(r["volume"] or 0), key(r["keyword"])))
    counts = Counter(r["status"] for r in rows)
    return {"input_rows": total, "groups": len(rows), "counts": dict(counts),
            "rules": {"max_kd": args.max_kd, "min_cpc_usd": args.min_cpc, "min_volume": args.min_volume},
            "rows": rows}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("files", type=Path, nargs="+")
    p.add_argument("--sheet", help="XLSX sheet, defaults to active sheet")
    p.add_argument("--default-market", help="Only for files without a market column")
    p.add_argument("--assume-usd", action="store_true", help="Confirm a generic CPC column is USD")
    p.add_argument("--max-kd", type=float, default=29)
    p.add_argument("--min-cpc", type=float, default=0.10)
    p.add_argument("--min-volume", type=int, default=0)
    p.add_argument("--output", type=Path, help="Write a new UTF-8 JSON file instead of stdout")
    args = p.parse_args()
    if not (0 <= args.max_kd <= 100 and math.isfinite(args.min_cpc)
            and args.min_cpc >= 0 and args.min_volume >= 0):
        p.error("Require 0 <= max-kd <= 100 and finite non-negative minima")
    try:
        data = json.dumps(screen(args), ensure_ascii=False, indent=2) + "\n"
        if args.output:
            with args.output.open("x", encoding="utf-8") as out:
                out.write(data)
        else:
            sys.stdout.buffer.write(data.encode("utf-8"))
    except (ValueError, OSError, csv.Error, BadZipFile) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
