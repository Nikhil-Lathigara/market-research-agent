def validate_strategy_structure(strategy: dict) -> None:
    """Validate the required shape of generated GTM strategy data."""
    required_sections = [
        "ideal_customer_profiles",
        "positioning",
        "messaging_framework",
        "channel_strategy",
        "swot_analysis",
        "marketing_mix_7p",
        "pricing_strategy",
        "launch_plan",
        "measurement_framework",
        "risks_and_mitigations",
        "experiments",
        "evidence_limitations",
    ]

    missing_sections = [
        section for section in required_sections if section not in strategy
    ]
    if missing_sections:
        raise ValueError(
            "Strategy output is missing sections: "
            + ", ".join(missing_sections)
        )

    swot = strategy["swot_analysis"]
    if not isinstance(swot, dict):
        raise ValueError("SWOT analysis must be an object.")

    for category in ["strengths", "weaknesses", "opportunities", "threats"]:
        if not isinstance(swot.get(category), list):
            raise ValueError(f"SWOT category must be a list: {category}")

    marketing_mix = strategy["marketing_mix_7p"]
    if not isinstance(marketing_mix, dict):
        raise ValueError("Marketing mix 7P must be an object.")
    required_7p = [
        "product",
        "price",
        "place",
        "promotion",
        "people",
        "process",
        "physical_evidence",
    ]
    missing_7p = [
        item for item in required_7p
        if not isinstance(marketing_mix.get(item), dict)
    ]
    if missing_7p:
        raise ValueError(
            "Missing 7P marketing elements: " + ", ".join(missing_7p)
        )

    launch_plan = strategy["launch_plan"]
    if not isinstance(launch_plan, list) or len(launch_plan) < 4:
        raise ValueError("Launch plan must contain at least four phases.")

    measurement_framework = strategy["measurement_framework"]
    if not isinstance(measurement_framework, list):
        raise ValueError("Measurement framework must be a list.")

    required_stages = {
        "awareness",
        "acquisition",
        "activation",
        "engagement",
        "conversion",
        "retention",
    }
    actual_stages = {
        item.get("funnel_stage", "").strip().lower()
        for item in measurement_framework
        if isinstance(item, dict)
        and isinstance(item.get("funnel_stage"), str)
    }
    missing_stages = required_stages - actual_stages
    if missing_stages:
        raise ValueError(
            "Missing KPI funnel stages: " + ", ".join(sorted(missing_stages))
        )

    print("Strategy structure validation passed.")
