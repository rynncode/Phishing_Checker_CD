# Phishing Website Checker (Group CD, CST 9/L)

A Streamlit app for our Random Forest phishing model (configuration A, 34 features,
test F1 0.9853), trained on Tan's `Phishing_Legitimate_full.csv`.

## Run it

```bash
pip install -r requirements.txt
python model.py          # optional: checks the model still gives test F1 0.9853
streamlit run app.py
```

The browser opens at http://localhost:8501. The first start takes a few seconds
because the model is trained from the CSV (no .pkl file, so it works with any
scikit-learn version). On the first start the app also downloads the Tranco list
of popular websites into `data/tranco_top.csv`; if that fails it uses a small
built-in list.

## Files

| File | What it does |
|---|---|
| `app.py` | The web page (Streamlit) |
| `style.py` | Look of the page only: colors, fonts and the pixel-art creatures (no detection logic) |
| `.streamlit/config.toml` | Streamlit theme: dark burgundy/orange colors, Syne and Azeret Mono fonts |
| `model.py` | Trains the Random Forest exactly like the notebook (cleaning, 80/20 split, 34 features, random_state 42) |
| `features.py` | `extract_features()` – ONE function that turns a URL + its HTML into the dataset's features; `fetch_page()` downloads the HTML |
| `rules.py` | The rule layer: popular-site allowlist, free-host flag, IP / punycode / `@` checks, suspicious middle zone |
| `Phishing_Legitimate_full.csv` | Training data (Tan, Mendeley Data, CC BY 4.0) |

## How a URL is checked

1. Download the HTML (no JavaScript is run).
2. `extract_features()` computes the features.
3. Page downloaded → full 34-feature model. Not downloaded → URL-only 17-feature model, shown clearly in red.
4. Probability < 0.35 = Likely safe, 0.35–0.65 = Suspicious, > 0.65 = Likely phishing (adjustable in the sidebar).
5. The rules in `rules.py` can raise or lower the verdict, and every rule that fired is shown.

## Limitations

- Training data is from 2015–2017. On 235,370 modern URLs (PhiUSIIL 2024) the URL-only model fell from F1 0.897 to 0.457 (notebook Section 16).
- 99% of training pages used plain HTTP, so HTTPS tells the model nothing useful (and leans slightly towards phishing).
- Tan's extraction code was never published. Six features are our best reading of the definitions (marked "approx." in the app).
- Tan used a real browser (Selenium); we read the HTML without JavaScript, so some modern pages look emptier than they are.
- It is a school project, not a security product.
