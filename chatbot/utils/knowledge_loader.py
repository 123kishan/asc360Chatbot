"""
knowledge_loader.py — Knowledge Base Loader
============================================
Responsible for:
  1. Loading all JSON files from the knowledge/ folder into a single dict
     (KNOWLEDGE_DICT) that is ready to inject into the LLM prompt.
  2. Loading raw JSON files as Python objects (_RAW_FAQ, _RAW_PACKAGES, etc.)
     so that response-builder functions can query them directly.

WHY TWO FORMATS?
  - KNOWLEDGE_DICT  → human-readable text blocks, injected verbatim into LLM prompts
  - _RAW_*          → structured dicts/lists, used by response_builders.py for
                       precise, programmatic answers (e.g. listing services, contacts)
"""

import os
import json
from .config import KNOWLEDGE_DIR


# ─── Text-block loader (used for LLM prompt injection) ────────────────────────

def load_knowledge_base() -> dict:
    """
    Reads every .json file in knowledge/ and converts it into a
    human-readable text block keyed by filename (without .json).

    Returns:
        dict: { 'faq': '--- FAQ DATA ---\n...', 'packages': '--- PACKAGES DATA ---\n...', ... }
    """
    knowledge = {}
    if not os.path.exists(KNOWLEDGE_DIR):
        print(f"[Knowledge] Warning: {KNOWLEDGE_DIR} not found.")
        return knowledge

    for filename in os.listdir(KNOWLEDGE_DIR):
        if filename.endswith('.json'):
            key  = filename.replace('.json', '')
            path = os.path.join(KNOWLEDGE_DIR, filename)
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                block = [f"--- {key.upper()} DATA ---"]

                if isinstance(data, list):
                    for item in data:
                        if isinstance(item, dict):
                            lines = [f"• {k.replace('_',' ').capitalize()}: {v}"
                                     for k, v in item.items()]
                            block.append("\n".join(lines))
                        else:
                            block.append(f"• {item}")

                elif isinstance(data, dict):
                    for k, v in data.items():
                        if isinstance(v, list):
                            block.append(f"{k.replace('_',' ').capitalize()}:")
                            for sub in v:
                                block.append(f"  - {sub}")
                        else:
                            block.append(f"{k.replace('_',' ').capitalize()}: {v}")

                knowledge[key] = "\n".join(block)
                print(f"[Knowledge] Loaded {filename} successfully.")

            except Exception as e:
                print(f"[Knowledge] Error loading {filename}: {e}")

    return knowledge


# ─── Raw JSON loader (used by response_builders for structured queries) ────────

def _load_json(filename: str):
    """Load a single JSON file from the knowledge/ directory. Returns None on error."""
    path = os.path.join(KNOWLEDGE_DIR, filename)
    if os.path.exists(path):
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"[Knowledge] Error loading raw {filename}: {e}")
    return None


# ─── Module-level load on startup ─────────────────────────────────────────────

print("[ASC360 AI] Loading knowledge base...")
KNOWLEDGE_DICT = load_knowledge_base()
print(f"[ASC360 AI] Knowledge loaded: {list(KNOWLEDGE_DICT.keys())}")

# Raw structured objects — used directly by response_builders.py
_RAW_FAQ       = _load_json('faq.json')       or {}
_RAW_PACKAGES  = _load_json('packages.json')  or []
_RAW_SAFETY    = _load_json('safety.json')    or []
_RAW_SERVICES  = _load_json('services.json')  or []
_RAW_CORPORATE = _load_json('corporate.json') or {}
_RAW_CONTACT   = _load_json('contact.json')   or {}

print(f"[Knowledge] Raw loaders: {len(_RAW_FAQ)} FAQ entries, "
      f"{len(_RAW_PACKAGES)} packages, {len(_RAW_SAFETY)} safety features, "
      f"{len(_RAW_SERVICES)} services.")
