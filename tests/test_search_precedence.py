"""Pins the search-tool precedence of the shared skill source.

OpenCode 2 ships a built-in `websearch` tool that sits in the model's direct
tool list, while the house search tool arrives as an MCP server whose Code
Mode catalog entry carries no description. With no stated order the model
reaches for the visible built-in first - observed 2026-12-07 on think, with
`deepseek_search` available (opencode-helpers #145).

The order therefore lives in the two places that are loaded in every
session, and both are pinned here:

1. `AGENTS.global.md`, section "Web Search" (linked as ~/.config/opencode/AGENTS.md).
2. The `deepseek-search` description - the one advertised search skill.
"""

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GLOBAL = ROOT / "AGENTS.global.md"
DESCRIPTION = ROOT / "skills" / "deepseek-search" / "SKILL.md"

# First mention wins: the house tools have to be named before the built-in.
PRECEDENCE = ["deepseek_search", "searxng_search", "websearch"]


def section(text, heading):
    """The body of one `##` section, up to the next `##` heading."""
    marker = "\n## {}\n".format(heading)
    if marker not in text:
        raise AssertionError("no '## {}' section".format(heading))
    start = text.index(marker) + 1
    end = text.find("\n## ", start + 1)
    return text[start : end if end != -1 else len(text)]


def frontmatter_description(skill_md):
    """The `description:` line of a skill's frontmatter."""
    text = skill_md.read_text(encoding="utf-8")
    for line in text[3 : text.index("\n---", 3)].splitlines():
        if line.startswith("description:"):
            return line
    raise AssertionError("{}: no description".format(skill_md))


class SearchPrecedenceTest(unittest.TestCase):
    def test_global_policy_ranks_house_tools_ahead_of_the_builtin(self):
        body = section(GLOBAL.read_text(encoding="utf-8"), "Web Search")
        for tool in PRECEDENCE:
            self.assertIn(tool, body, "AGENTS.global.md 'Web Search'")
        positions = [body.index(tool) for tool in PRECEDENCE]
        self.assertEqual(
            positions,
            sorted(positions),
            "AGENTS.global.md 'Web Search' must name the tools in order: "
            + " -> ".join(PRECEDENCE),
        )

    def test_global_policy_names_the_code_mode_path(self):
        body = section(GLOBAL.read_text(encoding="utf-8"), "Web Search")
        self.assertIn("tools.deepseek.search", body)

    def test_advertised_search_skill_outranks_the_builtin(self):
        description = frontmatter_description(DESCRIPTION)
        self.assertIn("built-in websearch tool", description)
        self.assertNotIn(
            "only the deepseek_search tool is available",
            description,
            "the description must not make the skill optional",
        )


if __name__ == "__main__":
    unittest.main()
