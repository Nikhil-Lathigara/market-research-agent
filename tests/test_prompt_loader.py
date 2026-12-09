import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from tools.prompt_loader import load_prompt_config


@pytest.mark.parametrize(
    ("name", "expected_placeholders"),
    [
        ("research", ("{market_brief}",)),
        ("analyst", ("{research_data}", "{market_brief}")),
        ("strategy", ("{input_data}", "{market_brief}")),
        ("head_planner", ("{pipeline_data}", "{market_brief}")),
    ],
)
def test_load_prompt_config_validates_all_agents(name, expected_placeholders):
    cfg = load_prompt_config(name)
    assert cfg["agent"]["role"]
    assert cfg["agent"]["goal"]
    assert cfg["agent"]["backstory"]
    for placeholder in expected_placeholders:
        assert placeholder in cfg["task"]["description"]
    assert cfg["task"]["expected_output"]


def test_load_prompt_config_raises_on_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_prompt_config("nonexistent", prompts_dir=tmp_path)


def test_research_prompt_has_no_default_market_scope():
    cfg = load_prompt_config("research")

    assert "market_brief" not in cfg
    assert "known_competitors" not in cfg
