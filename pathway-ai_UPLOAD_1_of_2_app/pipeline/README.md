# Live Opportunity Feed

The pipeline is an optional extension. It writes only verified records to `data/imported/`; curated records in `data/opportunities/` are never modified. `LIVE_FEED_ENABLED` defaults to `true`. If `GROQ_API_KEY` is absent, the pipeline logs that extraction is skipped and exits without publishing. The app displays committed, verified feed snapshots whenever the switch is enabled; it does not need a Groq key to read already-published data. The key is required only when the scheduled pipeline fetches and extracts new material.

## Configuration

Set `GROQ_API_KEY` as a repository/host secret. `GROQ_MODEL` and `CONTACT_EMAIL` are optional environment variables. Never put credentials in YAML, source files, logs, or committed Streamlit secrets. `LIVE_FEED_ENABLED=false` disables feed fetching, extraction, verification and publication.

## Verification policy

Only HTTPS URLs on `sources.yaml`'s explicit allowlist or listed suffixes are considered. Redirects are not followed; robots.txt is respected; page size, request time, crawl depth, per-domain pages and per-run publication count are capped. Discovery follows same-domain links only. Every requirement and deadline needs an exact quote in the fetched page. A separate Groq prompt must agree on the deadline and mandatory requirements. Deterministic checks reject expired deadlines, fee signals and early sensitive-document requests. Any failure means the record is held back or an existing imported record is hidden. AI output is untrusted and is validated with the existing Pydantic `Opportunity` model before publication. Automatic checks verify the source, deadline and extracted quotes; they do **not** approve eligibility rules. Every extracted rule remains `proposed` until an authenticated human curator reviews and approves it in the Curator Console. Until then, those rules are excluded from eligibility evaluation and the UI explicitly shows that review is pending.

## Adding a domain

1. Confirm the domain is the provider's official domain using the provider's own website and published programme information.
2. Add the exact registrable domain or required hostname under `allowed_domains` in `pipeline/sources.yaml` and document why it is official in the related opportunity record's `official_domain_note`.
3. Add or update the opportunity's `official_url` in the curated source corpus only through the project's existing curator/data review process; the runtime watch list is generated automatically from those `official_url` values.
4. Add offline tests for the domain policy and its redirect behavior. Never add RSS feeds, aggregators, APIs or job-board domains. Domains are not fetched merely because they were added to the list; they must also appear as a watch-page domain or same-domain discovered link.

## Job links

Indeed and LinkedIn templates are provided for opening searches in the student's browser only. Query and location values must be URL-encoded by the UI. The server pipeline never fetches either job site.

## Operation

Run `python -m pipeline.run`. GitHub Actions runs every 12 hours and supports manual dispatch. The workflow stages only `data/imported/` for commits. Imported feed data is optional; the curated catalogue remains the fallback. The app can display an existing verified snapshot without an AI key, so core discovery continues during AI outages. Set `LIVE_FEED_ENABLED=false` to hide imported snapshots.
