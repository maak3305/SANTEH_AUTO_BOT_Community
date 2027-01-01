# Security (draft)

The release candidate runs offline by default. Optional Telegram mode requires an independently-owned bot token and an explicit numeric owner ID. Keep credentials in process environment variables; never commit them. Do not use the example as a multi-user hosted service. Report security issues privately to the maintainer using a private reporting channel after the public repository is established; do not disclose secrets or exploit production services in public issues. This draft has not undergone a comprehensive independent security audit.
