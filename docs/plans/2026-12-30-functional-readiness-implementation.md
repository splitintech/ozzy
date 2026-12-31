# ozzy implementation and acceptance plan

30 December 2026 · Implementation and qualification record · [Functional readiness audit](https://github.com/splitintech/ozzy/blob/b9df3002cba9765ff5be2c0fa39dc6f8cb2cdc0c/docs/audits/2026-12-30-functional-readiness.md) · [Planning baseline](https://github.com/splitintech/ozzy/commit/b9df3002cba9765ff5be2c0fa39dc6f8cb2cdc0c).

**Starting point.** The studio fixture passed. The audit found two Windows backend failures and no completed macOS backend run.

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
2. **Portable fix and regression tests implemented.** Recovery export uses exclusive creation with owner-only Unix mode or a protected Windows DACL for the exporting identity. It requires a Windows filesystem that enforces ACLs. The test inspects the protected ACL beneath a directory that grants inherited read access. Local deletion serializes cleanup workers across processes, tolerates concurrent disappearance and retries transient Windows delete-pending errors for up to 150 ms of backoff. It surfaces persistent permission failures and genuine sharing violations. The regression suite covers interrupted deletion, retry after close, already-deleted objects, and five rounds of concurrent prefix deletion. The final local Apple Silicon run passed 216 backend and packaging tests, with 10 opt-in PostgreSQL cases and one Windows-specific fixture skipped in that run. Studio typecheck, build and all 18 fixtures passed. The [patched Windows Python suite](https://github.com/splitintech/ozzy/actions/runs/52880435789/job/163707538601) passed, including the Windows ACL, concurrent prefix, and locked-file regressions. The [macOS backend job on the same revision](https://github.com/splitintech/ozzy/actions/runs/52880435789/job/163707538517) and the [browser workflow](https://github.com/splitintech/ozzy/actions/runs/52880435789/job/163707538063) also passed. Local Chromium desktop and mobile passed six scenarios. Both hosted workflows now use the Apple Silicon `macos-15` runner because GitHub [retired `macos-14`](https://github.com/actions/runner-images/issues/13518) on November 2, 2026.
3. **Offline source inference with the same synthetic reference.** The official installer verified the pinned files for each trial. Run `scripts/engine_smoke.py --model MODEL` with the original synthetic fixture and a fresh output path for each model. These runs used Apple Silicon CPU, four Torch threads, the same processed reference, seed 42, and blocked socket connections. The elapsed times describe individual engineering runs on a shared workstation.

   | Model | Pinned revision | Generated audio | Model and export elapsed | Export checks |
   | --- | --- | ---: | ---: | --- |
   | Original | `5bb1f6ee58e50c3b8d408bc82a6d3740c2db6e18` | 2.64 s | 278.0 s | Four profiles decoded |
   | Turbo | `749d1c1a46eb10492095d68fbcf55691ccf137cd` | 3.08 s | 179.2 s | Four profiles decoded |
   | Nano | `71ccd1d0081b430592cea481f4307e764e07bc64` | 2.92 s | 445.9 s | Four profiles decoded |

   The Apple Silicon development-only frozen runtime also accepted the synthetic reference through its authenticated local HTTP API, completed an audition and a message job, checksum-verified the four Nano audio profiles and the manifest, and denied access after the voice was deleted. The storage check observed a single tombstoned voice and zero retained media objects. A separate invocation of the packaged worker completed direct Nano inference with networking blocked. The frozen runtime used an empty shell PATH.

   Owner qualification still requires an authorized reference. Run the documented 20-script, three-seed comparison on the pinned candidates with the same consented reference, then obtain and record owner approval.
4. **Hosted qualification requires an operator environment.** Supply the approved disposable provider tenancy, external storage and database, and budget. Run the lifecycle including service and worker restarts, ownership, artifact recovery, revocation and actual billing using that environment. Repository fault-injection tests cover the corresponding control paths with local fixtures. Ten real PostgreSQL 17 tests passed against a disposable private-socket database, including dump and restore of artifacts and credential recovery after four injected interruptions. The four recovery cases now assert the restored API credential and the separately expected local workspace credential. This run used actual PostgreSQL client binaries and local object fixtures.
5. **Desktop and source packaging.** The [first complete Windows backend run](https://github.com/splitintech/ozzy/actions/runs/52880939962) reached source packaging, where Tauri's platform-generated schemas had dirtied the source checkout. The schema directory is regenerated by the native build and is now ignored. The packaging tool emits portable UTF-8 notices and still requires a clean committed checkout. The revised source build on macOS wrote four wheels, four source distributions, the source archive, notices and CycloneDX SBOM with 17 checksummed files. The [revised Windows job](https://github.com/splitintech/ozzy/actions/runs/52882155278/job/163713260374) completed source packaging and uploaded that evidence.
   - The [initial Windows installer engineering run](https://github.com/splitintech/ozzy/actions/runs/52880533352) built and installed 0.1.6 successfully, then the app exited 101. The updater plugin requires a valid configuration at launch, so the preview now initializes with an empty public key and no update endpoint. The stable overlay wires the designated endpoint and independent public key into the Tauri bundler and the update command continues to require that compile-time key. Native and release overlay tests cover both configurations.
   - Optimized macOS builds exposed a [Rust linker issue](https://github.com/rust-lang/rust/issues/157750) that makes stripped build-time proc-macro libraries unloadable on macOS 27. Release builds keep these build-time libraries unstripped while still stripping the shipped app. The unsigned package tests run separately from the [passed Windows, macOS and browser CI matrix](https://github.com/splitintech/ozzy/actions/runs/52882544125), including the [Windows installer and frozen runtime engineering run](https://github.com/splitintech/ozzy/actions/runs/52882253787).
   - [Windows x64 NSIS 0.1.6 and 0.1.7](https://github.com/splitintech/ozzy/actions/runs/52882253787/job/163713584343) each launched a native Voice Studio window after a first install and an in-place upgrade. Installer SHA-256 values were `6e56d5f0bc1cee5769372073468641dbabed81b1a2f30e21d3aeb8126d354f92` and `51dac6d4d5131f16dd493c931192238ebf4b22d09d151d07d20886499e3ae678`.
   - [Windows x64](https://github.com/splitintech/ozzy/actions/runs/52882253787/job/163713584700) and local Apple Silicon macOS development runtimes passed packaged-import, bundled-FFmpeg, authenticated-capabilities and health checks with an empty shell PATH. Frozen executable SHA-256 values were `8c530e80e4cba3405552869683ee7744b9ecd4bb6dc4751a2493ffd4e76b21c4` and `e8415b020de2308d0f39f6f498ed6329841ddce49661926dbe563ed16e36e675`. The local macOS runtime audited 351 Mach-O files, had no external development-library dependencies, and requires macOS 26 or newer because of the local native libraries used for the development pack.
   - Apple Silicon macOS 27.2.1 verified both DMG checksums, installed 0.1.6 into a clean temporary destination, upgraded to 0.1.7 at the same destination, and observed the native window after each LaunchServices launch. The DMG SHA-256 values were `d25a755d9fd7d3aa04d277ece44f46a4d1deb708f7830f4019504fc97f2d0a68` and `ec920a7377517b952bc009606540788cfcde2742295b7e2b0af3aa8769df40d6`. The [release guide](../release.md#rehearse-a-native-preview-install-and-upgrade) records how to rerun the Windows manual workflow and the macOS GUI rehearsal.
   - The operator still needs an Authenticode-signed Windows x64 candidate, a Developer ID-signed and notarized Apple Silicon macOS candidate, and a compatible signed runtime for each OS from the designated release environment. Install and upgrade those exact candidates on clean machines, then capture the revision, digests, notarization and Authenticode results, and the clean-machine records referenced by the release guide.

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
