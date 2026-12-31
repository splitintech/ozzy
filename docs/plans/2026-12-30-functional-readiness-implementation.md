# ozzy implementation and acceptance plan

30 December 2026 · Proposed work · [Functional readiness audit](https://github.com/splitintech/ozzy/blob/b9df3002cba9765ff5be2c0fa39dc6f8cb2cdc0c/docs/audits/2026-12-30-functional-readiness.md) · [Planning baseline](https://github.com/splitintech/ozzy/commit/b9df3002cba9765ff5be2c0fa39dc6f8cb2cdc0c).

**Starting point.** The studio fixture works. Cross-platform backend qualification is blocked on Windows.

**Accountable roles.** Storage and desktop maintainers own the Windows/macOS fixes. The operator owns hosted inference. A consenting voice owner assesses output quality.

**Prepare before starting.** Prepare Windows and macOS clean runners, a non-sensitive test workspace, authorised reference speech, and isolated candidate storage. A designated test account and budget are needed for the hosted trial.

## Remaining audit items

| Audited workflow | Open work recorded in the audit | Steps |
| --- | --- | --- |
| Use the studio | A fixture-driven voice or job state does not assess inference, audio quality or speaker consent. | 2, 3, 5 |
| Operate the backend | Fix and rerun both Windows cases. Obtain a completed macOS run and qualify the packaged app on fresh machines. | 1, 2, 4, 5 |
| Generate and retrieve speech | Run a consented start-to-generation-to-download test, recreate the service, recover artifacts and record acceptance. | 3, 4, 5 |

## Implementation sequence

### 1. Reproduce the two Windows failures

Run the recovery-bundle permission and concurrent prefix-deletion cases from the audited failing job on a clean Windows runner. Capture whether file ownership, an open handle or worker ordering causes each failure. Preserve the existing Linux/macOS expectations where they apply.

**Acceptance.** Each failure has an isolated reproduction and a regression assertion for the behavior the public service needs.

### 2. Implement portable recovery and deletion behavior

Use an OS-appropriate private recovery-bundle creation path. Make deletion of already removed or concurrently removed objects idempotent while surfacing real permission errors. Cover partial deletion and a worker holding an open file.

**Acceptance.** The two Windows cases pass repeatedly. The complete Windows and macOS backend jobs both finish successfully and the browser fixture remains green.

### 3. Qualify local inference and owner review

Install the supported model candidates from the documented source, record model identity and run the same authorised reference, scripts and seeds. Use the repository’s benchmark procedure for its twenty-script, three-seed comparison. Collect the owner’s intelligibility, similarity, name/number, completeness and repetition assessments.

**Acceptance.** One candidate meets the recorded quality criteria and the consented owner approves the actual voice output. Public evidence contains only the consent status, versions and aggregate measurements.

### 4. Exercise the hosted lifecycle

Use a disposable deployment to enroll, audition, review, generate, download and delete an owned artifact. Measure cold/warm model and job times, actual charges, worker/queue restarts and cancellation. Stop/recreate the compute and restore access using the external store/database.

**Acceptance.** One job identity maps to the correct owner and recoverable artifact after restart. Expired/deleted data is inaccessible and the provider shows the expected cleanup and costs.

### 5. Package and sign the desktop candidate

Build the actual Tauri app, validate runtime/model setup and exercise a clean profile plus an upgrade on each claimed OS. Run the signing/notarization and clean-machine path from the existing release guide using the designated release environment.

**Acceptance.** A new user installs the exact signed candidate and completes the qualified local or hosted journey. The release evidence names any unsupported model/OS combination.

## Execution evidence

1. **Windows baseline reproduced in hosted CI.** The audited [Windows job](https://github.com/splitintech/ozzy/actions/runs/51585823739/job/159438834919) and the later [full failure log](https://github.com/splitintech/ozzy/actions/runs/52811263868) isolate two failures. Windows exposes synthetic POSIX mode bits, so `chmod(0o600)` does not establish privacy. Eight concurrent cleanup workers reproduced `WinError 5` in `shutil.rmtree` while unlinking an ordinary object. A [fresh Windows rerun](https://github.com/splitintech/ozzy/actions/runs/52811263868/attempts/2) exercised the same tests. The cleanup workers held no application read handles. A separate regression opens an object for reading to exercise the real Windows sharing violation and verify successful cleanup after close.
2. **Portable fix and regression tests implemented.** Recovery export uses exclusive creation with owner-only Unix mode or a protected Windows DACL for the exporting identity. It requires a Windows filesystem that enforces ACLs. The test inspects the protected ACL beneath a directory that grants inherited read access. Local deletion serializes cleanup workers across processes, tolerates concurrent disappearance and retries transient Windows delete-pending errors for up to 150 ms of backoff. It surfaces persistent permission failures and genuine sharing violations. The regression suite covers interrupted deletion, retry after close, already-deleted objects, and five rounds of concurrent prefix deletion. The initial local Apple Silicon run passed 215 backend and packaging tests, with 10 opt-in PostgreSQL cases and one Windows-specific fixture skipped in that run. Studio typecheck, build and all 18 fixtures passed. Both hosted workflows now use the Apple Silicon `macos-15` runner because GitHub [retired `macos-14`](https://github.com/actions/runner-images/issues/13518) on November 2, 2026.
3. **Owner qualification requires an authorized reference and owner.** Run the documented 20-script, three-seed comparison on the pinned candidates with the same consented reference, then obtain and record owner approval. The model’s bundled voices and synthetic fixtures can support engineering smoke checks.
4. **Hosted qualification requires an operator environment.** Supply the approved disposable provider tenancy, external storage and database, and budget. Run the lifecycle including service and worker restarts, ownership, artifact recovery, revocation and actual billing using that environment. Repository fault-injection tests cover the corresponding control paths with local fixtures.
5. **Stable desktop acceptance requires the designated release environment.** Record exact unsigned development artifacts and runtime smoke as engineering evidence. Complete signed clean-machine install and upgrade on Windows x64 and Apple Silicon macOS using the verified runtime, current production trust configuration and operator certificates. Preserve the revision, installer and runtime digests, notarization and Authenticode results, and the clean-machine records referenced by the release guide.

## Verification

- Reproduce and then regression-test the Windows storage cases. `python -m pytest -q tests/test_storage_and_contracts.py`.
- Run studio fixtures. `npm test`.
- Check the browser workflow after storage changes. `npm run test:e2e`.

## Recovery and handoff

Retain the prior runtime and a compatible recovery bundle. Pause new jobs for a failing backend, reconcile in-flight data before retrying, and revoke/delete disposable voice material under its recorded retention policy.

## Source and test references

- [docs/qualification.md](https://github.com/splitintech/ozzy/blob/b9df3002cba9765ff5be2c0fa39dc6f8cb2cdc0c/docs/qualification.md)
- [docs/deployment.md](https://github.com/splitintech/ozzy/blob/b9df3002cba9765ff5be2c0fa39dc6f8cb2cdc0c/docs/deployment.md)
- [docs/in-app-voice-agent.md](https://github.com/splitintech/ozzy/blob/b9df3002cba9765ff5be2c0fa39dc6f8cb2cdc0c/docs/in-app-voice-agent.md)
- [docs/release.md](https://github.com/splitintech/ozzy/blob/b9df3002cba9765ff5be2c0fa39dc6f8cb2cdc0c/docs/release.md)
- [tests/test_storage_and_contracts.py](https://github.com/splitintech/ozzy/blob/b9df3002cba9765ff5be2c0fa39dc6f8cb2cdc0c/tests/test_storage_and_contracts.py)
