import requests
import json
import os
import csv
from datetime import datetime, timezone

url = "https://api.cricheroes.in/api/v1/match/get-my-web-Matches?pagesize=500&pageno=1"


def _load_dotenv_if_present():
    """
    Minimal .env loader (KEY=VALUE per line) to avoid extra dependencies.
    Existing OS environment variables take precedence.
    """
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    if not os.path.exists(env_path):
        return

    with open(env_path, "r", encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            if k and k not in os.environ:
                os.environ[k] = v


_load_dotenv_if_present()
authorization = os.getenv("AUTHORIZATION")
if not authorization:
    raise RuntimeError(
        "Missing AUTHORIZATION. Add it to your .env file as AUTHORIZATION=<token> "
        "or set it as an environment variable."
    )

start_date_raw = os.getenv("START_DATE")
end_date_raw = os.getenv("END_DATE")
if not start_date_raw or not end_date_raw:
    raise RuntimeError(
        "Missing START_DATE/END_DATE. Add them to your .env file, e.g. "
        "START_DATE=2026-01-01 and END_DATE=2026-12-31."
    )

headers = {
    "api-key": "cr!CkH3r0s",
    "device-type": "Chrome: 145.0.0.0",
    "udid": "17863ffbfcbc49be53395e45cd3a5406",
    "Authorization": authorization,
}


def _find_match_list(obj):
    """
    Try to locate the list of match dicts inside an arbitrary JSON shape.
    We look for a list where at least one element has a 'match_id' key.
    """
    if isinstance(obj, list):
        if any(isinstance(x, dict) and "match_id" in x for x in obj):
            return obj
        for x in obj:
            found = _find_match_list(x)
            if found is not None:
                return found
        return None

    if isinstance(obj, dict):
        for v in obj.values():
            found = _find_match_list(v)
            if found is not None:
                return found
        return None

    return None


def _print_table(rows, columns):
    if not rows:
        print("No matches found.")
        return

    # Convert to strings and compute widths (cap to keep it readable in console)
    max_width = 40
    str_rows = []
    widths = {c: len(c) for c in columns}

    for r in rows:
        sr = {}
        for c in columns:
            val = r.get(c, "")
            s = "" if val is None else str(val)
            if len(s) > max_width:
                s = s[: max_width - 1] + "…"
            sr[c] = s
            widths[c] = min(max_width, max(widths[c], len(s)))
        str_rows.append(sr)

    header = " | ".join(c.ljust(widths[c]) for c in columns)
    sep = "-+-".join("-" * widths[c] for c in columns)
    print(header)
    print(sep)
    for sr in str_rows:
        print(" | ".join(sr[c].ljust(widths[c]) for c in columns))


def _project_rows(rows, columns):
    projected = []
    for r in rows:
        if isinstance(r, dict):
            projected.append({c: r.get(c, None) for c in columns})
    return projected


def _parse_iso_datetime(value):
    """
    Accepts '2026-04-07T14:09:32.000Z' and similar ISO strings.
    Returns aware datetime in UTC, or None if unparsable.
    """
    if not value or not isinstance(value, str):
        return None
    s = value.strip()
    if not s:
        return None
    # Handle trailing 'Z' (UTC) for datetime.fromisoformat
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _parse_date_range_utc(start_date_str, end_date_str):
    """
    START_DATE/END_DATE format: YYYY-MM-DD (inclusive).
    Converts to UTC datetimes covering the full days.
    """
    try:
        start_d = datetime.strptime(start_date_str.strip(), "%Y-%m-%d").date()
        end_d = datetime.strptime(end_date_str.strip(), "%Y-%m-%d").date()
    except Exception as e:
        raise RuntimeError(
            "Invalid START_DATE/END_DATE format. Use YYYY-MM-DD, e.g. 2026-04-01."
        ) from e

    start_dt = datetime(start_d.year, start_d.month, start_d.day, 0, 0, 0, tzinfo=timezone.utc)
    end_dt = datetime(end_d.year, end_d.month, end_d.day, 23, 59, 59, 999999, tzinfo=timezone.utc)
    return start_dt, end_dt


def _filter_past_matches_in_range(matches, start_dt_utc, end_dt_utc):
    out = []
    for m in matches or []:
        if not isinstance(m, dict):
            continue
        if (m.get("status") or "").lower() != "past":
            continue
        dt = _parse_iso_datetime(m.get("match_start_time"))
        if dt is None:
            continue
        if start_dt_utc <= dt <= end_dt_utc:
            out.append(m)
    return out


response = requests.get(url, headers=headers)

if response.status_code == 200:
    print("Success!")
    payload = response.json()
    matches = _find_match_list(payload) or []

    # Adjust/extend columns as needed.
    columns = [
        "match_id",
        "match_type",
        "team_a",
        "team_b",
        "status",
        "match_start_time",
        "city_name",
        "ground_name",
        "tournament_name",
        "overs",
        "match_inning",
    ]

    _print_table(matches, columns)

    final_rows = _project_rows(matches, columns)
    out_path = os.path.join(os.path.dirname(__file__), "my_matches_final1.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(final_rows, f, ensure_ascii=False, indent=2)
    print(f"Wrote {len(final_rows)} matches to: {out_path}")

    csv_out_path = os.path.join(os.path.dirname(__file__), "my_matches_final1.csv")
    with open(csv_out_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(final_rows)
    print(f"Wrote {len(final_rows)} matches to: {csv_out_path}")

    # Read JSON back, filter past matches within .env date range, then print and write.
    json_in_path = out_path
    with open(json_in_path, "r", encoding="utf-8") as f:
        saved_rows = json.load(f)

    start_dt_utc, end_dt_utc = _parse_date_range_utc(start_date_raw, end_date_raw)
    filtered = _filter_past_matches_in_range(saved_rows, start_dt_utc, end_dt_utc)

    print()
    print(
        f'Filtered matches (status="past") between {start_date_raw} and {end_date_raw}:'
    )
    _print_table(filtered, columns)

    filtered_json_path = os.path.join(
        os.path.dirname(__file__), "my_matches_past_filtered.json"
    )
    with open(filtered_json_path, "w", encoding="utf-8") as f:
        json.dump(filtered, f, ensure_ascii=False, indent=2)
    print(f"Wrote {len(filtered)} filtered matches to: {filtered_json_path}")

    filtered_csv_path = os.path.join(
        os.path.dirname(__file__), f"({start_date_raw}TO{end_date_raw}).csv"
    )
    with open(filtered_csv_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(_project_rows(filtered, columns))
    print(f"Wrote {len(filtered)} filtered matches to: {filtered_csv_path}")
else:
    print(f"Failed with status code: {response.status_code}")
    print(response.text)