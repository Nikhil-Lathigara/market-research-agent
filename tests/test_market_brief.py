import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from tools.market_brief import require_market_brief


def test_require_market_brief_preserves_user_prompt():
    brief = "**Market:** Robotics\n\n**Target Geography:** Germany"

    assert require_market_brief(f"\n{brief}\n") == brief


@pytest.mark.parametrize("brief", [None, "", "  \n"])
def test_require_market_brief_rejects_missing_prompt(brief):
    with pytest.raises(ValueError, match="MARKET_BRIEF_OVERRIDE is required"):
        require_market_brief(brief)
