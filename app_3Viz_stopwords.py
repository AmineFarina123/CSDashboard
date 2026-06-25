import dash
from dash import dcc, html
import dash_bootstrap_components as dbc
import pandas as pd
import plotly.express as px
import requests
from collections import Counter
import re

# ── YOUR NYT API KEY ──────────────────────────────────────────────────────────
NYT_API_KEY = "n1EAe5YrWa3SMUNEJcQAiTRgD4H4uG86LtnGD6GtfLyDbUrs"
# ─────────────────────────────────────────────────────────────────────────────

# Words to ignore in the "most common title words" chart
STOPWORDS = {
    "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "is", "it", "its", "as", "be", "was",
    "are", "were", "that", "this", "has", "have", "had", "not", "new",
    "what", "how", "who", "why", "when", "your", "you", "will", "can",
    "his", "her", "their", "our", "us", "we", "he", "she", "they", "i",
    "if", "after", "about", "over", "into", "more", "up", "out", "all",
    "do", "did", "than", "so", "no", "my", "am", "than", "which", "been"
}


def fetch_nyt_articles(query="technology", pages=3):
    """Pull articles from the NYT Article Search API and return a DataFrame."""
    articles = []
    for page in range(pages):
        url = "https://api.nytimes.com/svc/search/v2/articlesearch.json"
        params = {
            "q": query,
            "api-key": NYT_API_KEY,
            "page": page,
            "sort": "newest",
        }
        response = requests.get(url, params=params)
        if response.status_code != 200:
            print(f"Error on page {page}: {response.status_code}")
            break
        data = response.json()
        docs = data.get("response", {}).get("docs", [])
        for doc in docs:
            articles.append({
                "headline": doc.get("headline", {}).get("main", ""),
                "section": doc.get("section_name", "Unknown") or "Unknown",
                "pub_date": doc.get("pub_date", "")[:10],   # keep YYYY-MM-DD
            })
    return pd.DataFrame(articles)


# ── Fetch data once at startup ────────────────────────────────────────────────
df = fetch_nyt_articles(query="AI gaming", pages=3)

# Guard: if the API key is wrong or the fetch failed, use empty data
if df.empty:
    df = pd.DataFrame(columns=["headline", "section", "pub_date"])

# ── Graph 1: Articles over time ───────────────────────────────────────────────
articles_per_day = (
    df.groupby("pub_date").size().reset_index(name="count").sort_values("pub_date")
)
fig_time = px.line(
    articles_per_day,
    x="pub_date",
    y="count",
    title="NYT Articles Over Time",
    labels={"pub_date": "Date", "count": "Number of Articles"},
    markers=True,
)
fig_time.update_layout(plot_bgcolor="white", paper_bgcolor="white")

# ── Graph 2: Articles by section ─────────────────────────────────────────────
section_counts = df["section"].value_counts().reset_index()
section_counts.columns = ["section", "count"]
fig_section = px.bar(
    section_counts,
    x="section",
    y="count",
    title="NYT Articles by Section",
    labels={"section": "Section", "count": "Number of Articles"},
    color="section",
    color_discrete_sequence=px.colors.qualitative.Pastel,
)
fig_section.update_layout(
    plot_bgcolor="white", paper_bgcolor="white", showlegend=False
)

# ── Graph 3: Most common title words (stopwords removed) ─────────────────────
all_words = []
for headline in df["headline"]:
    words = re.findall(r"[a-zA-Z]+", headline.lower())
    all_words.extend([w for w in words if w not in STOPWORDS])

word_freq = Counter(all_words).most_common(20)
word_df = pd.DataFrame(word_freq, columns=["word", "count"])

fig_words = px.bar(
    word_df,
    x="count",
    y="word",
    orientation="h",
    title="Most Common Words in NYT Headlines (stopwords removed)",
    labels={"word": "Word", "count": "Frequency"},
    color="count",
    color_continuous_scale="Blues",
)
fig_words.update_layout(
    plot_bgcolor="white",
    paper_bgcolor="white",
    yaxis={"categoryorder": "total ascending"},
)

# ── Build the Dash app ────────────────────────────────────────────────────────
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])
server = app.server  # needed for Render/gunicorn deployment

app.layout = dbc.Container(
    [
        dbc.Row(
            dbc.Col(
                html.H1(
                    "NYT Dashboard: AI in Gaming",
                    className="text-center my-4",
                    style={"color": "#333"},
                )
            )
        ),
        dbc.Row(
            dbc.Col(dcc.Graph(id="graph-time", figure=fig_time), width=12),
            className="mb-4",
        ),
        dbc.Row(
            [
                dbc.Col(dcc.Graph(id="graph-section", figure=fig_section), width=6),
                dbc.Col(dcc.Graph(id="graph-words", figure=fig_words), width=6),
            ],
            className="mb-4",
        ),
    ],
    fluid=True,
)

if __name__ == "__main__":
    app.run(debug=True)
