"""
model.py - trains the Random Forest exactly like the CabDom notebook.

Why train here instead of loading a saved .pkl file?
  * Training takes only a few seconds on 7,664 rows.
  * A .pkl file saved with one scikit-learn version often breaks on another
    version. Training from the CSV always works and is easy to check.

Steps (same as notebook Sections 3, 5 and 7):
  1. Load Phishing_Legitimate_full.csv  (CLASS_LABEL: 1 = phishing, 0 = legitimate)
  2. Remove the 419 duplicate pages and drop the `id` column
  3. 80/20 stratified split with random_state = 42
  4. Keep the 34 selected features
  5. Random Forest configuration A: 200 trees, scikit-learn defaults, random_state = 42
"""
import os

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split

RANDOM_STATE = 42
TARGET = "CLASS_LABEL"
DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Phishing_Legitimate_full.csv")

# The 34 features chosen in notebook Section 5.5 (same order as the notebook).
SELECTED_FEATURES = [
    "NumDots", "SubdomainLevel", "PathLevel", "NumDash", "NumDashInHostname", "TildeSymbol",
    "NumUnderscore", "NumPercent", "NumAmpersand", "NumNumericChars", "NoHttps", "RandomString",
    "IpAddress", "DomainInSubdomains", "DomainInPaths", "HostnameLength", "PathLength", "QueryLength",
    "NumSensitiveWords", "EmbeddedBrandName", "PctExtHyperlinks", "PctExtResourceUrls", "ExtFavicon",
    "InsecureForms", "RelativeFormAction", "ExtFormAction", "PctNullSelfRedirectHyperlinks",
    "FrequentDomainNameMismatch", "SubmitInfoToEmail", "IframeOrFrame", "MissingTitle",
    "SubdomainLevelRT", "AbnormalExtFormActionR", "ExtMetaScriptLinkRT",
]

# The 17 features that come from the URL text alone (notebook Section 16.3).
# Used by the URL-only fallback model when the web page cannot be downloaded.
URL_FEATURES = [
    "NumDots", "SubdomainLevel", "PathLevel", "NumDash", "NumDashInHostname", "TildeSymbol",
    "NumUnderscore", "NumPercent", "NumAmpersand", "NumNumericChars", "NoHttps", "IpAddress",
    "HostnameLength", "PathLength", "QueryLength", "NumSensitiveWords", "SubdomainLevelRT",
]

BASELINE_PARAMS = dict(n_estimators=200, max_depth=None, min_samples_leaf=1, max_features="sqrt")


def _scores(model, X, y):
    p = model.predict(X)
    return {"Accuracy": accuracy_score(y, p), "Precision": precision_score(y, p),
            "Recall": recall_score(y, p), "F1": f1_score(y, p)}


def build_models(data_file=DATA_FILE):
    """Train the full 34-feature model and the 17-feature URL-only model.

    Returns a dict with both models, their test scores and the training data
    (the training data is used to show 'typical values' in the app).
    """
    df_raw = pd.read_csv(data_file)
    duplicate = df_raw.drop(columns="id").duplicated(keep="first")
    df = df_raw.loc[~duplicate].reset_index(drop=True).drop(columns="id")
    df[TARGET] = df[TARGET].astype(int)

    X = df.drop(columns=[TARGET])
    y = df[TARGET]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, stratify=y, random_state=RANDOM_STATE)

    full = RandomForestClassifier(random_state=RANDOM_STATE, n_jobs=-1, **BASELINE_PARAMS)
    full.fit(X_train[SELECTED_FEATURES], y_train)

    url_only = RandomForestClassifier(random_state=RANDOM_STATE, n_jobs=-1, **BASELINE_PARAMS)
    url_only.fit(X_train[URL_FEATURES], y_train)

    return {
        "full": full,
        "url_only": url_only,
        "full_scores": _scores(full, X_test[SELECTED_FEATURES], y_test),
        "url_scores": _scores(url_only, X_test[URL_FEATURES], y_test),
        "X_train": X_train[SELECTED_FEATURES],
        "y_train": y_train,
        "n_rows": len(df),
    }


if __name__ == "__main__":
    # Run `python model.py` to check that the app's model matches the notebook.
    m = build_models()
    print("Rows after cleaning:", m["n_rows"])
    print("Full model (34 features), test set:", {k: round(v, 4) for k, v in m["full_scores"].items()})
    print("URL-only model (17 features), test set:", {k: round(v, 4) for k, v in m["url_scores"].items()})
    print("Notebook says test F1 = 0.9853 ->", "MATCH" if round(m["full_scores"]["F1"], 4) == 0.9853 else "DIFFERENT")
