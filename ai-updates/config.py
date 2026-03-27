import os
from pathlib import Path

# --- Shared settings ---

RATE_LIMITS = {
    "default_delay": 2.0,
    "backoff_base": 2.0,
    "max_retries": 3,
    "max_backoff": 30.0,
    "source_disable_threshold": 5,
    "source_reenable_hours": 24,
}

VAULT_PATH = Path(os.path.expanduser(
    "~/Library/Mobile Documents/iCloud~md~obsidian/Documents/obsidian"
))
NEWS_ROOT = "AutoUpdated News"
OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_MODEL = "gemma3:12b"
STATE_DIR = Path(os.path.expanduser("~/.local/state/ai-updates"))
SHORTCUTS_DIR = Path(os.path.expanduser(
    "~/Library/Mobile Documents/com~apple~CloudDocs/Shortcuts/AI-Updates"
))
LOG_FILE = Path(os.path.expanduser("~/Library/Logs/ai-updates.log"))
LOOKBACK_HOURS = 24
MAX_SNIPPET_LENGTH = 500

# --- Profiles ---

PROFILES = {
    "ai": {
        "name": "AI Updates",
        "subfolder": "AI Updates",
        "keywords": [
            "ai", "artificial intelligence", "llm", "gpt", "claude", "gemini",
            "machine learning", "deep learning", "neural", "openai", "anthropic",
            "google deepmind", "meta ai", "diffusion", "transformer", "chatbot",
            "copilot", "generative", "foundation model", "agi",
        ],
        "sources": [
            # --- AI-focused news ---
            {
                "name": "techcrunch",
                "type": "rss",
                "url": "https://techcrunch.com/category/artificial-intelligence/feed/",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            {
                "name": "theverge",
                "type": "rss",
                "url": "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            {
                "name": "venturebeat",
                "type": "rss",
                "url": "https://venturebeat.com/category/ai/feed/",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            {
                "name": "mit_tech_review",
                "type": "rss",
                "url": "https://www.technologyreview.com/topic/artificial-intelligence/feed",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            {
                "name": "marktechpost",
                "type": "rss",
                "url": "https://www.marktechpost.com/feed/",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            # --- AI research lab blogs ---
            {
                "name": "openai_blog",
                "type": "rss",
                "url": "https://openai.com/blog/rss.xml",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            {
                "name": "google_ai_blog",
                "type": "rss",
                "url": "https://blog.google/technology/ai/rss/",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            {
                "name": "deepmind",
                "type": "rss",
                "url": "https://deepmind.google/blog/rss.xml",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            {
                "name": "huggingface",
                "type": "rss",
                "url": "https://huggingface.co/blog/feed.xml",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            {
                "name": "ms_research",
                "type": "rss",
                "url": "https://www.microsoft.com/en-us/research/feed/",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            # --- arXiv AI/ML papers ---
            {
                "name": "arxiv_cs_ai",
                "type": "rss",
                "url": "https://arxiv.org/rss/cs.AI",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            # --- Community ---
            {
                "name": "hackernews",
                "type": "hackernews",
                "url": "https://hacker-news.firebaseio.com/v0/topstories.json",
                "request_delay": 1.0,
                "max_retries": 3,
                "max_stories": 50,
                "fallback_url": "https://hnrss.org/newest?q=AI+ML+LLM+GPT+Claude+deep+learning",
            },
            {
                "name": "reddit_artificial",
                "type": "opencli",
                "command": ["reddit", "subreddit", "artificial", "--sort", "top", "--time", "day", "--limit", "25"],
                "request_delay": 3.0,
            },
            {
                "name": "reddit_ml",
                "type": "opencli",
                "command": ["reddit", "subreddit", "MachineLearning", "--sort", "top", "--time", "day", "--limit", "25"],
                "request_delay": 3.0,
            },
            {
                "name": "reddit_localllama",
                "type": "opencli",
                "command": ["reddit", "subreddit", "LocalLLaMA", "--sort", "top", "--time", "day", "--limit", "25"],
                "request_delay": 3.0,
            },
            # --- opencli sources ---
            {
                "name": "huggingface_papers",
                "type": "opencli",
                "command": ["hf", "top", "--limit", "15"],
                "request_delay": 3.0,
            },
            {
                "name": "arxiv_opencli",
                "type": "opencli",
                "command": ["arxiv", "search", "artificial intelligence", "--limit", "10"],
                "request_delay": 3.0,
            },
            {
                "name": "lobsters_ai",
                "type": "opencli",
                "command": ["lobsters", "tag", "ai", "--limit", "15"],
                "request_delay": 3.0,
            },
            {
                "name": "google_news_ai",
                "type": "opencli",
                "command": ["google", "news", "artificial intelligence", "--limit", "10"],
                "request_delay": 3.0,
            },
            {
                "name": "bloomberg_tech",
                "type": "opencli",
                "command": ["bloomberg", "tech", "--limit", "10"],
                "request_delay": 3.0,
            },
        ],
        "summarizer_prompt": """You are an AI news curator. Select the top 5 most significant AI stories from the numbered candidates below.
Prioritize: product launches, breakthroughs, funding, policy changes, widely-discussed developments.

RULES:
- ONLY select stories from the provided candidates. Do NOT invent stories.
- The "title" MUST be copied exactly from a candidate. Do not rephrase or invent titles.
- The "summary" should be 3-5 lines covering what happened, why it matters, and key details.

Output ONLY valid JSON: {"stories": [{"title": "...", "summary": "..."}, ...]}""",
    },
    "aisec": {
        "name": "AI Security Updates",
        "subfolder": "AI Security Updates",
        "keywords": [
            "ai security", "llm security", "prompt injection", "jailbreak",
            "adversarial", "ai safety", "red team", "ai vulnerability",
            "model poisoning", "data poisoning", "ai attack", "ai threat",
            "deepfake", "ai fraud", "ai malware", "ai exploit",
            "machine learning security", "model extraction", "membership inference",
            "ai governance", "ai compliance", "ai risk", "ai audit",
            "responsible ai", "ai alignment", "guardrails", "content filter",
            "ai policy", "ai regulation", "owasp llm", "ai supply chain",
            "rag security", "agent security", "mcp security",
        ],
        "sources": [
            # --- AI security-specific sources ---
            {
                "name": "embracethered",
                "type": "rss",
                "url": "https://embracethered.com/blog/index.xml",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            {
                "name": "simonwillison",
                "type": "rss",
                "url": "https://simonwillison.net/atom/everything/",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            {
                "name": "trailofbits",
                "type": "rss",
                "url": "https://blog.trailofbits.com/feed/",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            {
                "name": "protectai",
                "type": "rss",
                "url": "https://protectai.com/blog/rss.xml",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            {
                "name": "lilianweng",
                "type": "rss",
                "url": "https://lilianweng.github.io/index.xml",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            {
                "name": "nist_cyber",
                "type": "rss",
                "url": "https://www.nist.gov/blogs/cybersecurity-insights/rss.xml",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            # --- General security (keyword-filtered for AI content) ---
            {
                "name": "schneier",
                "type": "rss",
                "url": "https://www.schneier.com/feed/atom/",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            {
                "name": "darkreading",
                "type": "rss",
                "url": "https://www.darkreading.com/rss.xml",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            # --- arXiv AI security papers (capped to avoid dominating candidates) ---
            {
                "name": "arxiv_cs_cr",
                "type": "rss",
                "url": "https://arxiv.org/rss/cs.CR",
                "request_delay": 2.0,
                "max_retries": 3,
                "max_articles": 3,
            },
            # --- HN with AI security focus ---
            {
                "name": "hackernews",
                "type": "hackernews",
                "url": "https://hacker-news.firebaseio.com/v0/topstories.json",
                "request_delay": 1.0,
                "max_retries": 3,
                "max_stories": 50,
                "fallback_url": "https://hnrss.org/newest?q=AI+security+OR+prompt+injection+OR+LLM+vulnerability",
            },
            {
                "name": "reddit_aisafety",
                "type": "opencli",
                "command": ["reddit", "subreddit", "aisafety", "--sort", "top", "--time", "day", "--limit", "25"],
                "request_delay": 3.0,
            },
            # --- opencli sources ---
            {
                "name": "lobsters_security",
                "type": "opencli",
                "command": ["lobsters", "tag", "security", "--limit", "15"],
                "request_delay": 3.0,
            },
            {
                "name": "arxiv_aisec",
                "type": "opencli",
                "command": ["arxiv", "search", "AI security", "--limit", "10"],
                "request_delay": 3.0,
            },
            {
                "name": "google_news_aisec",
                "type": "opencli",
                "command": ["google", "news", "AI security", "--limit", "10"],
                "request_delay": 3.0,
            },
        ],
        "summarizer_prompt": """You are an AI security news curator. Select the top 5 most significant AI security stories from the numbered candidates below.
Prioritize: AI/LLM vulnerabilities, prompt injection attacks, model security research, AI safety incidents, deepfake threats, AI governance/regulation updates, and adversarial ML research.
ONLY select stories specifically about AI/ML security — skip generic cybersecurity stories.

RULES:
- ONLY select stories from the provided candidates. Do NOT invent stories.
- The "title" MUST be copied exactly from a candidate. Do not rephrase or invent titles.
- The "summary" should be 3-5 lines covering the security implications, what happened, and key details.

Output ONLY valid JSON: {"stories": [{"title": "...", "summary": "..."}, ...]}""",
    },
    "stocks": {
        "name": "Stock Market",
        "subfolder": "Stock Market",
        "keywords": [
            "stock", "stocks", "stock market", "s&p 500", "s&p", "nasdaq", "dow jones",
            "nyse", "wall street", "trading", "earnings", "ipo", "bull market",
            "bear market", "rally", "market crash", "fed", "federal reserve",
            "interest rate", "equity", "equities", "shares", "dividend",
            "market cap", "index fund", "etf", "hedge fund", "short selling",
            "options", "futures", "securities", "broker", "ticker",
        ],
        "sources": [
            # --- Financial news ---
            {
                "name": "cnbc_markets",
                "type": "rss",
                "url": "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=20910258",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            {
                "name": "marketwatch",
                "type": "rss",
                "url": "https://feeds.marketwatch.com/marketwatch/topstories/",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            {
                "name": "wsj_markets",
                "type": "rss",
                "url": "https://feeds.a.dj.com/rss/RSSMarketsMain.xml",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            {
                "name": "reuters_markets",
                "type": "rss",
                "url": "https://www.reutersagency.com/feed/?best-topics=business-finance",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            {
                "name": "seekingalpha",
                "type": "rss",
                "url": "https://seekingalpha.com/market_currents.xml",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            {
                "name": "yahoo_finance",
                "type": "rss",
                "url": "https://finance.yahoo.com/news/rssindex",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            # --- Community ---
            {
                "name": "reddit_stocks",
                "type": "opencli",
                "command": ["reddit", "subreddit", "stocks", "--sort", "top", "--time", "day", "--limit", "25"],
                "request_delay": 3.0,
            },
            {
                "name": "reddit_wallstreetbets",
                "type": "opencli",
                "command": ["reddit", "subreddit", "wallstreetbets", "--sort", "top", "--time", "day", "--limit", "25"],
                "request_delay": 3.0,
            },
            # --- opencli sources ---
            {
                "name": "bloomberg_markets",
                "type": "opencli",
                "command": ["bloomberg", "markets", "--limit", "10"],
                "request_delay": 3.0,
            },
            {
                "name": "google_trends_stocks",
                "type": "opencli",
                "command": ["google", "trends"],
                "request_delay": 3.0,
            },
            {
                "name": "reuters_stocks",
                "type": "opencli",
                "command": ["reuters", "search", "stock market", "--limit", "10"],
                "request_delay": 3.0,
            },
        ],
        "summarizer_prompt": """You are a stock market news curator. Select the top 5 most significant stock market stories from the numbered candidates below.
Prioritize: major market moves, Fed/central bank decisions, notable earnings reports, IPOs, M&A deals, and macroeconomic data releases that move markets.

RULES:
- ONLY select stories from the provided candidates. Do NOT invent stories.
- The "title" MUST be copied exactly from a candidate. Do not rephrase or invent titles.
- The "summary" should be 3-5 lines covering what happened, market impact, and key details.

Output ONLY valid JSON: {"stories": [{"title": "...", "summary": "..."}, ...]}""",
    },
    "finance": {
        "name": "Finance and Investment",
        "subfolder": "Finance and Investment",
        "keywords": [
            "investment", "investing", "portfolio", "bond", "bonds", "treasury",
            "mutual fund", "etf", "retirement", "401k", "ira", "pension",
            "wealth management", "asset allocation", "inflation", "gdp",
            "fiscal policy", "monetary policy", "cryptocurrency", "bitcoin",
            "ethereum", "crypto", "real estate", "reit", "venture capital",
            "private equity", "fintech", "banking", "credit", "debt",
            "personal finance", "savings", "budget", "tax", "economy",
            "recession", "yield", "valuation", "commodities", "gold",
        ],
        "sources": [
            # --- Finance & investment publications ---
            {
                "name": "ft",
                "type": "rss",
                "url": "https://www.ft.com/rss/home",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            {
                "name": "economist",
                "type": "rss",
                "url": "https://www.economist.com/finance-and-economics/rss.xml",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            {
                "name": "bloomberg",
                "type": "rss",
                "url": "https://feeds.bloomberg.com/markets/news.rss",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            {
                "name": "cnbc_finance",
                "type": "rss",
                "url": "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=10000664",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            {
                "name": "investopedia",
                "type": "rss",
                "url": "https://www.investopedia.com/feedbuilder/feed/getfeed?feedName=rss_headline",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            {
                "name": "morningstar",
                "type": "rss",
                "url": "https://www.morningstar.com/feeds/rss",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            {
                "name": "kiplinger",
                "type": "rss",
                "url": "https://www.kiplinger.com/feed/all",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            # --- Community ---
            {
                "name": "hackernews",
                "type": "hackernews",
                "url": "https://hacker-news.firebaseio.com/v0/topstories.json",
                "request_delay": 1.0,
                "max_retries": 3,
                "max_stories": 50,
                "fallback_url": "https://hnrss.org/newest?q=finance+investing+economy+cryptocurrency+markets",
            },
            {
                "name": "reddit_personalfinance",
                "type": "opencli",
                "command": ["reddit", "subreddit", "personalfinance", "--sort", "top", "--time", "day", "--limit", "25"],
                "request_delay": 3.0,
            },
            {
                "name": "reddit_economics",
                "type": "opencli",
                "command": ["reddit", "subreddit", "economics", "--sort", "top", "--time", "day", "--limit", "25"],
                "request_delay": 3.0,
            },
            # --- opencli sources ---
            {
                "name": "bloomberg_economics",
                "type": "opencli",
                "command": ["bloomberg", "economics", "--limit", "10"],
                "request_delay": 3.0,
            },
            {
                "name": "bloomberg_markets_finance",
                "type": "opencli",
                "command": ["bloomberg", "markets", "--limit", "10"],
                "request_delay": 3.0,
            },
            {
                "name": "reuters_finance",
                "type": "opencli",
                "command": ["reuters", "search", "economy finance", "--limit", "10"],
                "request_delay": 3.0,
            },
            {
                "name": "google_news_finance",
                "type": "opencli",
                "command": ["google", "news", "finance economy", "--limit", "10"],
                "request_delay": 3.0,
            },
        ],
        "summarizer_prompt": """You are a finance and investment news curator. Select the top 5 most significant finance and investment stories from the numbered candidates below.
Prioritize: economic policy changes, central bank decisions, major investment trends, crypto developments, personal finance insights, and notable market analysis.

RULES:
- ONLY select stories from the provided candidates. Do NOT invent stories.
- The "title" MUST be copied exactly from a candidate. Do not rephrase or invent titles.
- The "summary" should be 3-5 lines covering what happened, financial impact, and key details.

Output ONLY valid JSON: {"stories": [{"title": "...", "summary": "..."}, ...]}""",
    },
    "tech": {
        "name": "Technology",
        "subfolder": "Technology",
        "keywords": [
            "technology", "software", "hardware", "cybersecurity", "cloud computing",
            "startup", "smartphone", "app", "programming", "developer",
            "silicon", "chip", "semiconductor", "quantum computing", "robotics",
            "space", "spacex", "nasa", "internet", "browser", "operating system",
            "open source", "linux", "apple", "google", "microsoft", "amazon",
            "meta", "data privacy", "encryption", "5g", "6g", "electric vehicle",
            "autonomous", "drone", "biotech", "ar", "vr", "wearable",
        ],
        "sources": [
            # --- Tech publications ---
            {
                "name": "arstechnica",
                "type": "rss",
                "url": "https://feeds.arstechnica.com/arstechnica/index",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            {
                "name": "wired",
                "type": "rss",
                "url": "https://www.wired.com/feed/rss",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            {
                "name": "theverge",
                "type": "rss",
                "url": "https://www.theverge.com/rss/index.xml",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            {
                "name": "techcrunch",
                "type": "rss",
                "url": "https://techcrunch.com/feed/",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            {
                "name": "engadget",
                "type": "rss",
                "url": "https://www.engadget.com/rss.xml",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            {
                "name": "ieee_spectrum",
                "type": "rss",
                "url": "https://spectrum.ieee.org/feeds/feed.rss",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            {
                "name": "zdnet",
                "type": "rss",
                "url": "https://www.zdnet.com/news/rss.xml",
                "request_delay": 2.0,
                "max_retries": 3,
            },
            # --- Community ---
            {
                "name": "hackernews",
                "type": "hackernews",
                "url": "https://hacker-news.firebaseio.com/v0/topstories.json",
                "request_delay": 1.0,
                "max_retries": 3,
                "max_stories": 50,
                "fallback_url": "https://hnrss.org/newest?q=technology+software+hardware+startup",
            },
            {
                "name": "reddit_technology",
                "type": "opencli",
                "command": ["reddit", "subreddit", "technology", "--sort", "top", "--time", "day", "--limit", "25"],
                "request_delay": 3.0,
            },
            {
                "name": "reddit_programming",
                "type": "opencli",
                "command": ["reddit", "subreddit", "programming", "--sort", "top", "--time", "day", "--limit", "25"],
                "request_delay": 3.0,
            },
            # --- opencli sources ---
            {
                "name": "lobsters_hot",
                "type": "opencli",
                "command": ["lobsters", "hot", "--limit", "15"],
                "request_delay": 3.0,
            },
            {
                "name": "bloomberg_tech_general",
                "type": "opencli",
                "command": ["bloomberg", "tech", "--limit", "10"],
                "request_delay": 3.0,
            },
            {
                "name": "devto_top",
                "type": "opencli",
                "command": ["devto", "top", "--limit", "10"],
                "request_delay": 3.0,
            },
            {
                "name": "google_news_tech",
                "type": "opencli",
                "command": ["google", "news", "technology", "--limit", "10"],
                "request_delay": 3.0,
            },
        ],
        "summarizer_prompt": """You are a technology news curator. Select the top 5 most significant technology stories from the numbered candidates below.
Prioritize: major product launches, security incidents, industry shifts, startup funding, open source milestones, hardware breakthroughs, and widely-discussed tech developments.

RULES:
- ONLY select stories from the provided candidates. Do NOT invent stories.
- The "title" MUST be copied exactly from a candidate. Do not rephrase or invent titles.
- The "summary" should be 3-5 lines covering what happened, why it matters, and key details.

Output ONLY valid JSON: {"stories": [{"title": "...", "summary": "..."}, ...]}""",
    },
}

# Default profile for backwards compatibility
_default_profile = PROFILES["ai"]
SOURCES = _default_profile["sources"]
AI_KEYWORDS = _default_profile["keywords"]


def get_profile(name: str) -> dict:
    if name not in PROFILES:
        raise ValueError(f"Unknown profile: {name}. Available: {list(PROFILES.keys())}")
    return PROFILES[name]
