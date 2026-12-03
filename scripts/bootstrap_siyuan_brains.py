#!/usr/bin/env python3
"""
Bootstrap SiYuan "Bot Brains" notebook for RiveBot.

Run this on the machine where SiYuan is running:
    python3 bootstrap_siyuan_brains.py

It creates:
  - Notebook: "Bot Brains"
  - Document: "talkprep"    (with full TalkPrep rivescript brain)
  - Document: "konex-support" (with Konex support rivescript brain)

Requires: requests  (pip install requests)
"""

import sys
import json
import uuid
import os
import requests

SIYUAN_URL = os.environ.get("SIYUAN_API_URL", "http://localhost:6806")  # the SiYuan server (SIYUAN_API_URL)
API_TOKEN  = os.environ["SIYUAN_API_TOKEN"]  # Settings → About → API token; never committed

SESSION = requests.Session()
if API_TOKEN:
    SESSION.headers["Authorization"] = f"Token {API_TOKEN}"
SESSION.headers["Content-Type"] = "application/json"


# ── Brain content ─────────────────────────────────────────────────────────────

TALKPREP_BRAIN = """\
# TalkPrep Brain

The live brain is data/brains/talkprep.rive in the rivebot repository; this document is a seed
for a notebook-kept copy. Every verb is reachable at any time: the gates of the loop (the one
line before a challenge, a draft before a challenge, an answered round before the model text,
an evaluation before the cues, a real rehearsal before the export, the Sunday before the
debrief) are kept by the gateway's tools, never by RiveScript topics.

```rivescript
! version = 2.0

> topic random

  + help
  - 📚 *TalkPrep, the loop in order:* prepare talk 75 for 2026-12-27 · use talk 75 · set golden thread … · set focus 8 12 · draft section 1 … · challenge section 1 · answer 2 … · evaluate talk · scores · rehearsal (then a voice note; after a full run, run yes no) · export · model section 1 · debrief what worked | what did not | the one thing · mark mastered 8 · my progress

  + what can you do
  @ help

  + (status|my talks)
  - <call>talkmaster_status</call>

  + prepare talk # for *
  - <call>prepare_talk <star1> <star2></call>

  + use talk *
  - <call>select_active_talk <star></call>

  + set golden thread *
  - <call>set_golden_thread <star></call>

  + set focus *
  - <call>set_focus <star></call>

  + draft section # *
  - <call>draft_section <star1> <star2></call>

  + challenge section *
  - <call>challenge_section <star></call>

  + answer # *
  - <call>answer_challenge - <star1> <star2></call>

  + model section *
  - <call>model_section <star></call>

  + evaluate talk
  - <call>evaluate_talk</call>

  + scores
  - <call>get_evaluation_scores</call>

  + rehearsal
  - <call>rehearsal_cue</call>

  + run *
  - <call>self_rate <star></call>

  + export
  - <call>export_talk_summary</call>

  + debrief *
  - <call>debrief_talk <star></call>

  + mark mastered #
  - <call>mark_mastered <star></call>

  + my progress
  - <call>my_progress</call>

  + *
  - {{ai_fallback}}

< topic
```
"""

KONEX_BRAIN = """\
# Konex Support Brain

Edit rivescript blocks to update Konex support intents.

```rivescript
! version = 2.0

> topic random

  + help
  - 👋 *Konex Support*\\n\\n• *my profile* — view your account\\n• *help* — this menu\\n\\nOr just ask your question!

  + what can you do
  @ help

  + (my|mon) (profile|profil|info|account|kont)
  - <call>fetch_dossier</call>

  + show [my] profile
  - <call>fetch_dossier</call>

  + *
  - {{ai_fallback}}

< topic
```
"""


# ── SiYuan API helpers ────────────────────────────────────────────────────────

def api(path, body=None):
    resp = SESSION.post(f"{SIYUAN_URL}{path}", json=body or {})
    resp.raise_for_status()
    data = resp.json()
    if data.get("code", 0) != 0:
        raise RuntimeError(f"SiYuan API error on {path}: {data.get('msg')}")
    return data.get("data", {})


def create_notebook(name):
    data = api("/api/notebook/createNotebook", {"name": name})
    nb_id = data.get("notebook", {}).get("id")
    print(f"  ✅ Notebook created: '{name}' ({nb_id})")
    return nb_id


def find_notebook(name):
    data = api("/api/notebook/lsNotebooks")
    for nb in data.get("notebooks", []):
        if nb.get("name") == name:
            return nb.get("id")
    return None


def create_doc(notebook_id, title, markdown_content):
    data = api("/api/filetree/createDocWithMd", {
        "notebook": notebook_id,
        "path": f"/{title}",
        "markdown": markdown_content,
    })
    doc_id = data  # returns the document id directly
    print(f"  ✅ Document created: '{title}' ({doc_id})")
    return doc_id


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    print(f"\nBootstrapping SiYuan Bot Brains at {SIYUAN_URL}...\n")

    # Test connectivity
    try:
        api("/api/system/getConf")
    except Exception as e:
        print(f"❌ Cannot reach SiYuan at {SIYUAN_URL}: {e}")
        print("   Make sure SiYuan is running and the URL/token are correct.")
        sys.exit(1)

    # Find or create "Bot Brains" notebook
    nb_id = find_notebook("Bot Brains")
    if nb_id:
        print(f"  ℹ️  Notebook 'Bot Brains' already exists ({nb_id}) — adding documents")
    else:
        nb_id = create_notebook("Bot Brains")

    # Create persona documents
    create_doc(nb_id, "talkprep", TALKPREP_BRAIN)
    create_doc(nb_id, "konex-support", KONEX_BRAIN)

    print("\n✅ Done! Open SiYuan and look for the 'Bot Brains' notebook.")
    print("   Edit the rivescript blocks and save — rivebot will reload automatically")
    print("   (when SIYUAN_DATA_DIR is set in the rivebot environment).\n")


if __name__ == "__main__":
    main()
