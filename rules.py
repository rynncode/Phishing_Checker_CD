"""
rules.py - a small, transparent rule layer on top of the Random Forest.

Why? Our training data is from 2015-2017. The real-world test (notebook
Section 16) showed the URL part of the model drops from F1 0.897 to 0.457 on
modern URLs. So we add a few simple rules that anyone can read and check:

  1. Free hosting / file-sharing / form services  -> at least "Suspicious"
     (anyone can publish a page there, so the big domain name means nothing)
  2. Known popular site (Tranco top list)           -> "Likely safe"
  3. IP address instead of a name, '@' in the URL,
     or punycode (xn--) look-alike letters          -> at least "Suspicious"
  4. Otherwise the model decides, with a "Suspicious" middle zone.
"""
import csv
import io
import os
import zipfile
from urllib.parse import urlsplit

import requests

from features import normalize_url, site_of, _is_ip

HERE = os.path.dirname(os.path.abspath(__file__))
TRANCO_FILE = os.path.join(HERE, "data", "tranco_top.csv")
TRANCO_URL = "https://tranco-list.eu/top-1m.csv.zip"
TRANCO_TOP_N = 10_000

# Verdict levels, from best to worst
SAFE, SUSPICIOUS, PHISHING = "Likely safe", "Suspicious", "Likely phishing"
LEVEL = {SAFE: 0, SUSPICIOUS: 1, PHISHING: 2}

# Hosts where anyone can create a page. Matched on the END of the hostname.
FREE_HOSTS = [
    "wixsite.com", "wix.com", "weebly.com", "webflow.io", "square.site", "godaddysites.com",
    "wordpress.com", "blogspot.com", "blogger.com", "000webhostapp.com", "000webhost.com",
    "repl.co", "replit.app", "replit.dev", "glitch.me", "github.io", "gitlab.io",
    "netlify.app", "vercel.app", "pages.dev", "workers.dev", "web.app", "firebaseapp.com",
    "herokuapp.com", "onrender.com", "fly.dev", "surge.sh", "ngrok.io", "ngrok-free.app",
    "sites.google.com", "docs.google.com", "forms.gle", "drive.google.com",
    "storage.googleapis.com", "firebasestorage.googleapis.com", "appspot.com",
    "jimdosite.com", "yolasite.com", "strikingly.com", "mystrikingly.com", "site123.me",
    "carrd.co", "notion.site", "framer.website", "typedream.app", "webnode.page",
    "ipfs.io", "dweb.link", "translate.goog", "linktr.ee", "bit.ly", "tinyurl.com",
]

# Used only if the Tranco list cannot be downloaded (e.g. no internet).
FALLBACK_SAFE = [
    "google.com", "youtube.com", "facebook.com", "instagram.com", "twitter.com", "x.com",
    "wikipedia.org", "amazon.com", "apple.com", "microsoft.com", "live.com", "office.com",
    "linkedin.com", "netflix.com", "yahoo.com", "github.com", "reddit.com", "tiktok.com",
    "whatsapp.com", "zoom.us", "paypal.com", "ebay.com", "shopee.ph", "lazada.com.ph",
    "gcash.com", "bdo.com.ph", "bpi.com.ph", "metrobank.com.ph", "gov.ph", "pypi.org",
    "python.org", "stackoverflow.com", "kaggle.com", "spotify.com", "canva.com", "openai.com",
]


def load_allowlist():
    """Return (set_of_domains, source_text). Downloads Tranco once and saves it in data/."""
    if os.path.exists(TRANCO_FILE):
        with open(TRANCO_FILE, encoding="utf-8") as f:
            domains = {row[1].strip().lower() for row in csv.reader(f) if len(row) > 1}
        return domains, f"Tranco top {len(domains):,} (saved copy in data/tranco_top.csv)"
    try:
        r = requests.get(TRANCO_URL, timeout=30)
        r.raise_for_status()
        with zipfile.ZipFile(io.BytesIO(r.content)) as z:
            text = z.read(z.namelist()[0]).decode("utf-8")
        rows = []
        for line in text.splitlines():
            rank, domain = line.split(",", 1)
            rows.append((rank, domain.strip().lower()))
            if len(rows) >= TRANCO_TOP_N:
                break
        os.makedirs(os.path.dirname(TRANCO_FILE), exist_ok=True)
        with open(TRANCO_FILE, "w", encoding="utf-8", newline="") as f:
            csv.writer(f).writerows(rows)
        return {d for _, d in rows}, f"Tranco top {len(rows):,} (downloaded just now)"
    except Exception as e:  # no internet, site down, ...
        return set(FALLBACK_SAFE), f"small built-in list of {len(FALLBACK_SAFE)} sites (Tranco download failed: {type(e).__name__})"


def free_host_of(host):
    host = (host or "").lower()
    for fh in FREE_HOSTS:
        if host == fh or host.endswith("." + fh):
            return fh
    return None


def model_verdict(prob, low=0.35, high=0.65):
    if prob >= high:
        return PHISHING
    if prob >= low:
        return SUSPICIOUS
    return SAFE


def decide(url, prob, allowlist, low=0.35, high=0.65, final_url=None):
    """Combine the model probability with the rules.

    Returns dict(verdict, model_verdict, rules=[(rule name, effect, explanation)]).
    """
    url = normalize_url(url)
    host = (urlsplit(url).hostname or "").lower()
    site = site_of(url)
    mv = model_verdict(prob, low, high)
    verdict = mv
    fired = []

    def at_least(level, name, why):
        nonlocal verdict
        if LEVEL[level] > LEVEL[verdict]:
            verdict = level
            fired.append((name, f"raised to '{level}'", why))
        else:
            fired.append((name, "no change (already this level or worse)", why))

    final_host = (urlsplit(final_url).hostname or "").lower() if final_url else host
    final_site = site_of(final_url) if final_url else site
    fh = free_host_of(host) or free_host_of(final_host)
    risky_host = bool(fh) or _is_ip(host) or "xn--" in host or "@" in url

    if fh:
        at_least(SUSPICIOUS, "Free hosting / sharing service",
                 f"The page is on {fh} (a free hosting, file-sharing, form or link-shortening service), where anyone can publish a page. The well-known name does not mean the page is safe.")
    if _is_ip(host):
        at_least(SUSPICIOUS, "IP address instead of a name", "Real companies almost always use a domain name.")
    if "xn--" in host:
        at_least(SUSPICIOUS, "Punycode (look-alike letters)",
                 "The name uses special characters that can imitate another site (e.g. 'аpple' with a Cyrillic 'а').")
    if "@" in url:
        at_least(SUSPICIOUS, "'@' in the address", "Browsers ignore everything before '@', a trick to hide the real site.")

    redirected = final_site != site
    if redirected:
        fired.append(("Redirect to another site", "information only",
                      f"The address sent us on to {final_site}. The page features describe that page."))

    # A redirect only counts as safe if BOTH the typed site and the final site are well known
    if not risky_host and site in allowlist and final_site in allowlist:
        if verdict != SAFE:
            fired.append(("Known popular site", f"lowered to '{SAFE}'",
                          f"{site} is in the list of the most visited websites. The model's '{mv}' is probably a false alarm caused by old training data."))
        else:
            fired.append(("Known popular site", "no change (model agrees)", f"{site} is in the list of the most visited websites."))
        verdict = SAFE
    elif not risky_host and site in allowlist and redirected:
        at_least(SUSPICIOUS, "Known site redirects to an unknown site",
                 f"{site} is well known, but it sent us on to {final_site}, which is not. Popular sites can be misused as a jump-off point.")

    return {"verdict": verdict, "model_verdict": mv, "rules": fired, "site": site}
