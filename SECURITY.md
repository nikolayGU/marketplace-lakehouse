# Security

This is a learning project that runs on one machine. It is not a service, and no hosted instance of
the platform exists; the only public part is the static documentation site.

## What to expect

Most components have no login, some accounts are shared, and every port is bound to `127.0.0.1`. This
is a decision, not an oversight: the list of known gaps is in the
[README, Security model](README.md#security-model), the reasons are in
[ADR-029](DECISIONS.md#adr-029-local-security-model). Do not expose the stack to a network and do not
load private data into it.

## Supported version

Only the latest release and `main`.

## Reporting

Open a GitHub issue. Name the file or the component and the way to reproduce it. Do not post real
credentials, tokens or personal data, yours or anyone else's.

Known and accepted, no report needed: the gaps listed in the Security model and the vulnerabilities of
the pinned MinIO release ([ADR-026](DECISIONS.md#adr-026-minio-and-mc-built-from-the-pinned-source)).
