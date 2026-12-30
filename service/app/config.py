"""Application settings, loaded from the environment (and a local .env file).

NEW TO PYTHON? A few things you'll see in this file:
  - A `class` groups related data and functions together (like a TypeScript class).
  - `from x import y` pulls a tool `y` out of a library `x` so we can use it.
  - `name: str` is a TYPE HINT — it says "this value should be text (a string)".
    Python doesn't enforce it at runtime, but it documents intent and lets tools
    catch mistakes.
  - `@property` (see below) lets a method be read like a plain value: you write
    `settings.async_database_url`, NOT `settings.async_database_url()`.

What this file does: it reads configuration (the API key, the database URL, …)
from the environment / the `.env` file, in a typed, validated way. If a required
value like ANTHROPIC_API_KEY is missing, the app fails immediately at startup
with a clear error — instead of breaking mysteriously on the first request.
"""

from functools import lru_cache
from urllib.parse import urlsplit, urlunsplit

from pydantic_settings import BaseSettings, SettingsConfigDict


# `Settings(BaseSettings)` means: our Settings class is a kind of BaseSettings,
# and inherits its powers — chiefly, the ability to fill its fields from
# environment variables / the .env file automatically.
class Settings(BaseSettings):
    # This tells pydantic-settings WHERE to read values from: the file ".env".
    # `extra="ignore"` means "if .env has variables we didn't declare, don't error".
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Each line below is a SETTING. The name (lowercase) is matched to an
    # environment variable (UPPERCASE) automatically: anthropic_api_key <-
    # ANTHROPIC_API_KEY. These two have NO default value, so they are REQUIRED —
    # the app won't start without them.
    anthropic_api_key: str
    database_url: str  # the raw connection string Neon (or local Postgres) gives you

    # These have defaults (the `= ...` part), so they're optional. If the matching
    # environment variable isn't set, the default is used.
    model_name: str = "claude-haiku-4-5"
    max_tokens: int = 8000
    cors_origins: str = "http://localhost:3000"

    # --- Phase 2: Cloudflare Workers AI (embeddings) ------------------------
    # Empty defaults so tests and CI can import the app without them. embeddings.py
    # raises a clear error if they are missing when we need a vector.
    cloudflare_account_id: str = ""
    cloudflare_api_token: str = ""
    # The vector length both models produce. Our database column is sized to this.
    embedding_dim: int = 1024

    # --- Phase 2: which combination the LIVE analysis uses for retrieval ----
    # After you run `app.compare_retrieval`, set these to the winning combo.
    # (Defaults are a reasonable starting point until you've measured.)
    # These defaults are the combination the comparison experiment picked, so
    # anyone who clones the repo (and CI, which has no local .env) gets the same
    # retrieval behavior without extra config. A local .env can still override.
    retrieval_strategy: str = "per_entry"  # "per_entry" or "fixed_window"
    retrieval_model: str = "bge-m3"  # "bge-m3" or "qwen3"
    retrieval_top_k: int = 6  # how many knowledge entries to retrieve per analysis

    # --- Public demo --------------------------------------------------------
    # PUBLIC_DEMO=true is for the website anyone can open. It saves nothing, hides
    # the history, asks for the service token and applies the limits below.
    public_demo: bool = False
    # Shared secret between our Next.js server and this service, so nobody can
    # skip the website and call the service directly.
    service_token: str = ""
    demo_visitor_limit: int = 3  # analyses per visitor per day
    demo_daily_limit: int = 20  # analyses per day for everyone together
    demo_max_chars: int = 12_000  # shorter than the 50,000 allowed locally

    # --- Phase 3: the model that JUDGES explanation quality in the eval -----
    # Deliberately a STRONGER model than the Haiku that writes the analysis —
    # using a more capable model to grade a cheaper one is the standard pattern.
    judge_model: str = "claude-sonnet-4-6"

    # `@property` turns this method into a "computed value". You read it as
    # `settings.cors_origin_list` (no parentheses), and the code below runs to
    # produce the answer. Here it turns the comma-separated string "a,b,c" into a
    # real Python list ["a", "b", "c"].
    @property
    def cors_origin_list(self) -> list[str]:
        origins = []  # start with an empty list
        for piece in self.cors_origins.split(","):  # split on commas, loop over each piece
            cleaned = piece.strip()  # .strip() removes spaces around the text
            if cleaned != "":  # ignore empty pieces (e.g. from a trailing comma)
                origins.append(cleaned)  # add it to our list
        return origins

    # --- Database URL handling --------------------------------------------
    #
    # Why TWO urls from ONE setting?
    #   * The app runs ASYNC and uses the `asyncpg` driver  -> postgresql+asyncpg://...
    #   * Alembic (migrations) runs SYNC and uses `psycopg` -> postgresql+psycopg://...
    # You paste ONE connection string into DATABASE_URL, and the two properties
    # below rewrite it for each driver. `urlsplit` breaks a URL into its parts
    # (scheme, host, path, query, fragment); `urlunsplit` builds a URL back up
    # from those parts. We swap the scheme and tweak the query as needed.

    @property
    def async_database_url(self) -> str:
        parts = urlsplit(self.database_url)
        # asyncpg does NOT understand the "?sslmode=require" part, so we drop the
        # query (the "" in the 4th slot) and handle SSL separately below.
        return urlunsplit(("postgresql+asyncpg", parts.netloc, parts.path, "", ""))

    @property
    def sync_database_url(self) -> str:
        parts = urlsplit(self.database_url)
        # psycopg DOES understand "?sslmode=require", so we keep the query as-is.
        return urlunsplit(
            ("postgresql+psycopg", parts.netloc, parts.path, parts.query, parts.fragment)
        )

    @property
    def asyncpg_connect_args(self) -> dict:
        # Hosted databases like Neon require an encrypted (SSL) connection. If the
        # connection string asked for SSL, tell asyncpg to use it. A local Postgres
        # usually needs none, so we return an empty dict {}.
        if "sslmode=require" in self.database_url:
            return {"ssl": True}
        else:
            return {}


# `@lru_cache` remembers the result of this function so it only runs ONCE.
# After the first call, every later call returns the same Settings object
# instead of re-reading the .env file again.
@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]  # pydantic fills the fields from the env


# Build the settings once, here, so the rest of the app can just
# `from .config import settings` and use it.
settings = get_settings()

# Refuse to start a public site that anyone could call without the token.
if settings.public_demo and not settings.service_token:
    raise RuntimeError("PUBLIC_DEMO needs SERVICE_TOKEN")
