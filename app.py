"""
Phishing Website Checker - Streamlit app for Group CD (CST 9/L - Machine Learning)

Run it with:   streamlit run app.py

How it works (one URL):
  1. Download the page's HTML (no JavaScript is run).
  2. extract_features() turns the URL + HTML into the dataset's features.
  3. The Random Forest from our notebook gives a phishing probability.
       - Page downloaded     -> full model (34 features)
       - Page NOT downloaded -> URL-only model (17 features), clearly marked
  4. A few transparent rules (rules.py) adjust the final verdict.
"""
import pandas as pd
import streamlit as st

from features import (APPROXIMATE_FEATURES, FEATURE_DESCRIPTIONS, extract_features, fetch_page,
                      normalize_url)
from model import SELECTED_FEATURES, URL_FEATURES, build_models
from rules import FREE_HOSTS, PHISHING, SAFE, SUSPICIOUS, decide, load_allowlist

st.set_page_config(page_title="Phishing Website Checker", page_icon="🎣", layout="wide")

COLORS = {SAFE: "#1b8a3a", SUSPICIOUS: "#c98a00", PHISHING: "#c62828"}
ICONS = {SAFE: "✅", SUSPICIOUS: "⚠️", PHISHING: "🚫"}


# ----------------------------------------------------------------------------- load once
@st.cache_resource(show_spinner="Training the Random Forest from the dataset (only the first time)...")
def get_models():
    return build_models()


@st.cache_resource(show_spinner="Loading the list of popular websites...")
def get_allowlist():
    return load_allowlist()


models = get_models()
allowlist, allowlist_source = get_allowlist()

# Typical values of each feature in the training data, to compare against
X_train, y_train = models["X_train"], models["y_train"]
typical_legit = X_train[y_train == 0].mean()
typical_phish = X_train[y_train == 1].mean()
importance = pd.Series(models["full"].feature_importances_, index=SELECTED_FEATURES)

# ----------------------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("Settings")
    fetch_html = st.checkbox("Download the web page (recommended)", value=True,
                             help="Needed for the full 34-feature model. Untick to test the URL-only model.")
    st.markdown("**Verdict zones** (phishing probability from the model)")
    low, high = st.slider("Suspicious zone", 0.0, 1.0, (0.35, 0.65), 0.05,
                          help=f"Below the first value: '{SAFE}'. Between: '{SUSPICIOUS}'. Above the second: '{PHISHING}'.")
    st.divider()
    st.subheader("Model")
    fs, us = models["full_scores"], models["url_scores"]
    st.markdown(
        f"Random Forest, 200 trees (configuration A)  \n"
        f"Trained on {len(X_train):,} pages from Tan's dataset (2015–2017)\n\n"
        f"| Model | Test F1 |\n|---|---|\n"
        f"| Full, 34 features | **{fs['F1']:.4f}** |\n"
        f"| URL-only, 17 features | {us['F1']:.4f} |")
    st.caption(f"Popular-site list: {allowlist_source}")

# ----------------------------------------------------------------------------- header
st.title("🎣 Phishing Website Checker")
st.caption("CST 9/L – Machine Learning · Group CD · Random Forest trained on Tan's Phishing_Legitimate_full.csv")

st.warning(
    "**School project, not a security tool.** The model learned from websites collected in 2015–2017. "
    "On modern websites it makes many more mistakes (see the *Limitations* tab). "
    "Never type a password into a site just because this app says it is safe.", icon="🎓")

tab_check, tab_about = st.tabs(["🔍 Check a website", "📘 How it works & limitations"])

# ----------------------------------------------------------------------------- main tab
with tab_check:
    examples = {
        "wikipedia.org": "https://en.wikipedia.org/wiki/Phishing",
        "fake PayPal (made up)": "http://paypal.com.secure-login-verify.xyz/account/signin.php?id=8812",
        "free host (made up)": "https://mybank-online-verify.wixsite.com/login",
    }
    if "url" not in st.session_state:
        st.session_state.url = ""
    cols = st.columns(len(examples) + 1)
    cols[0].markdown("**Try an example:**")
    for col, (label, ex) in zip(cols[1:], examples.items()):
        if col.button(label, width="stretch"):
            st.session_state.url = ex

    with st.form("check"):
        url = st.text_input("Website address (URL)", key="url", placeholder="e.g. https://www.example.com/login")
        submitted = st.form_submit_button("Check this website", type="primary")

    if submitted and url.strip():
        url = url.strip()

        # 1) download the page
        page = {"ok": False, "html": None, "final_url": normalize_url(url), "error": "Download turned off in the sidebar."}
        if fetch_html:
            with st.spinner("Downloading the page (HTML only, no scripts are run)..."):
                page = fetch_page(url)

        # 2) features - ONE shared function
        feats, info = extract_features(url, page["html"], page["final_url"])

        # 3) model
        if page["ok"]:
            mode = "full"
            X = pd.DataFrame([feats])[SELECTED_FEATURES]
            prob = models["full"].predict_proba(X)[0, 1]
        else:
            mode = "url"
            X = pd.DataFrame([feats])[URL_FEATURES]
            prob = models["url_only"].predict_proba(X)[0, 1]

        # 4) rules
        result = decide(url, prob, allowlist, low, high, final_url=page["final_url"] if page["ok"] else None)
        verdict = result["verdict"]

        # ---------------- show the result
        st.markdown(
            f"<div style='padding:18px 22px;border-radius:12px;background:{COLORS[verdict]};color:white'>"
            f"<div style='font-size:30px;font-weight:700'>{ICONS[verdict]} {verdict}</div>"
            f"<div style='font-size:15px;opacity:.95'>{result['site'] or url}</div></div>",
            unsafe_allow_html=True)
        st.write("")

        c1, c2, c3 = st.columns(3)
        c1.metric("Model's phishing probability", f"{prob:.0%}")
        c2.metric("Model's own verdict", result["model_verdict"])
        c3.metric("Model used", "Full (34)" if mode == "full" else "URL-only (17)")

        if mode == "full":
            st.success(f"The page was downloaded ({info['links']} links, {info['resources']} resources, "
                       f"{info['forms']} forms), so the **full 34-feature model** was used.", icon="🌐")
        else:
            st.error(
                f"**The page could not be downloaded:** {page['error']}  \n"
                "So only the **17 URL features** were used (URL-only model). This is much less reliable: "
                "on the 2024 PhiUSIIL test the URL-only model reached F1 0.457 and missed about 2 of 3 phishing URLs.",
                icon="📉")

        if verdict != result["model_verdict"]:
            st.info(f"The rules changed the verdict from **{result['model_verdict']}** (model) to **{verdict}**. "
                    "See the reasons below.", icon="⚖️")

        # Rules that fired
        st.subheader("Rules checked")
        if result["rules"]:
            st.table(pd.DataFrame(result["rules"], columns=["Rule", "Effect", "Why"]))
        else:
            st.write("No rule applied. The verdict comes from the model alone.")

        # Feature table
        st.subheader("Features the model saw")
        used = SELECTED_FEATURES if mode == "full" else URL_FEATURES
        rows = []
        for f in used:
            rows.append({
                "Feature": f,
                "Meaning": FEATURE_DESCRIPTIONS[f] + (" ⚠️ approx." if f in APPROXIMATE_FEATURES else ""),
                "This site": round(feats[f], 3),
                "Avg. legitimate (training)": round(typical_legit[f], 3),
                "Avg. phishing (training)": round(typical_phish[f], 3),
                "Importance in model": round(importance[f], 3),
            })
        table = pd.DataFrame(rows).sort_values("Importance in model", ascending=False)
        st.dataframe(table, hide_index=True, width="stretch")
        st.caption("⚠️ approx. = Tan never published the exact rule for this feature, so our extractor uses our best "
                   "reading of the definition. Importance = how much the full model relies on the feature overall.")
        if page["ok"] and page["final_url"].rstrip("/") != normalize_url(url).rstrip("/"):
            st.caption(f"Page downloaded from: {page['final_url']}")

# ----------------------------------------------------------------------------- about tab
with tab_about:
    st.header("How the app decides")
    st.markdown(f"""
1. **Download the page** with Python `requests`. Only the HTML text is read: no JavaScript runs and nothing is clicked.
2. **Extract features** with one shared function, `extract_features()` in `features.py`:
   - 17 + 4 features come from the **URL text** (dots, dashes, lengths, IP address, HTTPS, words like *login* …).
   - 13 features come from the **HTML** (share of external links, forms, favicon, iframes, title …).
3. **Random Forest** (configuration A, 200 trees) gives the probability that the page is phishing.
   - Page downloaded → **full model** with all 34 features (test F1 **{fs['F1']:.4f}**).
   - Page not downloaded → **URL-only model** with 17 features (test F1 {us['F1']:.4f}), trained on the same rows.
4. **Zones:** below {low:.2f} = *{SAFE}*, {low:.2f}–{high:.2f} = *{SUSPICIOUS}*, above {high:.2f} = *{PHISHING}*.
5. **Rules** (in `rules.py`) can change the model's verdict:

| Rule | Effect |
|---|---|
| Page on a free hosting / file-sharing / form / short-link service ({len(FREE_HOSTS)} hosts, e.g. wixsite.com, repl.co, github.io, docs.google.com) | at least *{SUSPICIOUS}* |
| Hostname is an IP address, contains punycode (`xn--`), or the URL contains `@` | at least *{SUSPICIOUS}* |
| Site is in the **Tranco** list of the most popular websites (and not a free host) | *{SAFE}* |
| A popular site redirects to an unknown site | at least *{SUSPICIOUS}* |

The model is trained when the app starts, directly from `Phishing_Legitimate_full.csv`, with the same cleaning,
split and settings as the notebook. Run `python model.py` to check it still gives test F1 0.9853.
""")

    st.header("Limitations (please read)")
    st.markdown(f"""
- **Old training data.** Tan's dataset was collected in **2015–2017**. Phishing has changed since then:
  most phishing sites now use HTTPS, free website builders, and look-alike pages built with JavaScript.
- **Measured drop on modern URLs.** In notebook Section 16 we tested the URL-only model on **235,370 URLs from
  PhiUSIIL (2024)**: F1 fell from **0.897** (internal test) to **0.457**. The full 34-feature model could not be
  tested on real websites because the dataset has no URLs or HTML.
- **HTTPS bias.** In the training data 99% of *all* pages (phishing and legitimate) used plain HTTP, and the few
  HTTPS pages were mostly phishing. So the model has learned nothing useful from HTTPS, and it can even push an
  HTTPS URL slightly towards phishing.
- **Our feature extractor is not Tan's.** Tan crawled pages with a real browser (Selenium) and never published the
  code. We download the HTML without running JavaScript, and {len(APPROXIMATE_FEATURES)} features are our best reading
  of the written definitions (marked *approx.* in the results):
""")
    st.table(pd.DataFrame(list(APPROXIMATE_FEATURES.items()), columns=["Feature", "How we compute it"]))
    st.markdown("""
- **The rules are simple.** A popular site can still host a phishing page (e.g. a shared document), and a brand-new
  legitimate site will not be on the popular list.
- **Downloading a phishing page.** The app downloads the page's HTML from your computer. It does not run the page's
  scripts, but use it with care and do not open suspicious links in your browser.
- **No retraining.** The app always uses the notebook's model. Fixing the problems above would need new, recent
  training data with the same features.
""")
