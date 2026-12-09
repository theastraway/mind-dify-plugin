"""One-off generator for the tool YAML files in the plugin (run from the plugin root)."""
import pathlib

import yaml


def p(name, typ, form, label, human, llm=None, required=False, default=None, options=None, mn=None, mx=None):
    d = {"name": name, "type": typ, "required": required, "form": form,
         "label": {"en_US": label}, "human_description": {"en_US": human}}
    if llm:
        d["llm_description"] = llm
    if default is not None:
        d["default"] = default
    if options:
        d["options"] = [{"value": v, "label": {"en_US": lab}} for v, lab in options]
    if mn is not None:
        d["min"] = mn
    if mx is not None:
        d["max"] = mx
    return d


TOOLS = {
    "mind_query": (
        "Search MIND",
        "Search your MIND knowledge graph (people, projects, decisions, past outcomes) and return the retrieved context. Retrieve-only: no MIND credits are spent.",
        "Search the user's MIND long-term memory and knowledge graph. Use it before answering questions about the user's people, projects, decisions, preferences or history, and before claiming something does not exist. Ask a specific, full-sentence question. Returns retrieved context for you to read and synthesize.",
        [
            p("query", "string", "llm", "Query", "What to look up. A specific, full-sentence question works best.",
              "A specific, full-sentence question to search the user's memory for, naming the person, project or topic.", True),
            p("mode", "select", "form", "Search mode",
              "mix reads graph and document text; hybrid reads the graph only; local follows one entity; global finds cross-cutting themes; naive is plain text search. Empty uses the server default.",
              None, False, None, [("mix", "mix"), ("hybrid", "hybrid"), ("local", "local"), ("global", "global"), ("naive", "naive")]),
            p("max_context_tokens", "number", "form", "Max context tokens",
              "Ceiling on how much retrieved context is returned (1000 to 30000).", None, False, 8000, None, 1000, 30000),
        ],
    ),
    "mind_remember": (
        "Remember in MIND",
        "Save a fact, preference, decision or outcome to MIND as a private entry. Entries are never posted publicly.",
        "Store something worth remembering in the user's MIND long-term memory as a PRIVATE entry: a fact, preference, decision, or the outcome of a task. Put the subject's name and any dates or ids in the content so it can be found later.",
        [
            p("content", "string", "llm", "Content", "What to remember. State the fact plainly with names, dates and ids.",
              "The fact, preference, decision or outcome to store. Name the subject in the first sentence and include dates and ids.", True),
            p("title", "string", "llm", "Title", "Optional short title in plain words.",
              "Optional short plain-language title, no ids or type prefixes.", False),
            p("tags", "string", "form", "Tags", "Comma-separated tags added to every entry this tool writes.", None, False, "dify"),
            p("folder", "string", "form", "Folder",
              "Optional MIND folder name or Parent/Child path. MIND files the entry automatically when empty.", None, False),
        ],
    ),
    "mind_context": (
        "Load MIND context",
        "Load the user's identity, operating rules, current priorities and recent activity from MIND, ready to place in a prompt.",
        "Load the user's persistent context from MIND: who they are, their rules, current priorities and recent activity. Call it at the start of a conversation or task. Pass for_task to steer what comes back.",
        [
            p("for_task", "string", "llm", "For task", "Optional: one or two sentences about the task, to steer which context is returned.",
              "Optional one or two sentences describing the task you are about to do.", False),
            p("sections", "string", "form", "Sections",
              "Comma-separated: soul, user, rules, priorities, recent. Leave empty for all five.", None, False, "user,rules,priorities,recent"),
            p("max_tokens", "number", "form", "Max tokens", "Soft ceiling on the returned context size (200 to 50000).",
              None, False, 3000, None, 200, 50000),
        ],
    ),
    "mind_list_todos": (
        "List MIND to-dos",
        "List to-dos from your MIND projects, filtered by project, status or text.",
        "List the user's to-dos in MIND. Filter by project_id, status (open, in_progress, blocked, done) or a text search.",
        [
            p("project_id", "string", "llm", "Project ID", "Optional project id (use List MIND projects to find it).",
              "Optional MIND project id to filter by.", False),
            p("status", "select", "form", "Status", "Optional status filter.", None, False, None,
              [("open", "open"), ("in_progress", "in progress"), ("blocked", "blocked"), ("done", "done")]),
            p("q", "string", "llm", "Search text", "Optional text to match in titles, notes and comments.",
              "Optional text to search for in to-do titles, notes and comments.", False),
            p("limit", "number", "form", "Limit", "Maximum to-dos to return (1 to 100).", None, False, 20, None, 1, 100),
        ],
    ),
    "mind_create_todo": (
        "Create MIND to-do",
        "Create a to-do inside one of your MIND projects.",
        "Create a to-do in a MIND project. Needs a project_id; call mind_list_projects first if you do not have one.",
        [
            p("project_id", "string", "llm", "Project ID", "The project to add the to-do to (use List MIND projects to find it).",
              "The MIND project id to create the to-do in.", True),
            p("title", "string", "llm", "Title", "Short, actionable to-do title.", "Short, actionable to-do title.", True),
            p("description", "string", "llm", "Description", "Optional details.", "Optional details: why, acceptance criteria, links.", False),
            p("priority", "select", "llm", "Priority", "Optional priority.", "Optional priority: low, medium, high or urgent.", False, None,
              [("low", "low"), ("medium", "medium"), ("high", "high"), ("urgent", "urgent")]),
            p("due_date", "string", "llm", "Due date", "Optional due date, YYYY-MM-DD.", "Optional due date in YYYY-MM-DD format.", False),
        ],
    ),
    "mind_list_projects": (
        "List MIND projects",
        "List your MIND workspaces and projects with their ids, so to-dos can be listed or created.",
        "List the user's MIND workspaces and the projects inside them, with the project_id values that mind_create_todo and mind_list_todos need.",
        [
            p("workspace_id", "string", "llm", "Workspace ID", "Optional: only list projects in this workspace.",
              "Optional MIND workspace id; omit to list projects in every workspace.", False),
        ],
    ),
}

for name, (label, human, llm, params) in TOOLS.items():
    doc = {
        "identity": {"name": name, "author": "theastraway", "label": {"en_US": label}},
        "description": {"human": {"en_US": human}, "llm": llm},
        "parameters": params,
        "extra": {"python": {"source": f"tools/{name}.py"}},
    }
    pathlib.Path(f"tools/{name}.yaml").write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=1000))
print("wrote", len(TOOLS), "tool yaml files")
