## Privacy Policy

This plugin connects Dify to MIND (https://m-i-n-d.ai), a long-term memory and knowledge graph service operated by Astra Way LLC. The full MIND privacy policy is at https://www.m-i-n-d.ai/privacy.

### Data collection

The plugin itself does not collect, store or log any user data. It has no database, writes no files and sends no analytics or telemetry.

### Data sent to MIND

When a tool runs, the plugin sends the tool's inputs to the MIND Developer API (`https://m-i-n-d.ai/developer/v1` by default, or the base URL you configure) over HTTPS, authenticated with your MIND API key:

- **Search MIND** sends your query text.
- **Remember in MIND** sends the content, title, tags and folder you provide. MIND stores it as a private entry in your own account. It is never posted to a public feed.
- **Load MIND context** sends the optional task description and section list.
- **List MIND to-dos**, **Create MIND to-do** and **List MIND projects** send the filters or to-do fields you provide.

MIND returns data from your own account only. No other third party receives data from this plugin.

### Credentials

Your MIND API key is stored by Dify as an encrypted secret credential. The plugin sends it only in the `X-API-Key` header to the MIND API and never includes it in tool output, errors or logs.

### Retention and deletion

Content you save with this plugin is retained in your MIND account until you delete it. You can delete entries and to-dos in the MIND app, or revoke the API key at m-i-n-d.ai under Settings, Developer, API Keys to stop all access.

### Contact

Privacy questions: support@theastraway.com or legal@theastraway.com.
