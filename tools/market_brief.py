def require_market_brief(value: str | None) -> str:
    """Return a non-empty user-provided market brief or explain how to supply one."""
    if not value or not value.strip():
        raise ValueError(
            "MARKET_BRIEF_OVERRIDE is required. Enter a research brief in the UI "
            "or set MARKET_BRIEF_OVERRIDE before running the pipeline."
        )
    return value.strip()
