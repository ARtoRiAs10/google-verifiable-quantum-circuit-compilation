# Security policy

- Do not commit API tokens, passwords, private keys, `.env` files, Kaggle credentials, or personal data.
- Credentials for local automation must live outside repositories (for example `~/.kaggle/env` with mode `600`).
- Report suspected secrets or vulnerabilities privately to the repository owner before opening a public issue.
- Public competition repositories are sanitized snapshots: raw data, large binary artifacts, credential files, and caches are intentionally excluded.
