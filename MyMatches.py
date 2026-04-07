import requests
import json
import os
import csv

url = "https://api.cricheroes.in/api/v1/match/get-my-web-Matches?pagesize=30&pageno=1"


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
else:
    print(f"Failed with status code: {response.status_code}")
    print(response.text)