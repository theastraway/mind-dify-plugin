# MIND Memory for Dify

Long-term memory for Dify agents, chatflows and workflows. This plugin connects Dify to
[MIND](https://m-i-n-d.ai), a personal knowledge graph. With it your apps can search what
you already know, save new private memories, load your profile and priorities as context,
and read or create to-dos.

- Source repository: https://github.com/theastraway/mind-dify-plugin
- Author: theastraway
- Version: 0.1.0
- Type: tool plugin

## Tools

| Tool | What it does | MIND endpoint |
| --- | --- | --- |
| `mind_query` (Search MIND) | Searches the knowledge graph and returns the matching memories and sources. It runs in retrieve-only mode, so MIND does not write an answer and the Dify model reasons over the results. | `POST /query` |
| `mind_remember` (Remember in MIND) | Saves a fact, decision or note as a **private** entry. It never posts to the public MIND feed. | `POST /entries` |
| `mind_context` (Load MIND context) | Loads the selected context sections (`user`, `rules`, `priorities`, `recent`, `soul`) as compact text for the start of a conversation. | `POST /context` |
| `mind_list_todos` (List MIND to-dos) | Lists to-dos. Filters: project, status and text. | `GET /todos` |
| `mind_create_todo` (Create MIND to-do) | Creates a to-do in a project. | `POST /todos` |
| `mind_list_projects` (List MIND projects) | Lists project ids, so the agent can pick one for `mind_create_todo`. | `GET /workspaces`, `GET /workspaces/{id}/projects` |

## Setup

1. Get a MIND API key: sign in at https://m-i-n-d.ai, open **Settings → Developer → API Keys** and create a key. Keys start with `mind_`.
2. Install the plugin in Dify, either from the Dify Marketplace (search for "MIND Memory") or by uploading the `.difypkg` from the [releases](https://github.com/theastraway/mind-dify-plugin/releases).
3. In Dify, open **Tools → MIND → Authorize** and enter these credentials:
   - **MIND API key** (required). Dify stores it as an encrypted secret.
   - **Base URL** (optional). The default is `https://m-i-n-d.ai/developer/v1`. Change it only if you run MIND on your own host.

When you save, the plugin makes one authenticated read (`GET /profile`) to confirm that the key and the endpoint work.

### Key scopes

- `mind_query`, `mind_context` and `mind_remember` work with a standard developer key.
- `mind_list_todos`, `mind_create_todo` and `mind_list_projects` read and write your life data (workspaces, projects and to-dos), so the key needs the life scopes. A key without them gets a clear `HTTP 403 ... lacks required scope` message, and the other tools keep working.

### Connection requirements

The plugin only calls the MIND HTTPS API at the configured base URL (`m-i-n-d.ai` by default). It needs outbound HTTPS from your Dify plugin daemon to that host. It calls no other services.

## Usage

### Agent or chatflow

Add the tools to an Agent node or an Agent app. Here is an example system prompt:

```text
At the start of a conversation, call "Load MIND context" once.
Before you answer questions about the user, their projects or past decisions, call "Search MIND".
When the user states a durable preference or decision, save it with "Remember in MIND".
```

### Workflow

- Use **Search MIND** as a retrieval step: pass the user's question as `query`, then feed the `text` output into an LLM node.
- Use **Remember in MIND** at the end of a workflow to log the outcome. Its JSON output includes the new entry `id`.

Each tool returns a readable `text` message, plus a `json` message with structured fields (sources, ids, to-do lists) for later nodes.

## Privacy

Entries written by `mind_remember` are **private** to your MIND account. The plugin has no tool that posts to the public MIND feed. The plugin itself stores and logs nothing: requests go straight from your Dify instance to MIND, and your API key is sent only in the `X-API-Key` header. See [PRIVACY.md](PRIVACY.md) and the MIND privacy policy at https://www.m-i-n-d.ai/privacy.

## Development

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt pytest
.venv/bin/python -m pytest -q          # unit tests use a mocked HTTP transport and never touch the network
dify plugin package . -o mind.difypkg  # build the package (Dify plugin CLI)
```

## Support

- Issues: https://github.com/theastraway/mind-dify-plugin/issues
- Email: support@theastraway.com

## License

MIT
