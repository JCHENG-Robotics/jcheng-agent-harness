# Residual risks and missing functionality

The [verification report](verification.md) lists the checked cases and [security review](security.md) defines the threat model.

- **IMPLEMENTED** covers the typed interfaces, local-only verification runner, domain libraries and reversible template handling. Agent procedures are checklists with executable validation and separate domain tools. They do not implement autonomous domain code changes.
- **VERIFIED** covers named local test results, the bounded model, wheel reproducibility, deliberately failing checks and the tested learning revision only.
- **FAILED** includes the original business Boolean-index gate. Earlier permission and setup failures are preserved as corrected findings. The business source checkout retains the original issue.
- **BLOCKED** covers independent review, owner-approved control semantics, trusted CI delivery and full pilot and release acceptance.
- **NOT IMPLEMENTED** includes general third-party check execution, full YAML authoring, arbitrary major-version migration, automatic rollback across concurrently modified files, protected online provider authentication, automated evidence deletion and independent external service deployment. Provider and multi-user testing, real media integrity and experiment qualification need additional evidence.
- **PENDING HUMAN APPROVAL** includes the applicable license, knowledge adoption, trusted reviewer and CI owners, per-repository admission and release scope. No real hardware authority follows from this work.
