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
        "allintitle": find("allintitle", "allintitlecount", "allintitle结果数"),
        "intitle": find("intitle", "intitlecount", "intitle结果数"),
    }
    if idx["keyword"] is None:
        raise ValueError("Missing Keyword / 关键词 column in first non-empty row")
    if idx["cpc"] is None and (assume_usd or idx["currency"] is not None):
        idx["cpc"] = find("cpc", "每次点击费用", "每次点击成本")
    return idx


def add_scores(item):
    volume, kd, cpc = item["volume"], item["kd"], item["cpc_usd"]
    item["kdroi"] = None
    if volume and kd and cpc is not None:
        score = volume * cpc / kd
        if math.isfinite(score):
            item["kdroi"] = round(score, 8)
    for op in ("allintitle", "intitle"):
        values = item.pop(op)
        if len(values) > 1:
            item.setdefault("warnings", []).append("conflicting_" + op)
        count = next(iter(values)) if len(values) == 1 else None
        item[op] = count
        item["kgr_" + op] = count / volume if volume and count is not None else None


def sort_key(item, field):
    value = item[field]
    ascending = field in {"kd", "kgr_allintitle", "kgr_intitle"}
    return (key(item["market"]), ("candidate", "review", "excluded").index(item["status"]),
            value is None, (value or 0) * (1 if ascending else -1),
            -(item["volume"] or 0), key(item["keyword"]))


def shortlist(rows, limit):
    """Compare candidates within each market, retaining ties at the cutoff."""
    by_market = {}
    for row in rows:
        if row["status"] == "candidate":
            by_market.setdefault(key(row["market"]), []).append(row)
    groups = []
    for candidates in by_market.values():
        ranks = [{} for _ in candidates]
        for field in ("volume", "kd", "cpc_usd"):
            order = sorted(range(len(candidates)), key=lambda i: candidates[i][field],
                           reverse=field != "kd")
            previous = None
            for position, i in enumerate(order, 1):
                value = candidates[i][field]
                if value != previous:
                    rank = position
                    previous = value
                ranks[i][field] = rank
        picks = []
        for row, rank_by_field in zip(candidates, ranks):
            leading = [field for field, rank in rank_by_field.items() if rank <= limit]
            if leading:
                picks.append({"keyword": row["keyword"], "ranks": rank_by_field,
                              "top_in": leading})
        # Alphabetical order avoids implying a recommendation or weighting.
        picks.sort(key=lambda item: key(item["keyword"]))
        groups.append({"market": candidates[0]["market"], "candidates": len(candidates),
                       "picks": picks})
    return {"top_n": limit, "markets": groups}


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
                                                volume=vol, kd=kd, cpc_usd=cpc, sources=[],
                                                allintitle=set(), intitle=set()))
            for op in ("allintitle", "intitle"):
                count = number(fields[op], "volume")
                if count is not None:
                    item[op].add(count)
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
        else:
            review = ["check_" + k for k in missing]
            if item["volume"] == 0 and not args.min_volume:
                review.append("zero_volume")
            failed = []
            if item["kd"] is not None and item["kd"] > args.max_kd:
                failed.append("high_kd")
            cpc = item["cpc_usd"]
            if cpc is not None and (cpc < args.min_cpc or (args.exclusive and cpc == args.min_cpc)):
                failed.append("low_cpc")
            if item["volume"] is not None and item["volume"] < args.min_volume:
                failed.append("low_volume")
            status = "review" if review else ("excluded" if failed else "candidate")
            item.update(status=status, reasons=review + failed)
        add_scores(item)
    rows.sort(key=lambda r: sort_key(r, args.sort))
    counts = Counter(r["status"] for r in rows)
    return {"input_rows": total, "groups": len(rows), "counts": dict(counts),
            "rules": {"preset": args.preset, "sort": args.sort, "max_kd": args.max_kd,
                      "min_cpc_usd": args.min_cpc, "cpc_operator": ">" if args.exclusive else ">=",
                      "min_volume": args.min_volume},
            "rows": rows}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("files", type=Path, nargs="+")
    p.add_argument("--sheet", help="XLSX sheet, defaults to active sheet")
    p.add_argument("--default-market", help="Only for files without a market column")
    p.add_argument("--assume-usd", action="store_true", help="Confirm a generic CPC column is USD")
    p.add_argument("--preset", choices=["starter", "wide"], default="starter")
    p.add_argument("--sort", choices=["volume", "kd", "cpc_usd", "kdroi", "kgr_allintitle", "kgr_intitle"],
                   default="volume", help="Within market and status. Missing scores last.")
    p.add_argument("--max-kd", type=float)
    p.add_argument("--min-cpc", type=float, help="Inclusive USD minimum, overrides preset")
    p.add_argument("--min-volume", type=int)
    p.add_argument("--shortlist", type=int, metavar="N",
                   help="Also list top N by volume, lowest KD and highest CPC per market, including ties")
    p.add_argument("--output", type=Path, help="Write a new UTF-8 JSON file instead of stdout")
    args = p.parse_args()
    if args.shortlist is not None and args.shortlist < 1:
        p.error("--shortlist must be a positive integer")
    wide = args.preset == "wide"
    args.exclusive = wide and args.min_cpc is None
    if args.max_kd is None:
        args.max_kd = 60 if wide else 29
    if args.min_cpc is None:
        args.min_cpc = 0.01 if wide else 0.10
    if args.min_volume is None:
        args.min_volume = 30000 if wide else 0
    if not (0 <= args.max_kd <= 100 and math.isfinite(args.min_cpc)
            and args.min_cpc >= 0 and args.min_volume >= 0):
        p.error("Require 0 <= max-kd <= 100 and finite non-negative minima")
    try:
        result = screen(args)
        if args.shortlist is not None:
            result["shortlist"] = shortlist(result["rows"], args.shortlist)
        data = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
        if args.output:
            with args.output.open("x", encoding="utf-8") as out:
                out.write(data)
        else:
            sys.stdout.buffer.write(data.encode("utf-8"))
    except (ValueError, OSError, csv.Error, BadZipFile) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
