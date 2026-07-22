import os
from dotenv import load_dotenv

load_dotenv()

# --- Task scope (from design.md Stage 1) ---
TASK_DATABASE = os.getenv("TASK_DATABASE", "PROD_TASK")
TASK_SCHEMA = os.getenv("TASK_SCHEMA", "SCHEMA_TASK")
TASK_NAME = os.getenv("TASK_NAME", "<task_name>")
LOOKBACK_HOURS = int(os.getenv("LOOKBACK_HOURS", "2"))

# --- Snowflake connection ---
SNOWFLAKE_ACCOUNT = os.getenv("SNOWFLAKE_ACCOUNT")
SNOWFLAKE_USER = os.getenv("SNOWFLAKE_USER")
SNOWFLAKE_PASSWORD = os.getenv("SNOWFLAKE_PASSWORD")
SNOWFLAKE_WAREHOUSE = os.getenv("SNOWFLAKE_WAREHOUSE")
SNOWFLAKE_ROLE = os.getenv("SNOWFLAKE_ROLE")

# --- Anthropic ---
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")


def validate_config():
    """Fail loudly and early if required env vars are missing."""
    missing = [
        name
        for name, val in [
            ("SNOWFLAKE_ACCOUNT", SNOWFLAKE_ACCOUNT),
            ("SNOWFLAKE_USER", SNOWFLAKE_USER),
            ("SNOWFLAKE_PASSWORD", SNOWFLAKE_PASSWORD),
            ("SNOWFLAKE_WAREHOUSE", SNOWFLAKE_WAREHOUSE),
            ("ANTHROPIC_API_KEY", ANTHROPIC_API_KEY),
        ]
        if not val
    ]
    if missing:
        raise EnvironmentError(
            f"Missing required environment variables: {', '.join(missing)}. "
            f"Copy .env.example to .env and fill these in."
        )
