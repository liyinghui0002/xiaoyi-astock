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
from collections import defaultdict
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
    "000158.SZ": {"as_of": "2024-09-18", "qtrade": None},
    "603366.SH": {"as_of": "2024-11-20", "qtrade": None},
    "605199.SH": {"as_of": "2024-11-26", "qtrade": None},
    "002242.SZ": {"as_of": "2025-11-13", "qtrade": None},
}
DAILY_FIELDS = ["open","high","low","close","vwap","volume","total_mv","circ_mv","factor","up_limit","down_limit"]
OPTIONAL_DAILY_FIELDS = ["turnover_rate","turnover_rate_f","float_share","free_share"]
PIT_MAGIC = b"QLPITD2\0"
PIT_INDEX_MAGIC = b"QLPITI2\0"
PIT_HEADER = struct.Struct("<8sII16sQ32s")
PIT_RECORD = struct.Struct("<IIIdQ")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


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
    actual_sha = sha256(archive_path.read_bytes())
    print(f"QLIB_ARCHIVE_OK bytes={actual_size} sha256={actual_sha}")
    if actual_size != ARCHIVE_BYTES or actual_sha != ARCHIVE_SHA:
        raise RuntimeError(f"QLIB_ARCHIVE_VERIFICATION_FAILED size={actual_size} sha={actual_sha}")

    file_map = {x["path"]:x for x in manifest["files"]}
    exported_targets = []
    with zipfile.ZipFile(archive_path) as z:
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
            optional_features = {}
            start_indices = set()
            for field in DAILY_FIELDS:
                start, values = read_feature(z,file_map,instrument,field,calendar)
                start_indices.add(start)
                features[field] = (start,values)
            for field in OPTIONAL_DAILY_FIELDS:
                path = f"cn_data/features/{instrument}/{field}.day.bin"
                if path in file_map:
                    optional_features[field] = read_feature(z,file_map,instrument,field,calendar)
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
            qtrade = target.get("qtrade")
            comparisons = None
            if qtrade is not None:
                comparisons = {}
                for key in ["open","high","low","close","volume_shares","amount_yuan"]:
                    a,b = qlib_values[key],qtrade[key]
                    tolerance = 0.011 if key in {"open","high","low","close"} else max(100.0,abs(b)*0.0005)
                    comparisons[key] = {"qlib":a,"qtrade":b,"diff":(a-b) if a is not None else None,"match":a is not None and abs(a-b)<=tolerance}
                comparisons["preclose_vs_previous_close"] = {"qlib":qlib_values["preclose"],"match":qlib_values["preclose"] is not None}

            def feature_at(field, calendar_position):
                pair = features.get(field) or optional_features.get(field)
                if pair is None:
                    return None
                field_start, field_values = pair
                offset = calendar_position - field_start
                if offset < 0 or offset >= len(field_values):
                    return None
                value = float(field_values[offset])
                return value if math.isfinite(value) else None

            for field in OPTIONAL_DAILY_FIELDS:
                qlib_values[field] = feature_at(field, cal_index)

            window_start = max(0, cal_index - 20)
            window_end = min(len(calendar), cal_index + 22)
            daily_bars = []
            for position in range(window_start, window_end):
                bar = {"data_date": calendar[position]}
                for field in DAILY_FIELDS:
                    bar[field] = feature_at(field, position)
                for field in OPTIONAL_DAILY_FIELDS:
                    bar[field] = feature_at(field, position)
                bar["volume_lots"] = bar.pop("volume")
                bar["volume_shares"] = bar["volume_lots"] * 100 if bar["volume_lots"] is not None else None
                bar["amount_yuan"] = bar["vwap"] * bar["volume_shares"] if bar["vwap"] is not None and bar["volume_shares"] is not None else None
                bar["preclose"] = feature_at("close", position - 1) if position > 0 else None
                bar["pct_chg"] = (bar["close"] / bar["preclose"] - 1.0) if bar["close"] is not None and bar["preclose"] not in (None, 0) else None
                bar["turnover_rate_from_float_share_pct"] = (
                    bar["volume_shares"] / (bar["float_share"] * 10000) * 100
                    if bar["volume_shares"] is not None and bar["float_share"] not in (None, 0) else None
                )
                bar["turnover_rate_from_free_share_pct"] = (
                    bar["volume_shares"] / (bar["free_share"] * 10000) * 100
                    if bar["volume_shares"] is not None and bar["free_share"] not in (None, 0) else None
                )
                daily_bars.append(bar)
            if len(daily_bars) != 42:
                raise RuntimeError(f"QLIB_TARGET_WINDOW_INCOMPLETE {instrument} {asof} rows={len(daily_bars)} expected=42")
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
                "daily_bar_count":len(daily_bars),
                "daily_bars":daily_bars,
            }
            exported_targets.append(result)
            print("QLIB_TARGET " + json.dumps({k:v for k,v in result.items() if k != "daily_bars"},ensure_ascii=False,default=str))

    export = {
        "schema_version":"1.0",
        "dataset":"joshuaxql/qlib_data (Tushare-derived Qlib archive)",
        "dataset_snapshot_date":"2026-10-03",
        "source_available_at":"unknown",
        "evidence_mode":"PROXY_RECONSTRUCTION",
        "availability_assumption":"No source publication timestamp is available for daily bars. Any later replay must explicitly assume a daily bar is usable only after the next trading session opens; this is an assumption, not a verified source timestamp.",
        "window":"T-20 through T+21 inclusive (42 trading sessions) to include delayed entry plus T+20 forward outcome",
        "daily_basic_field_availability": {
            field: sum(1 for target in exported_targets if target["qlib_raw_features"].get(field) is not None)
            for field in OPTIONAL_DAILY_FIELDS
        },
        "daily_basic_unit_reference":"Tushare daily_basic documentation: turnover_rate is percent against float_share; turnover_rate_f is percent against free_share; float_share/free_share are 10k shares and circ_mv is 10k CNY. Source publication window is 15:00-17:00, but exact item-level availability in this retrospective archive is unknown.",
        "targets":exported_targets,
        "limitations":[
            "This is public historical reconstruction, not proof Xiaoyi collected or consumed these facts at the historical as-of.",
            "All exported bars retain raw nulls; no missing values are forward-filled or inferred.",
            "The archive ends 2026-09-30 and does not cover later sessions.",
            "Only target-specific daily, universe, industry and PIT fields are exported; this is not a complete all-market archive.",
            "Tushare upstream redistribution/production-use rights have not been independently confirmed; internal research only, do not redistribute."
        ]
    }
    output_dir = Path("ci_artifacts")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "qlib_pit_seven_stock_inputs.json"
    output_bytes = json.dumps(export, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    output_path.write_bytes(output_bytes)
    print(f"QLIB_EXPORT_OK path={output_path} targets={len(exported_targets)} rows={sum(x['daily_bar_count'] for x in exported_targets)} sha256={sha256(output_bytes)}")
    print("QLIB_LIMITATION daily bars/financial PIT/stock pools are a public historical reconstruction from a 2026-10-03 snapshot; this does not prove Xiaoyi collected or consumed them at historical dates. Tushare upstream redistribution rights are not independently audited here.")


if __name__ == "__main__":
    main()
