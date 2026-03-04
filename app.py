import streamlit as st
import requests
import json
import re
from datetime import datetime, timedelta
import plotly.graph_objects as go
import plotly.express as px
from collections import defaultdict
import time

# ─── Page Config (must be first Streamlit call) ────────────────────────────────
st.set_page_config(
    page_title="MUN Sentinel",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Custom CSS: Command Center Aesthetic ──────────────────────────────────────
st.markdown("""
<style>
  /* Base & Background */
  .stApp {
    background: linear-gradient(135deg, #0a0e1a 0%, #0d1117 50%, #0a0e1a 100%);
    font-family: 'Inter', 'Segoe UI', sans-serif;
  }

  /* Sidebar */
  section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0d1b2e 0%, #0a1628 100%);
    border-right: 1px solid #1f77b4;
  }
  section[data-testid="stSidebar"] * { color: #c9d6e3 !important; }

  /* Main panels */
  .main-header {
    background: linear-gradient(90deg, #0d1b2e, #112240);
    border: 1px solid #1f77b4;
    border-radius: 15px;
    padding: 24px 32px;
    margin-bottom: 24px;
    box-shadow: 0 0 30px rgba(31,119,180,0.25);
    text-align: center;
  }
  .main-header h1 {
    color: #1f77b4;
    font-size: 2.8rem;
    font-weight: 800;
    letter-spacing: 4px;
    margin: 0;
    text-shadow: 0 0 20px rgba(31,119,180,0.7);
  }
  .main-header p {
    color: #8ba3bc;
    font-size: 0.95rem;
    margin: 6px 0 0;
    letter-spacing: 2px;
    text-transform: uppercase;
  }

  /* Metric Cards */
  div[data-testid="metric-container"] {
    background: linear-gradient(135deg, #0d1b2e, #112240);
    border: 1px solid #1f3a5f;
    border-radius: 15px;
    padding: 16px;
    box-shadow: 0 4px 20px rgba(0,0,0,0.4);
    transition: box-shadow 0.3s ease;
  }
  div[data-testid="metric-container"]:hover {
    box-shadow: 0 0 20px rgba(31,119,180,0.4);
  }
  div[data-testid="metric-container"] label {
    color: #8ba3bc !important;
    font-size: 0.75rem !important;
    text-transform: uppercase;
    letter-spacing: 1.5px;
  }
  div[data-testid="metric-container"] div[data-testid="stMetricValue"] {
    color: #e8f4fd !important;
    font-size: 2rem !important;
    font-weight: 700 !important;
  }

  /* Evidence Cards */
  .evidence-card {
    background: linear-gradient(135deg, #0d1b2e, #0f2440);
    border: 1px solid #1f3a5f;
    border-radius: 15px;
    padding: 20px 24px;
    margin-bottom: 18px;
    box-shadow: 0 4px 20px rgba(0,0,0,0.4);
    transition: all 0.3s ease;
  }
  .evidence-card:hover {
    box-shadow: 0 0 25px rgba(31,119,180,0.3);
    transform: translateY(-2px);
  }
  .evidence-card.critical {
    border-left: 4px solid #ff4b4b;
    box-shadow: 0 0 25px rgba(255,75,75,0.15);
  }
  .evidence-card.policy {
    border-left: 4px solid #ffa500;
    box-shadow: 0 0 25px rgba(255,165,0,0.1);
  }
  .evidence-card.neutral {
    border-left: 4px solid #1f77b4;
  }
  .evidence-card.compliance {
    border-left: 4px solid #2ecc71;
  }

  /* Violation Glow Alert */
  .violation-glow {
    animation: glowPulse 2s infinite;
  }
  @keyframes glowPulse {
    0%   { box-shadow: 0 0 15px rgba(255,75,75,0.4); }
    50%  { box-shadow: 0 0 40px rgba(255,75,75,0.8); }
    100% { box-shadow: 0 0 15px rgba(255,75,75,0.4); }
  }

  /* Badges */
  .badge {
    display: inline-block;
    padding: 4px 12px;
    border-radius: 20px;
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 1px;
    text-transform: uppercase;
    margin-right: 6px;
  }
  .badge-critical { background: rgba(255,75,75,0.2); color: #ff4b4b; border: 1px solid #ff4b4b; }
  .badge-policy   { background: rgba(255,165,0,0.2); color: #ffa500; border: 1px solid #ffa500; }
  .badge-neutral  { background: rgba(31,119,180,0.2); color: #1f77b4; border: 1px solid #1f77b4; }
  .badge-compliance { background: rgba(46,204,113,0.2); color: #2ecc71; border: 1px solid #2ecc71; }
  .badge-gold     { background: rgba(255,215,0,0.15); color: #ffd700; border: 1px solid #ffd700; }

  /* Card headline */
  .card-headline {
    color: #e8f4fd;
    font-size: 1.05rem;
    font-weight: 600;
    margin: 10px 0 8px;
    line-height: 1.4;
  }
  .card-meta { color: #5a7a9a; font-size: 0.78rem; margin-bottom: 12px; }

  /* Summary bullets */
  .summary-bullet { color: #8ba3bc; font-size: 0.85rem; margin: 4px 0; padding-left: 4px; }

  /* POI Box */
  .poi-box {
    background: linear-gradient(135deg, #0a1628, #0d2040);
    border: 1px solid #1f77b4;
    border-radius: 15px;
    padding: 20px 24px;
    box-shadow: 0 0 20px rgba(31,119,180,0.2);
  }
  .poi-text {
    color: #c9d6e3;
    font-size: 0.9rem;
    font-style: italic;
    line-height: 1.7;
  }

  /* Section headers */
  .section-header {
    color: #1f77b4;
    font-size: 1.1rem;
    font-weight: 700;
    letter-spacing: 2px;
    text-transform: uppercase;
    border-bottom: 1px solid #1f3a5f;
    padding-bottom: 8px;
    margin: 24px 0 16px;
  }

  /* Sidebar label */
  .sidebar-label {
    color: #5a8ab8 !important;
    font-size: 0.7rem !important;
    text-transform: uppercase;
    letter-spacing: 1.5px;
    font-weight: 600;
  }

  /* Divider */
  hr { border-color: #1f3a5f !important; }

  /* Plotly container */
  .js-plotly-plot { border-radius: 15px; }

  /* st.info / st.warning overrides */
  .stAlert { border-radius: 12px !important; }

  /* Scrollbar */
  ::-webkit-scrollbar { width: 6px; }
  ::-webkit-scrollbar-track { background: #0a0e1a; }
  ::-webkit-scrollbar-thumb { background: #1f3a5f; border-radius: 3px; }
  ::-webkit-scrollbar-thumb:hover { background: #1f77b4; }
</style>
""", unsafe_allow_html=True)

# ─── Constants ─────────────────────────────────────────────────────────────────
UN_MEMBER_STATES = [
    "Afghanistan", "Albania", "Algeria", "Andorra", "Angola", "Antigua and Barbuda",
    "Argentina", "Armenia", "Australia", "Austria", "Azerbaijan", "Bahamas", "Bahrain",
    "Bangladesh", "Barbados", "Belarus", "Belgium", "Belize", "Benin", "Bhutan",
    "Bolivia", "Bosnia and Herzegovina", "Botswana", "Brazil", "Brunei", "Bulgaria",
    "Burkina Faso", "Burundi", "Cabo Verde", "Cambodia", "Cameroon", "Canada",
    "Central African Republic", "Chad", "Chile", "China", "Colombia", "Comoros",
    "Congo", "Costa Rica", "Croatia", "Cuba", "Cyprus", "Czech Republic",
    "Democratic Republic of the Congo", "Denmark", "Djibouti", "Dominica",
    "Dominican Republic", "Ecuador", "Egypt", "El Salvador", "Equatorial Guinea",
    "Eritrea", "Estonia", "Eswatini", "Ethiopia", "Fiji", "Finland", "France",
    "Gabon", "Gambia", "Georgia", "Germany", "Ghana", "Greece", "Grenada",
    "Guatemala", "Guinea", "Guinea-Bissau", "Guyana", "Haiti", "Honduras",
    "Hungary", "Iceland", "India", "Indonesia", "Iran", "Iraq", "Ireland",
    "Israel", "Italy", "Jamaica", "Japan", "Jordan", "Kazakhstan", "Kenya",
    "Kiribati", "Kuwait", "Kyrgyzstan", "Laos", "Latvia", "Lebanon", "Lesotho",
    "Liberia", "Libya", "Liechtenstein", "Lithuania", "Luxembourg", "Madagascar",
    "Malawi", "Malaysia", "Maldives", "Mali", "Malta", "Marshall Islands",
    "Mauritania", "Mauritius", "Mexico", "Micronesia", "Moldova", "Monaco",
    "Mongolia", "Montenegro", "Morocco", "Mozambique", "Myanmar", "Namibia",
    "Nauru", "Nepal", "Netherlands", "New Zealand", "Nicaragua", "Niger",
    "Nigeria", "North Korea", "North Macedonia", "Norway", "Oman", "Pakistan",
    "Palau", "Palestine", "Panama", "Papua New Guinea", "Paraguay", "Peru",
    "Philippines", "Poland", "Portugal", "Qatar", "Romania", "Russia", "Rwanda",
    "Saint Kitts and Nevis", "Saint Lucia", "Saint Vincent and the Grenadines",
    "Samoa", "San Marino", "Sao Tome and Principe", "Saudi Arabia", "Senegal",
    "Serbia", "Seychelles", "Sierra Leone", "Singapore", "Slovakia", "Slovenia",
    "Solomon Islands", "Somalia", "South Africa", "South Korea", "South Sudan",
    "Spain", "Sri Lanka", "Sudan", "Suriname", "Sweden", "Switzerland", "Syria",
    "Tajikistan", "Tanzania", "Thailand", "Timor-Leste", "Togo", "Tonga",
    "Trinidad and Tobago", "Tunisia", "Turkey", "Turkmenistan", "Tuvalu",
    "Uganda", "Ukraine", "United Arab Emirates", "United Kingdom",
    "United States", "Uruguay", "Uzbekistan", "Vanuatu", "Venezuela",
    "Vietnam", "Yemen", "Zambia", "Zimbabwe"
]

GOLD_STANDARD_SOURCES = [
    "reuters", "associated press", "ap news", "bbc", "al jazeera", "nytimes",
    "new york times", "the guardian", "washington post", "bloomberg", "afp",
    "agence france", "france24", "dw", "deutsche welle", "the economist",
    "financial times", "npr", "abc news", "cbs news", "nbc news"
]

VIOLATION_KEYWORDS = [
    "violation", "breach", "failure", "scandal", "protest", "condemned",
    "sanction", "accused", "illegal", "unlawful", "contradict", "hypocrisy",
    "double standard", "broke", "ignored", "refused", "rejected", "war crime",
    "human rights abuse", "non-compliance", "defaulted", "banned"
]

# ─── Cached ML Models ──────────────────────────────────────────────────────────
@st.cache_resource(show_spinner=False)
def load_classifier():
    try:
        from transformers import pipeline
        clf = pipeline(
            "zero-shot-classification",
            model="facebook/bart-large-mnli",
            device=-1  # CPU
        )
        return clf, None
    except Exception as e:
        return None, str(e)

@st.cache_resource(show_spinner=False)
def load_vader():
    try:
        from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
        return SentimentIntensityAnalyzer(), None
    except Exception as e:
        return None, str(e)

# ─── Utility Functions ─────────────────────────────────────────────────────────
def build_smart_query(country: str, topic: str) -> str:
    """Expand user topic into a rich boolean query."""
    violation_terms = "violation OR breach OR failure OR scandal OR protest OR condemned OR sanction"
    return f'("{country}" AND "{topic}") AND ({violation_terms})'

def is_gold_source(source_name: str) -> bool:
    if not source_name:
        return False
    sl = source_name.lower()
    return any(gs in sl for gs in GOLD_STANDARD_SOURCES)

def classify_article(classifier, headline: str, description: str) -> dict:
    """Zero-shot classify article into MUN-relevant categories."""
    text = f"{headline}. {description or ''}"[:512]
    labels = ["Direct Violation", "Policy Inconsistency", "Neutral Discussion", "Compliance"]
    try:
        result = classifier(text, labels, multi_label=False)
        return {
            "label": result["labels"][0],
            "score": round(result["scores"][0], 3),
            "all_scores": dict(zip(result["labels"], [round(s, 3) for s in result["scores"]]))
        }
    except Exception:
        return {"label": "Neutral Discussion", "score": 0.5, "all_scores": {}}

def analyze_sentiment(vader, text: str) -> float:
    """Return compound sentiment score -1 to 1."""
    try:
        scores = vader.polarity_scores(text or "")
        return round(scores["compound"], 3)
    except Exception:
        return 0.0

def generate_executive_summary(headline: str, description: str, country: str, topic: str) -> list:
    """Generate 3 structured bullet points from article content."""
    desc = description or ""
    bullets = []

    # Bullet 1: Core finding
    if len(desc) > 60:
        first_sentence = re.split(r'(?<=[.!?])\s', desc.strip())[0]
        bullets.append(f"📌 {first_sentence[:180]}")
    else:
        bullets.append(f"📌 Report links {country} to issues surrounding {topic}.")

    # Bullet 2: Violation detection
    found = [kw for kw in VIOLATION_KEYWORDS if kw in (headline + desc).lower()]
    if found:
        bullets.append(f"⚠️ Key violation indicators detected: {', '.join(found[:3]).title()}.")
    else:
        bullets.append(f"⚠️ Article discusses {country}'s stance on {topic} without explicit condemnation.")

    # Bullet 3: MUN relevance
    bullets.append(f"🎯 MUN relevance: This evidence may be cited to challenge {country}'s position on {topic} in committee debate.")

    return bullets

def generate_poi(article: dict, country: str, topic: str) -> str:
    """Generate a formal Point of Information statement."""
    source = article.get("source_id", "an international news outlet").title()
    date_raw = article.get("pubDate", "")
    try:
        date_obj = datetime.strptime(date_raw[:10], "%Y-%m-%d")
        date_str = date_obj.strftime("%B %d, %Y")
    except Exception:
        date_str = date_raw[:10] if date_raw else "a recent date"
    
    violation = article.get("classification", {}).get("label", "reported actions")
    headline = article.get("title", "the aforementioned incident")[:120]

    return (
        f'🎙️ "Based on a report published by **{source}** on **{date_str}**, specifically regarding '
        f'"{headline}" — can the delegate of **{country}** justify why their government\'s actions '
        f'constitute a **{violation}** that directly contradicts the **{topic}** agenda they claim '
        f'to support in this committee? Furthermore, does the delegation acknowledge these findings '
        f'and what concrete remedial steps have been proposed?"'
    )

# ─── NewsData.io API ───────────────────────────────────────────────────────────
def fetch_articles(api_key: str, query: str, max_pages: int = 2) -> tuple:
    """Fetch articles across multiple pages from NewsData.io."""
    all_articles = []
    errors = []
    next_page = None
    base_url = "https://newsdata.io/api/1/news"

    for page_num in range(max_pages):
        params = {
            "apikey": api_key,
            "q": query,
            "language": "en",
            "size": 10,
        }
        if next_page:
            params["page"] = next_page

        try:
            resp = requests.get(base_url, params=params, timeout=15)
            if resp.status_code == 401:
                errors.append("❌ Invalid API key. Please check your NewsData.io credentials.")
                break
            elif resp.status_code == 422:
                errors.append("❌ Query too complex. Try simplifying the topic.")
                break
            elif resp.status_code != 200:
                errors.append(f"❌ API error {resp.status_code}: {resp.text[:200]}")
                break

            data = resp.json()
            if data.get("status") != "success":
                errors.append(f"❌ API returned: {data.get('message', 'Unknown error')}")
                break

            results = data.get("results", [])
            all_articles.extend(results)
            next_page = data.get("nextPage")

            if not next_page or not results:
                break

            time.sleep(0.5)  # Rate limiting courtesy pause

        except requests.exceptions.Timeout:
            errors.append("❌ Request timed out. NewsData.io may be slow. Try again.")
            break
        except requests.exceptions.ConnectionError:
            errors.append("❌ Connection failed. Check your internet connection.")
            break
        except Exception as e:
            errors.append(f"❌ Unexpected error: {str(e)[:200]}")
            break

    return all_articles, errors

# ─── Rendering Helpers ─────────────────────────────────────────────────────────
def badge_html(label: str) -> str:
    label_map = {
        "Direct Violation": ("badge-critical", "🚨 CRITICAL BREACH"),
        "Policy Inconsistency": ("badge-policy", "⚠️ POLICY BREACH"),
        "Neutral Discussion": ("badge-neutral", "📰 NEUTRAL"),
        "Compliance": ("badge-compliance", "✅ COMPLIANT"),
    }
    cls, text = label_map.get(label, ("badge-neutral", label.upper()))
    return f'<span class="badge {cls}">{text}</span>'

def card_class(label: str) -> str:
    return {
        "Direct Violation": "evidence-card critical violation-glow",
        "Policy Inconsistency": "evidence-card policy",
        "Neutral Discussion": "evidence-card neutral",
        "Compliance": "evidence-card compliance",
    }.get(label, "evidence-card neutral")

def render_evidence_card(article: dict, country: str, topic: str, idx: int):
    label = article.get("classification", {}).get("label", "Neutral Discussion")
    score = article.get("classification", {}).get("score", 0.5)
    sentiment = article.get("sentiment", 0.0)
    source = article.get("source_id", "Unknown Source").title()
    gold = is_gold_source(source)
    title = article.get("title", "No title available")
    link = article.get("link", "#")
    pub_date = article.get("pubDate", "")[:10]
    bullets = article.get("summary_bullets", [])
    poi = article.get("poi", "")

    sent_color = "#ff4b4b" if sentiment < -0.2 else ("#2ecc71" if sentiment > 0.2 else "#ffa500")
    sent_label = "Negative" if sentiment < -0.2 else ("Positive" if sentiment > 0.2 else "Neutral")

    gold_badge = '<span class="badge badge-gold">⭐ HIGH RELIABILITY</span>' if gold else ""

    html = f"""
    <div class="{card_class(label)}">
      <div>
        {badge_html(label)}
        {gold_badge}
        <span class="badge badge-neutral" style="background:rgba(255,255,255,0.05);color:#8ba3bc;border-color:#1f3a5f;">
          AI Confidence: {score:.0%}
        </span>
        <span style="float:right;color:{sent_color};font-size:0.75rem;font-weight:600;">
          ● TENSION: {sent_label} ({sentiment:+.2f})
        </span>
      </div>
      <div class="card-headline">
        <a href="{link}" target="_blank" style="color:#e8f4fd;text-decoration:none;">{title}</a>
      </div>
      <div class="card-meta">📡 {source} &nbsp;|&nbsp; 📅 {pub_date}</div>
      <div>
        {''.join(f'<div class="summary-bullet">{b}</div>' for b in bullets)}
      </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)

    # POI Expander
    with st.expander(f"🎙️ Generate Point of Information #{idx+1}", expanded=False):
        st.markdown(f'<div class="poi-box"><div class="poi-text">{poi}</div></div>', unsafe_allow_html=True)
        st.code(poi.replace("**", "").replace("🎙️ ", ""), language=None)

# ─── Timeline Chart ────────────────────────────────────────────────────────────
def render_timeline_chart(articles: list, country: str):
    dated = [(a.get("pubDate", "")[:10], a.get("sentiment", 0.0)) for a in articles if a.get("pubDate")]
    dated = [(d, s) for d, s in dated if re.match(r"\d{4}-\d{2}-\d{2}", d)]
    if not dated:
        st.info("Not enough dated articles to render timeline.")
        return

    dated.sort(key=lambda x: x[0])
    dates = [d for d, _ in dated]
    sentiments = [s for _, s in dated]

    # Rolling average
    window = max(1, len(sentiments) // 3)
    rolling = []
    for i in range(len(sentiments)):
        start = max(0, i - window + 1)
        rolling.append(round(sum(sentiments[start:i+1]) / (i - start + 1), 3))

    fig = go.Figure()

    # Fill areas
    fig.add_trace(go.Scatter(
        x=dates, y=sentiments, fill="tozeroy",
        fillcolor="rgba(255,75,75,0.07)",
        line=dict(color="rgba(255,75,75,0.3)", width=1, dash="dot"),
        name="Raw Sentiment", mode="lines+markers",
        marker=dict(size=8, color=sentiments, colorscale=[[0,"#ff4b4b"],[0.5,"#ffa500"],[1,"#2ecc71"]],
                    showscale=False, line=dict(color="#0d1b2e", width=2)),
        hovertemplate="<b>%{x}</b><br>Score: %{y:.3f}<extra></extra>"
    ))

    fig.add_trace(go.Scatter(
        x=dates, y=rolling,
        line=dict(color="#1f77b4", width=3),
        name="Trend (Rolling Avg)", mode="lines",
        hovertemplate="<b>%{x}</b><br>Trend: %{y:.3f}<extra></extra>"
    ))

    fig.add_hline(y=0, line_dash="dash", line_color="rgba(255,255,255,0.2)", line_width=1)
    fig.add_hrect(y0=-1, y1=-0.2, fillcolor="rgba(255,75,75,0.05)", line_width=0, annotation_text="Hostile Zone", annotation_position="top left", annotation_font_color="rgba(255,75,75,0.5)")
    fig.add_hrect(y0=0.2, y1=1, fillcolor="rgba(46,204,113,0.05)", line_width=0, annotation_text="Cooperative Zone", annotation_position="bottom left", annotation_font_color="rgba(46,204,113,0.5)")

    fig.update_layout(
        title=dict(text=f"📈 Diplomatic Tension Timeline — {country}", font=dict(color="#e8f4fd", size=16), x=0.02),
        plot_bgcolor="rgba(13,27,46,0.8)",
        paper_bgcolor="rgba(10,14,26,0)",
        font=dict(color="#8ba3bc", family="Inter"),
        xaxis=dict(title="Publication Date", gridcolor="rgba(31,58,95,0.5)", color="#5a7a9a"),
        yaxis=dict(title="Sentiment Score", range=[-1.1, 1.1], gridcolor="rgba(31,58,95,0.5)", color="#5a7a9a"),
        legend=dict(bgcolor="rgba(0,0,0,0)", bordercolor="rgba(31,58,95,0.5)", borderwidth=1),
        hovermode="x unified",
        margin=dict(l=20, r=20, t=50, b=20),
        height=380
    )
    st.plotly_chart(fig, use_container_width=True)

def render_score_donut(articles: list):
    from collections import Counter
    labels_count = Counter(a.get("classification", {}).get("label", "Neutral Discussion") for a in articles)
    labels = list(labels_count.keys())
    values = list(labels_count.values())
    color_map = {
        "Direct Violation": "#ff4b4b",
        "Policy Inconsistency": "#ffa500",
        "Neutral Discussion": "#1f77b4",
        "Compliance": "#2ecc71"
    }
    colors = [color_map.get(l, "#888") for l in labels]

    fig = go.Figure(go.Pie(
        labels=labels, values=values, hole=0.65,
        marker=dict(colors=colors, line=dict(color="#0d1b2e", width=2)),
        textinfo="label+percent", textfont=dict(color="#c9d6e3", size=11),
        hovertemplate="<b>%{label}</b><br>Count: %{value}<br>%{percent}<extra></extra>"
    ))
    fig.update_layout(
        title=dict(text="Classification Breakdown", font=dict(color="#e8f4fd", size=14), x=0.5),
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        showlegend=True,
        legend=dict(font=dict(color="#8ba3bc"), bgcolor="rgba(0,0,0,0)"),
        margin=dict(l=10, r=10, t=50, b=10),
        height=300,
        annotations=[dict(text="AI<br>Analysis", x=0.5, y=0.5, font_size=14,
                          font_color="#8ba3bc", showarrow=False)]
    )
    st.plotly_chart(fig, use_container_width=True)

# ─── Main App ──────────────────────────────────────────────────────────────────
def main():
    # Header
    st.markdown("""
    <div class="main-header">
      <h1>🛡️ MUN SENTINEL</h1>
      <p>AI-Powered Geopolitical Intelligence Platform for Model United Nations</p>
    </div>
    """, unsafe_allow_html=True)

    # ── Sidebar ──────────────────────────────────────────────────────────────
    with st.sidebar:
        st.markdown("### 🔐 API Configuration")
        api_key = st.text_input("NewsData.io API Key", type="password", placeholder="pub_xxxxxxxxxxxxxxxx")

        st.markdown("---")
        st.markdown("### 🌐 Intelligence Parameters")

        country = st.selectbox(
            "Select UN Member State",
            options=UN_MEMBER_STATES,
            index=UN_MEMBER_STATES.index("United States"),
            help="Choose the country to investigate"
        )

        topic = st.text_input(
            "Agenda Topic",
            value="Nuclear Non-Proliferation",
            placeholder="e.g. Climate Change, Human Rights...",
            help="The MUN agenda topic to analyze for violations"
        )

        st.markdown("---")
        st.markdown("### ⚙️ Analysis Settings")
        max_pages = st.slider("Pages to Fetch (depth)", 1, 3, 2, help="More pages = deeper analysis, slower speed")
        show_compliant = st.checkbox("Show Compliant Articles", value=False)

        st.markdown("---")
        st.markdown("### 🤖 AI Engine Status")

        with st.spinner("Loading AI models..."):
            classifier, clf_err = load_classifier()
            vader, vader_err = load_vader()

        if classifier:
            st.success("✅ BART-MNLI Classifier: Online")
        else:
            st.error(f"❌ Classifier: {clf_err}")
            st.info("💡 Install: `pip install transformers torch`")

        if vader:
            st.success("✅ VADER Sentiment: Online")
        else:
            st.warning(f"⚠️ VADER: {vader_err}")
            st.info("💡 Install: `pip install vaderSentiment`")

        st.markdown("---")
        run_btn = st.button("🚀 LAUNCH ANALYSIS", use_container_width=True, type="primary")

    # ── Default state ─────────────────────────────────────────────────────────
    if not run_btn:
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Articles Analyzed", "—", help="Run analysis to populate")
        with col2:
            st.metric("Violation Probability", "—", help="% of articles classified as violations")
        with col3:
            st.metric("Sentiment Trend", "—", help="Average diplomatic tension score")

        st.markdown("---")
        st.markdown("""
        <div style="text-align:center;padding:60px 20px;color:#3a5a7a;">
          <div style="font-size:4rem;margin-bottom:16px;">🛰️</div>
          <div style="font-size:1.2rem;font-weight:600;color:#5a8ab8;letter-spacing:2px;">AWAITING MISSION PARAMETERS</div>
          <div style="font-size:0.85rem;margin-top:8px;">Configure the sidebar and click LAUNCH ANALYSIS to begin intelligence gathering</div>
        </div>
        """, unsafe_allow_html=True)
        return

    # ── Validation ────────────────────────────────────────────────────────────
    if not api_key:
        st.error("🔑 Please enter your NewsData.io API key in the sidebar.")
        return
    if not topic.strip():
        st.error("📋 Please enter an agenda topic.")
        return
    if not classifier and not vader:
        st.error("🤖 AI models failed to load. Please check your installation.")
        return

    # ── Fetch Articles ────────────────────────────────────────────────────────
    query = build_smart_query(country, topic)

    with st.status(f"🌐 Gathering intelligence on **{country}** × **{topic}**...", expanded=True) as status:
        st.write(f"📡 Smart query: `{query}`")
        st.write("🔍 Fetching articles from NewsData.io...")
        articles, fetch_errors = fetch_articles(api_key, query, max_pages=max_pages)

        for err in fetch_errors:
            st.error(err)

        if not articles:
            status.update(label="❌ No articles found.", state="error")
            st.warning(f"No articles found for **{country}** on **{topic}**. Try broader terms or check your API key.")
            return

        st.write(f"✅ Retrieved {len(articles)} articles. Running AI pipeline...")

        # ── Process each article ──────────────────────────────────────────────
        processed = []
        prog = st.progress(0)
        for i, art in enumerate(articles):
            title = art.get("title", "") or ""
            desc = art.get("description", "") or ""
            combined = f"{title} {desc}"

            # Classification
            if classifier:
                cls_result = classify_article(classifier, title, desc)
            else:
                # Fallback: keyword-based
                found_viol = any(kw in combined.lower() for kw in VIOLATION_KEYWORDS)
                cls_result = {
                    "label": "Direct Violation" if found_viol else "Neutral Discussion",
                    "score": 0.6,
                    "all_scores": {}
                }

            # Sentiment
            if vader:
                sentiment = analyze_sentiment(vader, combined)
            else:
                sentiment = -0.3 if any(kw in combined.lower() for kw in VIOLATION_KEYWORDS) else 0.0

            # Summary & POI
            bullets = generate_executive_summary(title, desc, country, topic)
            art["classification"] = cls_result
            art["sentiment"] = sentiment
            art["summary_bullets"] = bullets
            art["poi"] = generate_poi(art, country, topic)

            processed.append(art)
            prog.progress((i + 1) / len(articles))

        status.update(label=f"✅ Analysis complete — {len(processed)} articles processed.", state="complete")

    # ── Compute Metrics ────────────────────────────────────────────────────────
    violations = [a for a in processed if a["classification"]["label"] in ("Direct Violation", "Policy Inconsistency")]
    violation_pct = len(violations) / len(processed) * 100 if processed else 0
    avg_sentiment = sum(a["sentiment"] for a in processed) / len(processed) if processed else 0
    trend_delta = "↑ Worsening" if avg_sentiment < -0.2 else ("↓ Improving" if avg_sentiment > 0.2 else "→ Stable")
    gold_count = sum(1 for a in processed if is_gold_source(a.get("source_id", "")))

    # ── Dashboard Metrics Row ─────────────────────────────────────────────────
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Articles Analyzed", len(processed), help="Total articles retrieved and processed")
    with col2:
        st.metric("Violation Probability", f"{violation_pct:.1f}%",
                  delta="HIGH RISK" if violation_pct > 50 else "MODERATE",
                  delta_color="inverse" if violation_pct > 50 else "normal")
    with col3:
        st.metric("Diplomatic Tension Score", f"{avg_sentiment:+.3f}", delta=trend_delta,
                  delta_color="inverse" if avg_sentiment < 0 else "normal")
    with col4:
        st.metric("High Reliability Sources", f"{gold_count}/{len(processed)}", help="Gold Standard source count")

    st.markdown("---")

    # ── Charts Row ────────────────────────────────────────────────────────────
    chart_col, donut_col = st.columns([3, 1])
    with chart_col:
        render_timeline_chart(processed, country)
    with donut_col:
        render_score_donut(processed)

    st.markdown("---")

    # ── Filter & Sort Articles ────────────────────────────────────────────────
    display_articles = processed if show_compliant else [
        a for a in processed if a["classification"]["label"] != "Compliance"
    ]

    # Sort: violations first, then by sentiment (most negative first)
    priority_order = {"Direct Violation": 0, "Policy Inconsistency": 1, "Neutral Discussion": 2, "Compliance": 3}
    display_articles.sort(key=lambda a: (
        priority_order.get(a["classification"]["label"], 2),
        a["sentiment"]
    ))

    st.markdown(f'<div class="section-header">📋 EVIDENCE INTELLIGENCE CARDS — {len(display_articles)} Results</div>', unsafe_allow_html=True)

    # Optional: top POI for most critical article
    if violations:
        top = violations[0]
        st.markdown("#### 🎯 GSL Strategist — Top Priority Point of Information")
        st.markdown(f'<div class="poi-box"><div class="poi-text">{top["poi"]}</div></div>', unsafe_allow_html=True)
        st.markdown("")

    # ── Render Cards ──────────────────────────────────────────────────────────
    for idx, article in enumerate(display_articles):
        render_evidence_card(article, country, topic, idx)

    # ── Footer ────────────────────────────────────────────────────────────────
    st.markdown("---")
    st.markdown("""
    <div style="text-align:center;padding:20px;color:#3a5a7a;font-size:0.75rem;letter-spacing:1px;">
      🛡️ MUN SENTINEL — AI-Powered Geopolitical Intelligence &nbsp;|&nbsp;
      Powered by NewsData.io · BART-MNLI · VADER &nbsp;|&nbsp;
      For educational use in Model United Nations
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()
