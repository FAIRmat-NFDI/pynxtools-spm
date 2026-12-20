"""Files for the Galaxy ELN tools: the ELN rules and the LLM instructions."""

from pathlib import Path

GALAXY_DIR = Path(__file__).parent
ELN_RULES_FILE = GALAXY_DIR / "eln_rules.yaml"
ELN_INSTRUCTIONS_FILE = GALAXY_DIR / "eln_instructions.md"
