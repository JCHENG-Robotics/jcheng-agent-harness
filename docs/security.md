# Security and permission boundaries

The preview assumes a trusted host, local Git object store, trusted source distribution, trusted operator selecting input and output directories, no simultaneous local editor and an isolated untrusted candidate. It is unsuitable for arbitrary remote multi-tenant workloads.

|Layer|Enforcement|Residual risk|
|---|---|---|
|Instructions|Exact skill registry and hash checks|AGENTS and Markdown do not grant host permissions|
|Application|Default deny for unknown actions, hardware, private data, export, remote writes and standard changes. Frozen tasks check grant, profile and expiry|A local operator can control all rehearsal keys. Local verdicts cannot grant independent approval|
|Operating system|Bubblewrap user, PID, mount and network namespaces, read-only candidate and probe, isolated temporary volume, fixed environment, CPU, memory, output and time limits|Minimal /dev pseudo-devices remain. No robot nodes mapped. No cgroup aggregate accounting, malicious host Git stores and kernel compromise out of scope|
|Checks|Pinned Git sources, exact scoped diff, registered commands and comparison outside probe. Real pilot restricted to one reviewed edit|Candidate and probe share an interpreter. A fully malicious candidate can synthesize plausible observations. Generalizing the pilot requires an independent black-box oracle and isolation review|
|Evidence|Exclusive file creation, Ed25519 signatures, role separation, UTC expiry, full manifest and attachment digests, observation consistency, external root condition|Cryptography establishes integrity relative to keys. It cannot prove an observation occurred under a hostile signer. No external transparency log|
|CI|Read-only workflows, pinned checkout, no signing keys. The protected verifier checks signed provider claims against the pinned commit and archive|No protected App, trusted runner, required check, deployment or release path has been provisioned|

Do not place secrets in task text or paths. Local outputs can include the approved objective, original AGENTS text in an installation receipt, traces and declared activity IDs. Never share the entire folder. The probe drops raw stdout and stderr and records only known observations. Validation uses a 24 h local grant and seven-day manifest expiry. Automatic retention enforcement and redacted external publishing are outside the preview. Preserve private audit history in line with owner policy.

Numeric contracts use canonical UTF-8 JSON with UTF-16 key order, bounded safe integers and no floating-point values. YAML configuration accepts only its JSON subset. UTC timestamps use whole seconds. Simulation and offline evidence cannot satisfy a hardware criterion. Frozen grants, independent review, hosted governance and on-site safety authority are separate controls.
