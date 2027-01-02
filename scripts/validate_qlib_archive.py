#!/usr/bin/env python3
"""Research-only Qlib archive verifier; never commits or uploads source data."""
from __future__ import annotations

import csv
import hashlib
import json
import math
import struct
import urllib.request
import zipfile
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

ROOT = Path("/tmp/qlib-u14-probe")
BASE = "https://huggingface.co/datasets/joshuaxql/qlib_data/resolve/ee0fa6b2299cb5e927d2df491888c84f6c9c027a"
MANIFEST_SHA = "ec3c450ce17555a89cb657d3b80c5af12e196a75430864917b2cc63ae6965eba"
ARCHIVE_SHA = "50d6fbb35634eb858f0e665e4811cbcbdcaccfba1d1e0084e8b7227deae17757"
ARCHIVE_BYTES = 883089271
TARGETS = {
    "600611.SH": {"as_of": "2024-07-16", "qtrade": {"open":4.43,"high":4.90,"low":4.29,"close":4.90,"volume_shares":423841126,"amount_yuan":1974721135.44}},
    "002261.SZ": {"as_of": "2024-08-23", "qtrade": {"open":10.00,"high":10.80,"low":9.99,"close":10.80,"volume_shares":103960904,"amount_yuan":1094584608.73}},
    "600839.SH": {"as_of": "2024-08-19", "qtrade": {"open":4.34,"high":4.69,"low":4.34,"close":4.69,"volume_shares":350516167,"amount_yuan":1592159850.53}},
    "000158.SZ": {"as_of": "2026-09-16", "qtrade": {"open":12.65,"high":12.70,"low":12.40,"close":12.68,"volume_shares":23025861,"amount_yuan":289368942.31}},
}
DAILY_FIELDS = ["open","high","low","close","vwap","volume","total_mv","circ_mv","factor","up_limit","down_limit"]
PIT_MAGIC = b"QLPITD2\0"
PIT_INDEX_MAGIC = b"QLPITI2\0"
PIT_HEADER = struct.Struct("<8sII16sQ32s")
PIT_RECORD = struct.Struct("<IIIdQ")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def download(name: str, dest: Path) -> None:
    url = f"{BASE}/{name}"
    req = urllib.request.Request(url, headers={"User-Agent":"xiaoyi-u14-qlib-probe/1.0"})
    with urllib.request.urlopen(req, timeout=180) as response, dest.open("wb") as out:
        while True:
            chunk = response.read(4 * 1024 * 1024)
            if not chunk:
                break
            out.write(chunk)


def member(z: zipfile.ZipFile, path: str, file_map: dict) -> bytes:
    raw = z.read(path)
    meta = file_map.get(path)
    if meta is None:
        raise RuntimeError(f"MANIFEST_FILE_MISSING {path}")
    actual = sha256(raw)
    if actual != meta["sha256"]:
        raise RuntimeError(f"MEMBER_SHA256_MISMATCH {path} expected={meta['sha256']} actual={actual}")
    if len(raw) != meta["size"]:
        raise RuntimeError(f"MEMBER_SIZE_MISMATCH {path} expected={meta['size']} actual={len(raw)}")
    return raw


def intervals(raw: bytes, code: str, asof: str) -> list:
    found = []
    for line in raw.decode("utf-8").splitlines():
        parts = line.replace(",", "\t").split()
        if len(parts) < 3 or parts[0] != code:
            continue
        start, end = parts[1], parts[2]
        if start <= asof <= end:
            found.append({"start":start,"end":end})
    return found


def read_feature(z, file_map, instrument, field, calendar):
    path = f"cn_data/features/{instrument}/{field}.day.bin"
    raw = member(z, path, file_map)
    if len(raw) % 4:
        raise RuntimeError(f"FEATURE_BYTE_ALIGNMENT {path}")
    values = struct.unpack(f"<{len(raw)//4}f", raw)
    start_index = int(round(values[0]))
    data = values[1:]
    if start_index < 0 or start_index + len(data) > len(calendar):
        raise RuntimeError(f"FEATURE_CALENDAR_RANGE {path}")
    return start_index, data


def inspect_pit(z, file_map, instrument, asof):
    fields_path = "cn_data/financial/fields.json"
    catalog = json.loads(member(z, fields_path, file_map))
    id_to_name = {int(key): meta["name"] for key, meta in catalog["fields"].items()}
    data_path = f"cn_data/financial/{instrument}/pit.data"
    index_path = f"cn_data/financial/{instrument}/pit.index"
    data = member(z, data_path, file_map)
    index = member(z, index_path, file_map)
    magic, version, item_size, generation, count, digest = PIT_HEADER.unpack(data[:PIT_HEADER.size])
    if magic != PIT_MAGIC or version != 2 or item_size != PIT_RECORD.size:
        raise RuntimeError(f"PIT_DATA_HEADER_INVALID {instrument}")
    payload = data[PIT_HEADER.size:]
    if len(payload) != count * item_size or hashlib.sha256(payload).digest() != digest:
        raise RuntimeError(f"PIT_DATA_INTERNAL_CHECKSUM_INVALID {instrument}")
    im, iv, isize, igen, icount, idigest = PIT_HEADER.unpack(index[:PIT_HEADER.size])
    if im != PIT_INDEX_MAGIC or iv != 2 or isize != 24 or igen != generation:
        raise RuntimeError(f"PIT_INDEX_HEADER_INVALID {instrument}")
    ipayload = index[PIT_HEADER.size:]
    if len(ipayload) != icount * isize or hashlib.sha256(ipayload).digest() != idigest:
        raise RuntimeError(f"PIT_INDEX_INTERNAL_CHECKSUM_INVALID {instrument}")

    asof_int = int(asof.replace("-", ""))
    best = {}
    future = 0
    for field_id, pub_date, period, value, next_ptr in struct.iter_unpack("<IIIdQ", payload):
        if pub_date > asof_int:
            future += 1
            continue
        key = (field_id, period)
        if key not in best or pub_date > best[key][0]:
            best[key] = (pub_date, value)
    wanted = {"roe","grossprofit_margin","netprofit_margin","debt_to_assets","eps","or_yoy","netprofit_yoy"}
    samples = {}
    for field_id, name in id_to_name.items():
        if name not in wanted:
            continue
        candidates = [(period, pub_date, value) for (fid, period), (pub_date, value) in best.items() if fid == field_id]
        if candidates:
            period, pub_date, value = max(candidates, key=lambda x:(x[0],x[1]))
            samples[name] = {"period":period,"publication_date":str(pub_date),"value":value}
    return {
        "data_records":count,"index_entries":icount,"visible_field_period_pairs":len(best),
        "future_records_excluded":future,"latest_visible_publication":max((v[0] for v in best.values()),default=None),
        "sample_latest_asof_fields":samples,
    }



def _normalize_instrument(value: str) -> str:
    text = str(value or "").strip().upper()
    if len(text) == 8 and text[:2] in {"SH", "SZ", "BJ"}:
        return text[2:] + "." + text[:2]
    return text


def _parse_interval_rows(raw: bytes, label: str) -> tuple[dict[str, list[tuple[str, str]]], dict]:
    rows: dict[str, list[tuple[str, str]]] = defaultdict(list)
    invalid = 0
    for line in raw.decode("utf-8").splitlines():
        parts = line.replace(",", "\t").split()
        if len(parts) < 3:
            invalid += 1
            continue
        code, start, end = parts[0], parts[1], parts[2]
        try:
            start_date = date.fromisoformat(start) if "-" in start else date.fromisoformat(
                f"{start[:4]}-{start[4:6]}-{start[6:8]}"
            )
            end_date = date.fromisoformat(end) if "-" in end else date.fromisoformat(
                f"{end[:4]}-{end[4:6]}-{end[6:8]}"
            )
        except ValueError:
            invalid += 1
            continue
        if end_date < start_date:
            invalid += 1
            continue
        rows[_normalize_instrument(code)].append((start_date.isoformat(), end_date.isoformat()))
    overlaps = 0
    for intervals_for_code in rows.values():
        ordered = sorted(intervals_for_code)
        for previous, current in zip(ordered, ordered[1:]):
            if current[0] <= previous[1]:
                overlaps += 1
    summary = {
        "kind": label,
        "instrument_count": len(rows),
        "interval_count": sum(len(v) for v in rows.values()),
        "invalid_rows": invalid,
        "overlapping_adjacent_intervals": overlaps,
    }
    return rows, summary


def _verify_full_manifest(z: zipfile.ZipFile, file_map: dict) -> dict:
    expected = set(file_map)
    actual = {info.filename for info in z.infolist() if not info.is_dir()}
    missing = sorted(expected - actual)
    extra = sorted(actual - expected)
    if missing or extra:
        raise RuntimeError(
            f"QLIB_ARCHIVE_MANIFEST_PATH_MISMATCH missing={len(missing)} extra={len(extra)} "
            f"missing_sample={missing[:5]} extra_sample={extra[:5]}"
        )
    verified_bytes = 0
    for index, path in enumerate(sorted(expected), start=1):
        info = z.getinfo(path)
        meta = file_map[path]
        expected_size = int(meta["size"])
        if info.file_size != expected_size:
            raise RuntimeError(
                f"QLIB_MEMBER_SIZE_MISMATCH path={path} expected={expected_size} actual={info.file_size}"
            )
        digest = hashlib.sha256()
        with z.open(info, "r") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        actual_sha = digest.hexdigest()
        if actual_sha != meta["sha256"]:
            raise RuntimeError(
                f"QLIB_MEMBER_SHA256_MISMATCH path={path} expected={meta['sha256']} actual={actual_sha}"
            )
        verified_bytes += info.file_size
        if index % 5000 == 0:
            print(f"QLIB_MANIFEST_PROGRESS verified={index}/{len(expected)} bytes={verified_bytes}")
    return {"files_verified": len(expected), "uncompressed_bytes_verified": verified_bytes}


def _verify_pit_internal(z: zipfile.ZipFile, file_map: dict, data_path: str, index_path: str) -> dict:
    def verify(path: str, expected_magic: bytes, expected_item_size: int) -> dict:
        info = z.getinfo(path)
        with z.open(info, "r") as stream:
            header = stream.read(PIT_HEADER.size)
            if len(header) != PIT_HEADER.size:
                raise RuntimeError(f"PIT_HEADER_TRUNCATED {path}")
            magic, version, item_size, generation, count, expected_digest = PIT_HEADER.unpack(header)
            if magic != expected_magic or version != 2 or item_size != expected_item_size:
                raise RuntimeError(f"PIT_HEADER_INVALID {path}")
            payload_bytes = info.file_size - PIT_HEADER.size
            if payload_bytes != count * item_size:
                raise RuntimeError(f"PIT_PAYLOAD_SIZE_INVALID {path}")
            digest = hashlib.sha256()
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
            if digest.digest() != expected_digest:
                raise RuntimeError(f"PIT_INTERNAL_CHECKSUM_INVALID {path}")
        return {"count": count, "generation": generation.hex(), "payload_bytes": payload_bytes}
    data = verify(data_path, PIT_MAGIC, PIT_RECORD.size)
    index = verify(index_path, PIT_INDEX_MAGIC, 24)
    if data["generation"] != index["generation"]:
        raise RuntimeError(f"PIT_GENERATION_MISMATCH {data_path}")
    return {"data_records": data["count"], "index_entries": index["count"]}


def audit_full_universe(z: zipfile.ZipFile, file_map: dict, manifest: dict) -> dict:
    all_raw = member(z, "cn_data/instruments/all.txt", file_map)
    st_raw = member(z, "cn_data/instruments/st.txt", file_map)
    all_rows, all_summary = _parse_interval_rows(all_raw, "all")
    st_rows, st_summary = _parse_interval_rows(st_raw, "st")
    basic_raw = member(z, "cn_data/stock_basic.csv", file_map)
    basic_list = list(csv.DictReader(basic_raw.decode("utf-8").splitlines()))
    basic_codes = [_normalize_instrument(row.get("ts_code", "")) for row in basic_list]
    basic_set = {code for code in basic_codes if code}
    duplicate_basic_codes = len(basic_codes) - len(basic_set)
    delisted = [
        row for row in basic_list
        if str(row.get("delist_date") or "").strip()
        or str(row.get("list_status") or "").strip().upper() in {"D", "DELISTED"}
    ]
    close_paths = {
        path for path in file_map
        if path.startswith("cn_data/features/") and path.endswith("/close.day.bin")
    }
    factor_paths = {
        path for path in file_map
        if path.startswith("cn_data/features/") and path.endswith("/factor.day.bin")
    }
    close_codes = {_normalize_instrument(path.split("/")[-2]) for path in close_paths}
    factor_codes = {_normalize_instrument(path.split("/")[-2]) for path in factor_paths}
    missing_factor = sorted(close_codes - factor_codes)
    orphan_factor = sorted(factor_codes - close_codes)

    factor_start_mismatch = 0
    factor_nonfinite = 0
    factor_nonpositive = 0
    factor_finite = 0
    for path in sorted(factor_paths):
        raw = member(z, path, file_map)
        if len(raw) % 4:
            raise RuntimeError(f"QLIB_FACTOR_BYTE_ALIGNMENT {path}")
        values = struct.unpack(f"<{len(raw)//4}f", raw)
        if not values:
            raise RuntimeError(f"QLIB_FACTOR_EMPTY {path}")
        start_index = int(round(values[0]))
        if start_index < 0 or start_index > len(manifest.get("calendar", [])) + int(manifest.get("trading_days", 0)):
            factor_start_mismatch += 1
        for value in values[1:]:
            if not math.isfinite(float(value)):
                factor_nonfinite += 1
            elif float(value) <= 0:
                factor_nonpositive += 1
            else:
                factor_finite += 1

    pit_data_paths = {
        path for path in file_map
        if path.startswith("cn_data/financial/") and path.endswith("/pit.data")
    }
    pit_index_paths = {
        path for path in file_map
        if path.startswith("cn_data/financial/") and path.endswith("/pit.index")
    }
    pit_data_codes = {path.split("/")[-2] for path in pit_data_paths}
    pit_index_codes = {path.split("/")[-2] for path in pit_index_paths}
    if pit_data_codes != pit_index_codes:
        raise RuntimeError(
            f"QLIB_PIT_PAIR_MISMATCH data_only={len(pit_data_codes-pit_index_codes)} "
            f"index_only={len(pit_index_codes-pit_data_codes)}"
        )
    pit_records = pit_index_entries = 0
    for code in sorted(pit_data_codes):
        result = _verify_pit_internal(
            z, file_map,
            f"cn_data/financial/{code}/pit.data",
            f"cn_data/financial/{code}/pit.index",
        )
        pit_records += result["data_records"]
        pit_index_entries += result["index_entries"]

    all_not_basic = sorted(set(all_rows) - basic_set)
    basic_not_all = sorted(basic_set - set(all_rows))
    basic_not_all_set = set(basic_not_all)
    basic_not_all_details = [
        {
            "ts_code": row.get("ts_code"), "name": row.get("name"),
            "list_date": row.get("list_date"), "delist_date": row.get("delist_date"),
            "list_status": row.get("list_status"), "market": row.get("market"),
        }
        for row in basic_list
        if _normalize_instrument(row.get("ts_code", "")) in basic_not_all_set
    ]
    all_without_daily = sorted(set(all_rows) - close_codes)
    daily_without_all = sorted(close_codes - set(all_rows))
    summary = {
        "manifest_declared": {
            "stock_basic_count": manifest.get("stock_basic_count"),
            "daily_stock_count": manifest.get("daily_stock_count"),
            "pit_stock_count": manifest.get("pit_stock_count"),
            "pit_record_count": manifest.get("pit_record_count"),
            "file_count": manifest.get("file_count"),
        },
        "stock_basic": {
            "rows": len(basic_list),
            "unique_codes": len(basic_set),
            "duplicate_codes": duplicate_basic_codes,
            "delisted_or_has_delist_date": len(delisted),
            "delisted_sample": [
                {"code": row.get("ts_code"), "name": row.get("name"),
                 "list_date": row.get("list_date"), "delist_date": row.get("delist_date"),
                 "list_status": row.get("list_status")}
                for row in delisted[:20]
            ],
        },
        "all_universe": all_summary,
        "st_universe": st_summary,
        "universe_crosswalk": {
            "all_not_in_stock_basic": len(all_not_basic),
            "stock_basic_not_in_all": len(basic_not_all),
            "all_not_in_stock_basic_sample": all_not_basic[:20],
            "stock_basic_not_in_all_sample": basic_not_all[:20],
            "stock_basic_not_in_all_details": basic_not_all_details,
            "stock_basic_not_in_all_delist_year_counts": dict(sorted(
                Counter(
                    str(row.get("delist_date") or "unknown")[:4]
                    for row in basic_not_all_details
                ).items()
            )),
            "all_without_daily_close_count": len(all_without_daily),
            "all_without_daily_close_sample": all_without_daily[:20],
            "daily_close_without_all_count": len(daily_without_all),
            "daily_close_without_all_sample": daily_without_all[:20],
        },
        "daily_features": {
            "close_instrument_count": len(close_codes),
            "factor_instrument_count": len(factor_codes),
            "missing_factor_count": len(missing_factor),
            "orphan_factor_count": len(orphan_factor),
            "factor_start_index_out_of_range": factor_start_mismatch,
            "factor_finite_positive_values": factor_finite,
            "factor_nonfinite_values": factor_nonfinite,
            "factor_nonpositive_values": factor_nonpositive,
            "missing_factor_sample": missing_factor[:20],
        },
        "pit": {
            "paired_instrument_count": len(pit_data_codes),
            "data_only_count": len(pit_data_codes - pit_index_codes),
            "index_only_count": len(pit_index_codes - pit_data_codes),
            "internal_data_records": pit_records,
            "internal_index_entries": pit_index_entries,
        },
    }
    print("QLIB_FULL_UNIVERSE_AUDIT " + json.dumps(summary, ensure_ascii=False))
    return summary


def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    manifest_path, archive_path = ROOT/"manifest.json", ROOT/"cn_data.zip"
    print("QLIB_MANIFEST_DOWNLOAD_START")
    download("manifest.json", manifest_path)
    manifest_bytes = manifest_path.read_bytes()
    if sha256(manifest_bytes) != MANIFEST_SHA:
        raise RuntimeError("QLIB_MANIFEST_SHA256_MISMATCH")
    manifest = json.loads(manifest_bytes)
    print("QLIB_MANIFEST_OK " + json.dumps({k:manifest[k] for k in ["dataset","created_at","calendar_start","calendar_end","trading_days","stock_basic_count","daily_stock_count","pit_stock_count","pit_record_count","pit_period_range","pit_publication_range","file_count","uncompressed_bytes","industry_name_count","price_limits","archive"]},ensure_ascii=False))

    print("QLIB_ARCHIVE_DOWNLOAD_START bytes_expected=" + str(ARCHIVE_BYTES))
    download("cn_data.zip", archive_path)
    actual_size = archive_path.stat().st_size
    actual_sha = sha256_file(archive_path)
    print(f"QLIB_ARCHIVE_OK bytes={actual_size} sha256={actual_sha}")
    if actual_size != ARCHIVE_BYTES or actual_sha != ARCHIVE_SHA:
        raise RuntimeError(f"QLIB_ARCHIVE_VERIFICATION_FAILED size={actual_size} sha={actual_sha}")

    file_map = {x["path"]:x for x in manifest["files"]}
    with zipfile.ZipFile(archive_path) as z:
        full_manifest = _verify_full_manifest(z, file_map)
        print("QLIB_FULL_MANIFEST_OK " + json.dumps(full_manifest, ensure_ascii=False))
        audit_full_universe(z, file_map, manifest)
        calendar = member(z,"cn_data/calendars/day.txt",file_map).decode("utf-8").splitlines()
        print(f"QLIB_CALENDAR_OK sessions={len(calendar)} first={calendar[0]} last={calendar[-1]}")
        all_raw = member(z,"cn_data/instruments/all.txt",file_map)
        st_raw = member(z,"cn_data/instruments/st.txt",file_map)
        basic_raw = member(z,"cn_data/stock_basic.csv",file_map)
        basic_rows = {row["ts_code"]:row for row in csv.DictReader(basic_raw.decode("utf-8").splitlines())}
        industry_files = [x["path"] for x in manifest["files"] if x["path"].startswith("cn_data/industry/") and x["path"].endswith(".txt")]
        industry_memberships = defaultdict(list)
        for path in industry_files:
            raw = member(z,path,file_map)
            for instrument in TARGETS:
                active = intervals(raw,instrument,TARGETS[instrument]["as_of"])
                if active:
                    industry_memberships[instrument].append(path.rsplit("/",1)[-1].replace(".txt",""))

        for instrument, target in TARGETS.items():
            asof = target["as_of"]
            features = {}
            start_indices = set()
            for field in DAILY_FIELDS:
                start, values = read_feature(z,file_map,instrument,field,calendar)
                start_indices.add(start)
                features[field] = (start,values)
            if len(start_indices) != 1:
                raise RuntimeError(f"FEATURE_START_INDEX_MISMATCH {instrument} {start_indices}")
            cal_index = calendar.index(asof)
            start_index = next(iter(start_indices))
            offset = cal_index - start_index
            if offset < 0 or offset >= len(features["close"][1]):
                raise RuntimeError(f"TARGET_DATE_OUTSIDE_FEATURE {instrument} {asof}")
            def val(field, idx=offset):
                x = features[field][1][idx]
                return float(x) if math.isfinite(float(x)) else None
            previous_close = None
            for j in range(offset-1,-1,-1):
                candidate = features["close"][1][j]
                if math.isfinite(float(candidate)):
                    previous_close = float(candidate); break
            qlib_values = {
                "open":val("open"),"high":val("high"),"low":val("low"),"close":val("close"),
                "volume_shares":val("volume")*100 if val("volume") is not None else None,
                "amount_yuan":val("vwap")*val("volume")*100 if val("vwap") is not None and val("volume") is not None else None,
                "preclose":previous_close,"up_limit":val("up_limit"),"down_limit":val("down_limit"),
                "total_mv":val("total_mv"),"circ_mv":val("circ_mv"),"factor":val("factor"),
            }
            qtrade = target["qtrade"]
            comparisons = {}
            for key in ["open","high","low","close","volume_shares","amount_yuan"]:
                a,b = qlib_values[key],qtrade[key]
                tolerance = 0.011 if key in {"open","high","low","close"} else max(100.0,abs(b)*0.0005)
                comparisons[key] = {"qlib":a,"qtrade":b,"diff":(a-b) if a is not None else None,"match":a is not None and abs(a-b)<=tolerance}
            comparisons["preclose_vs_previous_close"] = {"qlib":qlib_values["preclose"],"match":qlib_values["preclose"] is not None}
            basic = basic_rows.get(instrument,{})
            all_active = intervals(all_raw,instrument,asof)
            st_active = intervals(st_raw,instrument,asof)
            pit = inspect_pit(z,file_map,instrument,asof)
            result = {
                "instrument":instrument,"as_of":asof,"qlib_raw_features":qlib_values,
                "qtrade_comparison":comparisons,
                "all_universe_membership":all_active,
                "st_membership":st_active,
                "industry_memberships":industry_memberships[instrument],
                "stock_basic":{"list_status":basic.get("list_status"),"list_date":basic.get("list_date"),"delist_date":basic.get("delist_date")},
                "pit_asof":pit,
            }
            print("QLIB_TARGET " + json.dumps(result,ensure_ascii=False,default=str))

    print("QLIB_LIMITATION daily bars/financial PIT/stock pools are a public historical reconstruction from a 2026-10-03 snapshot; this does not prove Xiaoyi collected or consumed them at historical dates. Tushare upstream redistribution rights are not independently audited here.")


if __name__ == "__main__":
    main()
