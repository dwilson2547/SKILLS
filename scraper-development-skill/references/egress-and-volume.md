# Egress & Volume Doctrine

Rate limiting (request-auth) controls **how fast** requests go out. It says nothing about
**where from** or **how many**. This reference covers the two questions request-auth cannot answer:
the IP the target site sees, and the total request budget of the job.

The motivating incident: in 2026-10 a full-catalogue crawl egressed from the home IP (there was
no proxy routing anywhere in the stack) and got the home IP banned. The write-up is that
scraper project's `docs/issues/2026_10_16_home_ip_ban_no_proxy_egress.md`
(`doc-indexer find home_ip_ban_no_proxy_egress`).

---

## Where requests actually come from

Every target-site fetch, no matter which path it takes, leaves from the IP of whatever machine
the fetch runs on. Today the stack runs on the home cluster, so all of these egress from the
home IP:

- the scraper's own `requests.get(...)` / Playwright navigation (run from home)
- webcache's server-side fetch on a `get()` miss (webcache fetches on your behalf)
- webcache `/render` → shared browserless instance (browserless fetches on your behalf)

Request-auth permits wrap these fetches but do not change their source IP. Pacing from one IP
is still one IP — a million polite requests from one address still burns that address.

The scraper's own fetches can be moved off the cluster IP with pod-level proxy env vars (see
below); the two cache-service paths currently cannot — they are not proxy-aware.

**Cache calls are never proxied and never need to be.** `web_cache` / `img_cache` / `vid_cache` /
`file_cache` lookups, stores, and `render` calls are internal cluster traffic; a proxy belongs
only on the outbound target-site fetch layer. Do not put a proxy between the scraper and
webcache.

### Proxy placement rule

The supported mechanism is **deployment-level proxy egress**: `HTTPS_PROXY` / `https_proxy` set
on the scraper's pod (in the Scraper manifest under `infra/cluster-config/`), with `NO_PROXY` /
`no_proxy` covering every cluster-internal service so webcache, request-auth, and database
traffic stay direct. `requests`/`httpx` read these variables; gRPC clients read `https_proxy`,
so `NO_PROXY` must be set as well or even the request-auth permits get routed through the proxy.
Configure it in the deployment, not in scraper code — no private `proxies=` wired into a
`requests.Session`. Working pattern: the proxy-egress scraper deployment in
`infra/cluster-config/` (`grep -rl HTTPS_PROXY infra/cluster-config`).

Its limits matter: env-var proxying covers **only fetches the scraper process itself makes**.
webcache's own server-side fetches (miss-path fetch, `/render` via shared browserless) are not
proxy-aware and still egress from the cluster IP. So a proxy-egress scraper must keep the
check-before-fetch shape — the scraper fetches and then stores into the cache — and must not
lean on webcache server-side fetch or `/render` for the proxied domain. Stack-side per-domain
routing inside webcache remains a future option, not a built thing.

---

## Volume budgeting (recon-phase, mandatory)

Before writing the scraper, estimate the **total number of target-site requests** the completed
job represents, from the recon data itself: tree size × pages per node, listing counts, media
per listing. Write the number down as part of the investigation summary.

Interpretation:

| Estimated requests | Egress requirement |
|---|---|
| One-off (tens to hundreds) | Home egress fine; webcache `/render` fine. |
| Moderate (low thousands, one-shot run) | Home egress usually fine; state the estimate to the user before starting. |
| Sustained or high-volume (10k+ requests, or any recurring crawl) | Do **not** run on home-IP egress. Requires per-domain proxy routing (if built) or a deployment whose egress is not the home connection, plus explicit user sign-off on the volume estimate before the first run. |

A recon result of "no CAPTCHA, clean 200s on replay" means the request **works** — it says
nothing about whether the site tolerates the job's volume from one IP. Never treat recon success
as volume clearance.

The scraper's 403/429 stop-all rule is a last line of defense, not a safety mechanism: by the
time it fires, the IP is already burned. The volume budget is the safety mechanism.

---

## Shared webcache `/render` — one-off scrapes only

`client.render(url, ...)` runs the URL through webcache's shared browserless (headless Chrome)
instance. That instance is sized and intended for **one-off scrapes** — a single page that needs
JS rendering, a quick investigation, a small batch. It is shared cluster infrastructure with one
browser session per request slot.

**Using `/render` as the render engine of a long-term or high-volume scraper is abuse of the
service.** It was never intended to be a persistent crawl backend: a sustained crawl monopolizes
the shared Chrome instance, distorts its cookies/session state, and pins all its traffic to the
home IP at whatever volume the crawler demands.

Rules:

- One-off scrape or small batch → `client.render(...)` is fine.
- Long-term scraper, recurring job, or anything past the moderate volume band → the scraper runs
  **its own dedicated browser or its own dedicated stack** (its own Playwright/browserless
  deployment, its own egress), not the shared webcache render path.
- If a scraper's design would call `/render` in a loop, stop and redesign — that is the signal
  it needs dedicated infrastructure.

---

## Checklist for every new scraper

1. Estimated total target-site requests: `<number> — show the arithmetic`
2. Egress source: `<home IP / proxied / dedicated deployment>` — must match the volume band above
3. Render path: `<none / webcache render (one-off only) / dedicated browser>`
4. If volume band is "sustained or high-volume": user sign-off on the estimate recorded in the
   project readme before the first run
