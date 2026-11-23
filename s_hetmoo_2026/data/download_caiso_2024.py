"""
Download and archive authentic 2024 hourly California ISO (CAISO) operational data
for the Microgrid-BESS-24 Operations Research engineering case study.

Official Public Authoritative Sources (no API key required):
  1. CAISO Today's Outlook Historical 5-Minute CSVs (366 days of 2024):
       - https://www.caiso.com/outlook/history/YYYYMMDD/demand.csv
       - https://www.caiso.com/outlook/history/YYYYMMDD/fuelsource.csv
       - https://www.caiso.com/outlook/history/YYYYMMDD/co2.csv
  2. CAISO OASIS SingleZip Day-Ahead Market (DAM) SP15 Hub LMP (12 monthly ZIPs, 2024):
       - https://oasis.caiso.com/oasisapi/SingleZip?queryname=PRC_LMP&market_run_id=DAM
         &node=TH_SP15_GEN-APND&version=12&resultformat=6

Output:
  - data/caiso_2024/caiso_2024_hourly_sp15.csv
      Columns: date, day_index, split, hour, demand_mw, solar_mw, wind_mw,
               natgas_mw, battery_mw, co2_t_per_hr, carbon_tco2_mwh, lmp_sp15_usd_mwh
      Strictly 366 operating days x 24 hours = 8,784 rows (zero NaNs).
      `split` assigns alternating calendar days ("train" for even day_index, "oos" for odd)
      so training and out-of-sample pools span all 12 months with zero date overlap.
  - data/caiso_2024/PROVENANCE_AND_CHECKSUMS.json
      Exact source URLs, retrieval UTC timestamp, SHA-256 digest, and empirical summary stats.
"""

from __future__ import annotations

import calendar
import csv
import datetime as dt
import hashlib
import io
import json
import time
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np


OUT_DIR = Path(__file__).resolve().parent / "caiso_2024"
HEADERS = {"User-Agent": "S-HetMOO-OR-Research/1.0 (academic archival download)"}


def _fetch_bytes(url: str, retries: int = 4, timeout: int = 25) -> bytes:
    last_err: Optional[Exception] = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except Exception as exc:
            last_err = exc
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Failed to fetch {url} after {retries} attempts: {last_err}")


def _parse_5min_csv_hourly(raw: bytes) -> Dict[int, Dict[str, float]]:
    """Aggregate a CAISO 5-minute Today's Outlook CSV into hourly averages for hours 0..23."""
    text = raw.decode("utf-8", errors="ignore")
    reader = csv.DictReader(io.StringIO(text))
    buckets: Dict[int, Dict[str, List[float]]] = {h: {} for h in range(24)}
    for row in reader:
        t_str = (row.get("Time") or "").strip()
        if ":" not in t_str:
            continue
        try:
            hh = int(t_str.split(":")[0])
        except ValueError:
            continue
        if hh == 24:
            continue
        if 0 <= hh <= 23:
            for col, val in row.items():
                if col == "Time" or col is None:
                    continue
                col_c = col.strip()
                if val is None or val.strip() == "":
                    continue
                try:
                    fv = float(val.strip())
                except ValueError:
                    continue
                buckets[hh].setdefault(col_c, []).append(fv)

    hourly: Dict[int, Dict[str, float]] = {}
    for h in range(24):
        hourly[h] = {k: float(np.mean(vs)) for k, vs in buckets[h].items() if vs}
    return hourly


def _download_one_outlook_day(date_obj: dt.date) -> Tuple[str, Dict[int, Dict[str, float]]]:
    ymd = date_obj.strftime("%Y%m%d")
    iso_d = date_obj.isoformat()
    base = f"https://www.caiso.com/outlook/history/{ymd}"
    dem = _parse_5min_csv_hourly(_fetch_bytes(f"{base}/demand.csv"))
    fuel = _parse_5min_csv_hourly(_fetch_bytes(f"{base}/fuelsource.csv"))
    co2 = _parse_5min_csv_hourly(_fetch_bytes(f"{base}/co2.csv"))

    merged: Dict[int, Dict[str, float]] = {}
    for h in range(24):
        d_mw = dem[h].get("Current demand", np.nan)
        sol_mw = max(fuel[h].get("Solar", 0.0), 0.0)
        wnd_mw = max(fuel[h].get("Wind", 0.0), 0.0)
        gas_mw = fuel[h].get("Natural Gas", 0.0)
        bat_mw = fuel[h].get("Batteries", 0.0)
        co2_tot = sum(v for k, v in co2[h].items() if "CO2" in k and np.isfinite(v))
        if not co2[h]:
            co2_tot = np.nan
        merged[h] = {
            "demand_mw": float(d_mw),
            "solar_mw": float(sol_mw),
            "wind_mw": float(wnd_mw),
            "natgas_mw": float(gas_mw),
            "battery_mw": float(bat_mw),
            "co2_t_per_hr": float(co2_tot),
        }
    return iso_d, merged


def _download_oasis_lmp_2024() -> Dict[Tuple[str, int], float]:
    """Download CAISO OASIS DAM SP15 LMP ZIPs in 25-day chunks (OASIS max window <= 30 days)
    for calendar year 2024.

    OPR_HR in CAISO OASIS is 1..24 (hour ending in Pacific prevailing time),
    mapped to hour index 0..23 via h = OPR_HR - 1.
    """
    cache_path = OUT_DIR / "_oasis_lmp_2024_cache.json"
    if cache_path.exists():
        raw_c = json.loads(cache_path.read_text(encoding="utf-8"))
        return {(k.split("|")[0], int(k.split("|")[1])): float(v) for k, v in raw_c.items()}

    lmp_map: Dict[Tuple[str, int], List[float]] = {}
    cur = dt.datetime(2024, 1, 1, 7, 0)
    end_all = dt.datetime(2025, 1, 1, 9, 0)
    chunk_idx = 0
    while cur < end_all:
        chunk_idx += 1
        nxt = min(cur + dt.timedelta(days=25), end_all)
        s_str = cur.strftime("%Y%m%dT%H:00-0000")
        e_str = nxt.strftime("%Y%m%dT%H:00-0000")
        url = (
            "https://oasis.caiso.com/oasisapi/SingleZip"
            f"?queryname=PRC_LMP&startdatetime={s_str}&enddatetime={e_str}"
            "&version=12&market_run_id=DAM&node=TH_SP15_GEN-APND&resultformat=6"
        )
        print(f"  [OASIS LMP] Chunk {chunk_idx}: {cur.date()} -> {nxt.date()}...", flush=True)
        for attempt in range(4):
            raw = _fetch_bytes(url, retries=4, timeout=35)
            with zipfile.ZipFile(io.BytesIO(raw)) as zf:
                csv_names = [n for n in zf.namelist() if n.lower().endswith(".csv")]
                if csv_names:
                    txt = zf.read(csv_names[0]).decode("utf-8", errors="ignore")
                    reader = csv.DictReader(io.StringIO(txt))
                    for row in reader:
                        if (row.get("LMP_TYPE") or "").strip() != "LMP":
                            continue
                        opr_dt = (row.get("OPR_DT") or "").strip()
                        if not opr_dt.startswith("2024-"):
                            continue
                        try:
                            opr_hr = int(row["OPR_HR"])
                            val = float(row["MW"])  # OASIS stores LMP $/MWh in the 'MW' column
                        except (KeyError, ValueError):
                            continue
                        if 1 <= opr_hr <= 24:
                            lmp_map.setdefault((opr_dt, opr_hr - 1), []).append(val)
                    break
            time.sleep(6.0 * (attempt + 1))
        else:
            raise RuntimeError(f"OASIS chunk {cur.date()}->{nxt.date()} returned no CSV after retries.")

        cur = nxt
        if cur < end_all:
            time.sleep(5.5)

    out = {k: float(np.mean(v)) for k, v in lmp_map.items()}
    cache_path.write_text(
        json.dumps({f"{k[0]}|{k[1]}": v for k, v in out.items()}),
        encoding="utf-8",
    )
    return out


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()

    # 1. All 366 calendar dates of leap year 2024 (with JSON cache)
    start = dt.date(2024, 1, 1)
    dates = [start + dt.timedelta(days=i) for i in range(366)]
    outlook_cache = OUT_DIR / "_outlook_2024_cache.json"
    failed_dates: List[str] = []
    if outlook_cache.exists():
        raw_oc = json.loads(outlook_cache.read_text(encoding="utf-8"))
        outlook_data = {d: {int(h): v for h, v in dd.items()} for d, dd in raw_oc.items()}
        print(f"[1/3] Loaded cached CAISO Today's Outlook data ({len(outlook_data)} days).", flush=True)
    else:
        print(f"[1/3] Downloading CAISO Today's Outlook 5-min CSVs for {len(dates)} days of 2024...", flush=True)
        outlook_data = {}
        with ThreadPoolExecutor(max_workers=10) as ex:
            futs = {ex.submit(_download_one_outlook_day, d): d for d in dates}
            done = 0
            for fut in as_completed(futs):
                d = futs[fut]
                try:
                    iso_d, day_dict = fut.result()
                    outlook_data[iso_d] = day_dict
                except Exception as exc:
                    failed_dates.append(f"{d.isoformat()}: {exc}")
                done += 1
                if done % 60 == 0 or done == len(dates):
                    print(f"  [Outlook] {done}/{len(dates)} days done ({time.perf_counter()-t0:.1f}s)", flush=True)
        if not failed_dates:
            outlook_cache.write_text(json.dumps(outlook_data), encoding="utf-8")

    if failed_dates:
        print(f"  [WARN] {len(failed_dates)} outlook dates failed: {failed_dates[:5]}", flush=True)

    # 2. Official CAISO OASIS SP15 DAM Hourly LMP for 2024
    print("[2/3] Downloading official CAISO OASIS SP15 Day-Ahead LMP (15 x 25-day ZIPs)...", flush=True)
    lmp_map = _download_oasis_lmp_2024()
    print(f"  [OASIS LMP] Retrieved {len(lmp_map)} hourly SP15 DAM LMP entries.", flush=True)

    # 3. Assemble clean 366 x 24 = 8,784-row table (linearly interpolate DST missing single hours if any)
    print("[3/3] Aligning, gap-auditing, and writing CSV + SHA-256 provenance...", flush=True)
    cols = [
        "demand_mw", "solar_mw", "wind_mw", "natgas_mw", "battery_mw", "co2_t_per_hr", "lmp_sp15_usd_mwh"
    ]
    mat = np.full((len(dates) * 24, len(cols)), np.nan, dtype=float)
    meta_rows: List[Tuple[str, int, str, int]] = []
    for d_idx, d_obj in enumerate(dates):
        iso_d = d_obj.isoformat()
        split = "train" if (d_idx % 2 == 0) else "oos"
        day_out = outlook_data.get(iso_d, {})
        for h in range(24):
            r_idx = d_idx * 24 + h
            meta_rows.append((iso_d, d_idx, split, h))
            h_out = day_out.get(h, {})
            for c_i, c_name in enumerate(cols[:-1]):
                mat[r_idx, c_i] = h_out.get(c_name, np.nan)
            mat[r_idx, -1] = lmp_map.get((iso_d, h), np.nan)

    nan_counts = {c: int(np.sum(~np.isfinite(mat[:, i]))) for i, c in enumerate(cols)}
    print("  Raw missing hourly entries (e.g., DST spring-forward / brief feed gaps):", nan_counts, flush=True)

    # Fill any isolated missing hours via linear interpolation along the continuous hourly series
    idx_all = np.arange(len(mat))
    for i in range(len(cols)):
        good = np.isfinite(mat[:, i])
        if not np.all(good):
            mat[:, i] = np.interp(idx_all, idx_all[good], mat[good, i])

    # Derived real empirical carbon intensity (tCO2 / MWh)
    demand_safe = np.maximum(mat[:, 0], 1000.0)
    carbon_int = np.clip(mat[:, 5] / demand_safe, 0.02, 1.00)

    csv_path = OUT_DIR / "caiso_2024_hourly_sp15.csv"
    fieldnames = [
        "date", "day_index", "split", "hour",
        "demand_mw", "solar_mw", "wind_mw", "natgas_mw", "battery_mw",
        "co2_t_per_hr", "carbon_tco2_mwh", "lmp_sp15_usd_mwh",
    ]
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(fieldnames)
        for r_idx, (iso_d, d_idx, split, h) in enumerate(meta_rows):
            w.writerow([
                iso_d, d_idx, split, h,
                round(float(mat[r_idx, 0]), 2),
                round(float(mat[r_idx, 1]), 2),
                round(float(mat[r_idx, 2]), 2),
                round(float(mat[r_idx, 3]), 2),
                round(float(mat[r_idx, 4]), 2),
                round(float(mat[r_idx, 5]), 2),
                round(float(carbon_int[r_idx]), 5),
                round(float(mat[r_idx, 6]), 3),
            ])

    sha256 = hashlib.sha256(csv_path.read_bytes()).hexdigest()

    # Compute hourly diurnal summaries & train vs oos split balance check
    tr_mask = np.array([m[2] == "train" for m in meta_rows])
    oo_mask = ~tr_mask
    hours_arr = np.array([m[3] for m in meta_rows])
    diurnal = {}
    for name, arr in [
        ("demand_mw", mat[:, 0]),
        ("solar_mw", mat[:, 1]),
        ("carbon_tco2_mwh", carbon_int),
        ("lmp_sp15_usd_mwh", mat[:, 6]),
    ]:
        diurnal[name] = [round(float(np.mean(arr[hours_arr == h])), 4) for h in range(24)]

    prov = {
        "dataset": "CAISO 2024 Hourly Real Operational & SP15 DAM LMP Dataset",
        "retrieved_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "sources": {
            "demand_fuelsource_co2": "https://www.caiso.com/outlook/history/YYYYMMDD/{demand,fuelsource,co2}.csv",
            "lmp_sp15_dam": "https://oasis.caiso.com/oasisapi/SingleZip?queryname=PRC_LMP&market_run_id=DAM&node=TH_SP15_GEN-APND&version=12&resultformat=6",
        },
        "date_range": ["2024-01-01", "2024-12-31"],
        "n_days": 366,
        "n_hours": len(meta_rows),
        "split_protocol": "Alternating calendar days (even day_index = 183 train days, odd day_index = 183 disjoint OOS days)",
        "raw_missing_hours_interpolated": nan_counts,
        "failed_outlook_dates": failed_dates,
        "csv_file": csv_path.name,
        "sha256": sha256,
        "summary_stats": {
            "demand_mw_mean_train_vs_oos": [round(float(mat[tr_mask, 0].mean()), 2), round(float(mat[oo_mask, 0].mean()), 2)],
            "solar_mw_mean_train_vs_oos": [round(float(mat[tr_mask, 1].mean()), 2), round(float(mat[oo_mask, 1].mean()), 2)],
            "carbon_tco2_mwh_mean_train_vs_oos": [round(float(carbon_int[tr_mask].mean()), 4), round(float(carbon_int[oo_mask].mean()), 4)],
            "lmp_sp15_mean_train_vs_oos": [round(float(mat[tr_mask, 6].mean()), 2), round(float(mat[oo_mask, 6].mean()), 2)],
            "lmp_sp15_min_p05_p50_p95_max": [round(float(x), 2) for x in np.quantile(mat[:, 6], [0.0, 0.05, 0.50, 0.95, 1.0])],
            "carbon_min_p05_p50_p95_max": [round(float(x), 4) for x in np.quantile(carbon_int, [0.0, 0.05, 0.50, 0.95, 1.0])],
        },
        "diurnal_means_24h": diurnal,
    }
    prov_path = OUT_DIR / "PROVENANCE_AND_CHECKSUMS.json"
    prov_path.write_text(json.dumps(prov, indent=2), encoding="utf-8")

    print(f"\nDONE in {time.perf_counter()-t0:.1f}s! Saved {csv_path} (SHA-256: {sha256[:16]}...)")
    print("Summary stats:", json.dumps(prov["summary_stats"], indent=2))
    print("Diurnal LMP ($/MWh):", diurnal["lmp_sp15_usd_mwh"])
    print("Diurnal Carbon (tCO2/MWh):", diurnal["carbon_tco2_mwh"])


if __name__ == "__main__":
    main()
