# Find YouTube sponsorships and promo codes, in Python

Find which YouTube creators a brand sponsors, or which brands sponsor a channel or a niche. Each row is one video and one sponsor, with the brand, its domain, the promo code and tracked link when the video has them, the ad timestamp when the video has a sponsor chapter, the evidence text and a confidence score. The script prints a per-brand summary and writes everything to a CSV.

```
$ python sponsorships.py --brand NordVPN
5 sponsorship rows -> sponsorships.csv

NordVPN: 5 videos on 5 channels

  NordVPN | POST Wrestling (22,500 subs) | code postwrestling | at 47:17
      WrestleMania 39 Night 2 POST Show, WWE Sale to Endeavor | MANIA WEEK
  NordVPN | MaskedNintendoBandit (338,000 subs) | code nintendobandit | at 0:00
      This was Missing in Breath of the Wild (Zelda Theory)
  NordVPN | Squire (802,000 subs) | code squire | at -
      Hearts of Iron 4: Spies in Real Life
  NordVPN | 9to5Google (438,000 subs) | code - | at -
      A RAMpocalypse Survival Guide with Damien Wilde
  NordVPN | One Shot Questers (888,000 subs) | code - | at -
      That ONE person who ALWAYS messes up in Dungeons and Dragons

3 of 5 rows carry a promo code.
```
(Real actor rows from a NordVPN brand search on 16 November 2026, replayed through this script by the offline test in `tests/`. The sample file [`examples/sample_rows.json`](examples/sample_rows.json) keeps 5 of the 30 rows that run returned, chosen to show rows with and without a promo code; the summary counts above are for those 5 rows.)

> **Disclosure:** I build and maintain the Apify actor this script calls, [YouTube Sponsorship Tracker](https://apify.com/transparent_meteorite/youtube-sponsorship-tracker?fpr=rnmakg). It is a paid, pay-per-result actor, and links to Apify in this README carry my referral code. The script itself is MIT licensed.

## Is there a free way?

Partly. The [YouTube Data API](https://developers.google.com/youtube/v3) is free within a daily quota and returns video titles and descriptions. Sponsor reads are not a field there, though: you would search, pull descriptions, and write your own rules for "sponsored by", vanity links, promo codes and sponsor chapters, then keep up with the many ways creators phrase them. Search calls are also the most expensive part of the quota.

If you need a few channels, reading the descriptions by hand works. The actor reads public YouTube pages (no API key), applies fixed detection rules and returns the evidence with each row so you can check it.

Typical uses: brand and influencer-marketing teams checking where competitors spend, agencies shortlisting creators with a sponsor history, and creators looking for brands that already buy YouTube ads in their niche.

## Quick start

1. Create a free Apify account ([apify.com](https://apify.com/?fpr=rnmakg)). The free plan includes monthly platform credit.
2. Copy your API token from **Console > Settings > API & Integrations**.
3. Run:

```bash
git clone https://github.com/Mamoo85/youtube-sponsorship-tracker-python
cd youtube-sponsorship-tracker-python
pip install -r requirements.txt
export APIFY_TOKEN=your_token          # PowerShell: $env:APIFY_TOKEN="your_token"
python sponsorships.py --brand NordVPN
```

## Options

| Flag | Meaning | Default |
|---|---|---|
| `--brand` | Brand names. Searches for videos that brand sponsors |  |
| `--channel` | `@handle`, channel URL or `UC...` id. Checks recent videos and returns every sponsor |  |
| `--keyword` | Niche searches (`"home espresso"`). Checks top videos and returns every sponsor |  |
| `--max-videos` | Brand mode: sponsored videos per brand. Channel and keyword mode: videos to check | `20` |
| `--published-after` | Skip older videos: a date (`2025-01-31`) or a period (`"6 months"`) |  |
| `--min-confidence` | 0 to 100. `80` keeps only explicit sponsor reads, promo codes and ad chapters | `50` |
| `--only-new` | Return only video and brand pairs not delivered on earlier runs | off |
| `--max` | Hard cap on rows (and charges). `0` = no cap | `0` |
| `--show` | Rows to print | `10` |
| `--csv` | Output path | `sponsorships.csv` |

Give at least one of `--brand`, `--channel` or `--keyword`. The flags map to the actor's `brands`, `channels`, `keywords`, `maxVideos`, `publishedAfter`, `minConfidence`, `onlyNew` and `maxItems` inputs. With a brand plus channels or keywords, only that brand's rows are returned.

## Output columns

`sponsorBrand, sponsorDomain, promoCode, trackedLink, sponsorTimestamp, confidence, channelName, channelHandle, channelSubscribers, title, publishedAt, views, url, signals, evidence, scrapedAt`

`signals` lists which rules fired (for example `sponsoredBy`, `offerLink`, `promoCode`, `sponsorChapter`). The actor also returns likes, comments, duration, the channel id and URL, the thumbnail and how many sponsors the video has.

## Limits

- Detection reads descriptions, chapters and links. A sponsor mentioned only out loud in the video, with nothing in the description, is not found.
- A promo code or ad timestamp is returned only when the video publishes one. In the 30-row NordVPN sample run, 3 rows had a promo code and 8 had a sponsor chapter timestamp; the rest were found through sponsor wording and tracked links.
- Brand search finds videos YouTube's search surfaces for that brand, not every sponsorship that exists. Old videos can rank high; use `--published-after` for recent deals.
- Subscriber and view counts are as shown on YouTube when the row was collected.

## Cost

The actor is pay per result: each row delivered is charged, plus a small actor-start charge per run, and rows that are filtered out are not charged. Small runs fit in the monthly credit of the Apify free plan. Check the actor's Pricing tab for the current rate; it is lower on paid Apify plans.

## Tests

`python -m unittest discover -s tests -v` runs the script against a fake Apify client that returns the real rows in `examples/sample_rows.json`. It checks both the apify-client 1.x/2.x and 3.x return types, that every input field sent exists in the actor's input schema, and that every CSV column exists in the rows. It does not call Apify.

## Related

- [YouTube Sponsorship Tracker on Apify](https://apify.com/transparent_meteorite/youtube-sponsorship-tracker?fpr=rnmakg)
- [Changelog Monitor](https://apify.com/transparent_meteorite/changelog-monitor?fpr=rnmakg): track competitor release notes and GitHub releases. Python script: [changelog-monitor-python](https://github.com/Mamoo85/changelog-monitor-python)
- Tutorial: [Find which YouTubers a brand sponsors, with Python](https://mamoo85.github.io/open-data-actors/articles/find-youtube-sponsorships-python.html)

Questions or a field you need? Open an issue here.
