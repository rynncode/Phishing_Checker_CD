"""
features.py - turns a URL (and, if available, its HTML page) into the features
of Tan's dataset (Phishing_Legitimate_full.csv).

ONE shared function does all the work:  extract_features(url, html=None, page_url=None)
  * url      -> the address the user typed (used for the 17 URL features)
  * html     -> the downloaded page source, or None if it could not be downloaded
  * page_url -> the address the page really came from after redirects
                (used to decide which links are "external")

Definitions follow Tan's data dictionary (Mendeley Data, doi:10.17632/h3cgnj8hft.1)
and Chiew et al. (2019). Tan never published the extraction code, so some
features are our best reading of the text definition. Those are listed in
APPROXIMATE_FEATURES and shown as such in the app.
"""
import ipaddress
import re
from collections import Counter
from urllib.parse import urljoin, urlsplit

import requests
import tldextract
from bs4 import BeautifulSoup

# Offline public-suffix list (bundled with tldextract) - no internet needed.
# include_psl_private_domains=True makes "alice.github.io" its own site,
# instead of treating every github.io page as "github.io".
_tld = tldextract.TLDExtract(suffix_list_urls=(), include_psl_private_domains=True)

SENSITIVE_WORDS = ["secure", "account", "webscr", "login", "ebayisapi", "signin", "banking", "confirm"]
COMMON_TLDS = {"com", "net", "org", "info", "biz", "edu", "gov", "co", "io"}

URL_FEATURE_NAMES = [
    "NumDots", "SubdomainLevel", "PathLevel", "NumDash", "NumDashInHostname", "TildeSymbol",
    "NumUnderscore", "NumPercent", "NumAmpersand", "NumNumericChars", "NoHttps", "IpAddress",
    "HostnameLength", "PathLength", "QueryLength", "NumSensitiveWords", "SubdomainLevelRT",
]

# Features whose exact original rule was never published: our version is a guess.
APPROXIMATE_FEATURES = {
    "RandomString": "Tan's 'random string' detector is not published; we flag long letter+digit mixes or 5+ consonants in a row.",
    "DomainInSubdomains": "We check if a common TLD (com, net, org, ...) appears as a subdomain label, e.g. paypal.com.evil.net.",
    "DomainInPaths": "We check if a common TLD (com, net, org, ...) appears as a word in the path.",
    "EmbeddedBrandName": "Brand = most frequent domain in the page's links; flagged if it appears in the subdomain or path.",
    "InsecureForms": "A form is 'insecure' if its target address (after resolving relative paths) is not HTTPS.",
    "ExtMetaScriptLinkRT": "Share of <meta>, <script> and <link> tags pointing to another domain, with the 17% / 81% rule of Mohammad et al.",
}

FEATURE_DESCRIPTIONS = {
    "NumDots": "Number of dots in the URL",
    "SubdomainLevel": "Number of subdomain levels (www.example.com = 1)",
    "PathLevel": "Number of folders in the path",
    "NumDash": "Number of '-' in the URL",
    "NumDashInHostname": "Number of '-' in the hostname",
    "TildeSymbol": "URL contains '~'",
    "NumUnderscore": "Number of '_' in the URL",
    "NumPercent": "Number of '%' in the URL",
    "NumAmpersand": "Number of '&' in the URL",
    "NumNumericChars": "Number of digits in the URL",
    "NoHttps": "URL does not use HTTPS",
    "RandomString": "URL contains a random-looking string",
    "IpAddress": "Hostname is an IP address",
    "DomainInSubdomains": "A TLD (like .com) is hidden in the subdomain",
    "DomainInPaths": "A TLD (like .com) appears in the path",
    "HostnameLength": "Length of the hostname",
    "PathLength": "Length of the path",
    "QueryLength": "Length of the query string",
    "NumSensitiveWords": "Count of words like 'login', 'secure', 'account'",
    "EmbeddedBrandName": "Another site's brand name is embedded in the URL",
    "PctExtHyperlinks": "Share of links that go to other websites",
    "PctExtResourceUrls": "Share of images/scripts/styles loaded from other websites",
    "ExtFavicon": "Tab icon is loaded from another website",
    "InsecureForms": "A form sends data without HTTPS",
    "RelativeFormAction": "A form uses a relative target address",
    "ExtFormAction": "A form sends data to another website",
    "PctNullSelfRedirectHyperlinks": "Share of links that are empty, '#' or point to the page itself",
    "FrequentDomainNameMismatch": "The most linked-to domain is not the site's own domain",
    "SubmitInfoToEmail": "Page uses 'mailto:' (sends info by e-mail)",
    "IframeOrFrame": "Page uses <iframe> or <frame>",
    "MissingTitle": "Page has no title",
    "SubdomainLevelRT": "Subdomain rule: 1 = normal, 0 = suspicious, -1 = phishing-like",
    "AbnormalExtFormActionR": "Form target rule: 1 = normal, 0 = other site, -1 = empty/blank",
    "ExtMetaScriptLinkRT": "Meta/script/link rule: 1 = mostly own site, 0 = mixed, -1 = mostly other sites",
}


# --------------------------------------------------------------------------- helpers
def normalize_url(url):
    """Add 'http://' if the user typed no scheme (same as the notebook) and drop '#fragment'."""
    url = str(url).strip()
    if "://" not in url:
        url = "http://" + url
    return url.split("#", 1)[0]


def site_of(url_or_host):
    """Registered domain, e.g. 'mail.google.com' -> 'google.com'. Returns '' if none."""
    host = urlsplit(url_or_host).hostname if "://" in url_or_host else url_or_host
    host = (host or "").lower()
    ext = _tld(host)
    # tldextract renamed `registered_domain` in version 5.3; support both names
    domain = getattr(ext, "top_domain_under_public_suffix", None) or getattr(ext, "registered_domain", "")
    return domain or host


def _is_ip(host):
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


def _absolute(link, base):
    """Return the absolute http(s) URL of a link, or None for mailto:, javascript:, etc."""
    link = (link or "").strip()
    if not link or link.startswith("#"):
        return None
    full = urljoin(base, link)
    return full if full.lower().startswith(("http://", "https://")) else None


def _is_external(link, base, own_site):
    full = _absolute(link, base)
    return bool(full) and site_of(full) != own_site


def _looks_random(token):
    if len(token) < 6:
        return False
    digits = sum(c.isdigit() for c in token)
    letters = sum(c.isalpha() for c in token)
    if digits >= 2 and letters >= 2:
        return True
    return re.search(r"[bcdfghjklmnpqrstvwxz]{5,}", token.lower()) is not None


# --------------------------------------------------------------------------- URL features
def url_features(url):
    """The 17 URL features (identical to notebook Section 16.3) + 4 extra URL features."""
    url = normalize_url(url)
    parts = urlsplit(url)
    host, path, query = (parts.hostname or ""), parts.path, parts.query
    is_ip = _is_ip(host)
    sub_level = 0 if is_ip else max(host.count(".") - 1, 0)

    f = {
        "NumDots": url.count("."),
        "SubdomainLevel": sub_level,
        "PathLevel": 0 if path in ("", "/") else path.count("/"),
        "NumDash": url.count("-"),
        "NumDashInHostname": host.count("-"),
        "TildeSymbol": int("~" in url),
        "NumUnderscore": url.count("_"),
        "NumPercent": url.count("%"),
        "NumAmpersand": url.count("&"),
        "NumNumericChars": sum(ch.isdigit() for ch in url),
        "NoHttps": int(parts.scheme.lower() != "https"),
        "IpAddress": int(is_ip),
        "HostnameLength": len(host),
        "PathLength": len(path),
        "QueryLength": len(query),
        "NumSensitiveWords": sum(w in url.lower() for w in SENSITIVE_WORDS),
        "SubdomainLevelRT": 1 if sub_level <= 1 else (0 if sub_level == 2 else -1),
    }

    # The 4 URL features with unpublished rules (approximations, see APPROXIMATE_FEATURES)
    ext = _tld(host)
    sub_labels = [s for s in ext.subdomain.split(".") if s] if not is_ip else []
    path_words = [w for w in re.split(r"[^a-z0-9]+", path.lower()) if w]
    tokens = [t for t in re.split(r"[^A-Za-z0-9]+", host + path) if t]
    f["RandomString"] = int(any(_looks_random(t) for t in tokens))
    f["DomainInSubdomains"] = int(any(s.lower() in COMMON_TLDS for s in sub_labels))
    f["DomainInPaths"] = int(any(w in COMMON_TLDS for w in path_words))
    return f


# --------------------------------------------------------------------------- HTML features
def html_features(html, page_url, typed_url):
    """The 13 HTML features + EmbeddedBrandName (needs the page's links)."""
    soup = BeautifulSoup(html, "html.parser")
    own = site_of(page_url)
    page_norm = page_url.rstrip("/")

    # Hyperlinks (<a href>)
    hrefs = [a.get("href", "") for a in soup.find_all("a")]
    n_links = len(hrefs)
    n_ext, n_null = 0, 0
    for h in hrefs:
        hs = (h or "").strip()
        low = hs.lower()
        if (not hs or hs.startswith("#") or low.startswith(("javascript:", "about:blank", "file:"))
                or urljoin(page_url, hs).rstrip("/") == page_norm):
            n_null += 1
        elif _is_external(hs, page_url, own):
            n_ext += 1

    # Resources (images, scripts, styles, frames, media)
    res = []
    for tag, attr in [("img", "src"), ("script", "src"), ("link", "href"), ("iframe", "src"),
                      ("frame", "src"), ("embed", "src"), ("source", "src"), ("video", "src"), ("audio", "src")]:
        res += [t.get(attr) for t in soup.find_all(tag) if t.get(attr)]
    n_res_ext = sum(_is_external(r, page_url, own) for r in res)

    # Favicon
    ext_favicon = 0
    for link in soup.find_all("link"):
        rel = " ".join(link.get("rel", [])).lower() if isinstance(link.get("rel"), list) else str(link.get("rel", "")).lower()
        if "icon" in rel and _is_external(link.get("href", ""), page_url, own):
            ext_favicon = 1

    # Forms
    insecure = relative = external = abnormal = 0
    for form in soup.find_all("form"):
        action = form.get("action")
        if action is None:                       # no action attribute -> form posts back to this page
            target = page_url
            is_rel = is_abn = False
        else:
            a = action.strip()
            low = a.lower()
            is_abn = a in ("", "#") or low.startswith(("about:blank", "javascript:"))
            is_rel = not low.startswith(("http://", "https://", "//"))
            target = urljoin(page_url, a)
            if not is_abn and not is_rel and site_of(target) != own:
                external = 1
        relative |= int(is_rel)
        abnormal |= int(is_abn)
        if not is_abn and not target.lower().startswith("https://"):
            insecure = 1
    abnormal_ext_r = -1 if abnormal else (0 if external else 1)

    # Most frequent domain among all links/resources
    all_urls = [_absolute(u, page_url) for u in hrefs + res]
    domains = Counter(site_of(u) for u in all_urls if u)
    top_domain = domains.most_common(1)[0][0] if domains else own
    freq_mismatch = int(bool(domains) and top_domain != own)

    # Brand embedded in URL: most frequent domain's name appears in subdomain or path
    brand = _tld(top_domain).domain.lower() if top_domain else ""
    t_parts = urlsplit(normalize_url(typed_url))
    t_sub = _tld(t_parts.hostname or "").subdomain.lower()
    embedded = int(len(brand) >= 3 and top_domain != site_of(typed_url)
                   and (brand in t_sub or brand in t_parts.path.lower()))

    # <meta>, <script>, <link> tags pointing to another site
    msl = soup.find_all(["meta", "script", "link"])
    n_msl_ext = 0
    for t in msl:
        vals = [t.get("src"), t.get("href"), t.get("content")]
        if any(v and str(v).lower().startswith(("http://", "https://", "//"))
               and _is_external(str(v), page_url, own) for v in vals):
            n_msl_ext += 1
    pct_msl = n_msl_ext / len(msl) if msl else 0.0
    msl_rt = 1 if pct_msl < 0.17 else (0 if pct_msl <= 0.81 else -1)

    title = soup.find("title")
    lower_html = html.lower()
    return {
        "EmbeddedBrandName": embedded,
        "PctExtHyperlinks": n_ext / n_links if n_links else 0.0,
        "PctExtResourceUrls": n_res_ext / len(res) if res else 0.0,
        "ExtFavicon": ext_favicon,
        "InsecureForms": insecure,
        "RelativeFormAction": relative,
        "ExtFormAction": external,
        "PctNullSelfRedirectHyperlinks": n_null / n_links if n_links else 0.0,
        "FrequentDomainNameMismatch": freq_mismatch,
        "SubmitInfoToEmail": int("mailto:" in lower_html),
        "IframeOrFrame": int(bool(soup.find(["iframe", "frame"]))),
        "MissingTitle": int(title is None or not title.get_text(strip=True)),
        "AbnormalExtFormActionR": abnormal_ext_r,
        "ExtMetaScriptLinkRT": msl_rt,
    }, {"links": n_links, "resources": len(res), "forms": len(soup.find_all("form")), "top_domain": top_domain}


# --------------------------------------------------------------------------- the ONE shared function
def extract_features(url, html=None, page_url=None):
    """Return (features: dict, info: dict).

    With html  -> all 34 features (full model can be used).
    Without    -> only URL features (the app then uses the URL-only model).
    """
    feats = url_features(url)
    info = {"has_html": html is not None}
    if html is not None:
        h, extra = html_features(html, page_url or normalize_url(url), url)
        feats.update(h)
        info.update(extra)
    return feats, info


# --------------------------------------------------------------------------- downloading the page
def fetch_page(url, timeout=8, max_bytes=3_000_000):
    """Download the page's HTML (no JavaScript is run, nothing is clicked).

    Returns dict(ok, html, final_url, status, error).
    """
    url = normalize_url(url)
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) PhishingCheckerStudentProject/1.0",
               "Accept": "text/html,application/xhtml+xml"}
    try:
        r = requests.get(url, headers=headers, timeout=timeout, allow_redirects=True, stream=True)
        content = r.raw.read(max_bytes, decode_content=True)
        r.close()
        ctype = r.headers.get("Content-Type", "")
        if r.status_code >= 400:
            return {"ok": False, "html": None, "final_url": r.url, "status": r.status_code,
                    "error": f"The website answered with error {r.status_code}."}
        if "html" not in ctype.lower() and not content.lstrip()[:15].lower().startswith((b"<!doctype", b"<html")):
            return {"ok": False, "html": None, "final_url": r.url, "status": r.status_code,
                    "error": f"The address did not return a web page (content type: {ctype or 'unknown'})."}
        html = content.decode(r.encoding or r.apparent_encoding or "utf-8", errors="replace")
        return {"ok": True, "html": html, "final_url": r.url, "status": r.status_code, "error": None}
    except requests.exceptions.SSLError:
        return {"ok": False, "html": None, "final_url": url, "status": None,
                "error": "The site's security certificate is invalid (this alone is a warning sign)."}
    except requests.exceptions.Timeout:
        return {"ok": False, "html": None, "final_url": url, "status": None, "error": "The website took too long to answer."}
    except requests.exceptions.RequestException as e:
        return {"ok": False, "html": None, "final_url": url, "status": None,
                "error": f"The website could not be reached ({type(e).__name__})."}
