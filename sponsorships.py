"""Find YouTube sponsorships from Python: which creators a brand sponsors, or which brands sponsor a channel or niche.

Usage
-----
    export APIFY_TOKEN=...            # Windows PowerShell: $env:APIFY_TOKEN="..."
    python sponsorships.py --brand NordVPN Squarespace --max-videos 20
    python sponsorships.py --channel @mkbhd @LinusTechTips
    python sponsorships.py --keyword "home espresso" --published-after "6 months"

One row per video and sponsor: brand, domain, promo code, tracked link, the ad
timestamp when the video has one, the evidence text and a confidence score.
Prints a per-brand summary and writes every row to a CSV.
"""
import argparse
import csv
import os
import sys
from collections import Counter, defaultdict

from apify_client import ApifyClient

ACTOR_ID = "transparent_meteorite/youtube-sponsorship-tracker"
CSV_FIELDS = [
    "sponsorBrand", "sponsorDomain", "promoCode", "trackedLink", "sponsorTimestamp", "confidence",
    "channelName", "channelHandle", "channelSubscribers", "title", "publishedAt", "views",
    "url", "signals", "evidence", "scrapedAt",
]
def run_actor(token: str, run_input: dict) -> list[dict]:
    """Start the actor, wait for it to finish, return the dataset rows.

    Works with apify-client 1.x/2.x (call() returns a dict) and 3.x (returns a model).
    """
    client = ApifyClient(token)
    run = client.actor(ACTOR_ID).call(run_input=run_input)
    if run is None:
        sys.exit("The actor run did not start.")
    if isinstance(run, dict):
        status, dataset_id = run.get("status"), run.get("defaultDatasetId")
    else:
        status, dataset_id = run.status, run.default_dataset_id
    status = str(getattr(status, "value", status))
    if status != "SUCCEEDED":
        sys.exit(f"The actor run ended with status {status}.")
    return list(client.dataset(dataset_id).iterate_items())


def flat(value):
    if isinstance(value, list):
        return " | ".join(str(v) for v in value)
    return value


def write_csv(path: str, rows: list[dict]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CSV_FIELDS, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: flat(r.get(k)) for k in CSV_FIELDS})


def get_token() -> str:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")  # non-ASCII names on a Windows console
    token = os.getenv("APIFY_TOKEN")
    if not token:
        sys.exit("Set APIFY_TOKEN first (Apify console > Settings > API & Integrations).")
    return token



def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--brand", nargs="+", default=[], help="brand names, e.g. NordVPN")
    p.add_argument("--channel", nargs="+", default=[], help="@handle, channel URL or UC... id")
    p.add_argument("--keyword", nargs="+", default=[], help='niche searches, e.g. "budget travel vlog"')
    p.add_argument("--max-videos", type=int, default=20,
                   help="brand mode: sponsored videos per brand; channel/keyword mode: videos to check")
    p.add_argument("--published-after", help='skip older videos: a date (2025-01-31) or "6 months"')
    p.add_argument("--min-confidence", type=int, default=50,
                   help="0-100; 80 keeps only explicit sponsor reads and promo codes")
    p.add_argument("--only-new", action="store_true", help="return only video+brand pairs not delivered before")
    p.add_argument("--max", type=int, default=0, help="hard cap on rows (and charges); 0 = no cap")
    p.add_argument("--show", type=int, default=10, help="rows to print")
    p.add_argument("--csv", default="sponsorships.csv")
    a = p.parse_args()
    if not (a.brand or a.channel or a.keyword):
        p.error("give at least one --brand, --channel or --keyword")
    token = get_token()

    run_input = {k: v for k, v in (("brands", a.brand), ("channels", a.channel), ("keywords", a.keyword)) if v}
    run_input.update({
        "maxVideos": a.max_videos,
        "minConfidence": a.min_confidence,
        "onlyNew": a.only_new,
        "maxItems": a.max,
    })
    if a.published_after:
        run_input["publishedAfter"] = a.published_after

    rows = run_actor(token, run_input)
    write_csv(a.csv, rows)
    print(f"{len(rows)} sponsorship rows -> {a.csv}\n")

    channels = defaultdict(set)
    for r in rows:
        channels[r.get("sponsorBrand")].add(r.get("channelName"))
    for brand, n in Counter(r.get("sponsorBrand") for r in rows).most_common():
        print(f"{brand}: {n} videos on {len(channels[brand])} channels")
    print()
    for r in sorted(rows, key=lambda r: r.get("confidence") or 0, reverse=True)[:a.show]:
        subs = r.get("channelSubscribers")
        subs = f"{subs:,} subs" if isinstance(subs, int) else "subs n/a"
        code = r.get("promoCode") or "-"
        at = r.get("sponsorTimestamp") or "-"
        print(f"  {r.get('sponsorBrand')} | {r.get('channelName')} ({subs}) | code {code} | at {at}")
        print(f"      {r.get('title')}")
    with_code = sum(1 for r in rows if r.get("promoCode"))
    print(f"\n{with_code} of {len(rows)} rows carry a promo code.")


if __name__ == "__main__":
    main()
