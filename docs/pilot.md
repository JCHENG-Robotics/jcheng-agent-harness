# G1 real-repository pilot · BLOCKED at independent review

On 2026-12-13 the offline harness at 8ed0e92b18cada4e452cb39597085ba7c523baf5 cloned jcheng-learning 5a60e135fbd58c782f7762f521c7d82b87e4fa04 locally with no origin retained. The original checkout had untracked content excluded from the export. Only the disposable clone has candidate 8cb464b81efa6af0b1228028b2581ce59372d1ad.

- Source is a real business validator. The four frames are synthetic ArmPi data from jcheng_learning.synthetic.generate, seed 2. No physical data, training, deployment or equipment.
- The data-qc route loaded six locked procedures. The plan stopped at independent-review. No successful verdict or automatic continuation.
- validate_dataset accepted frame_index=false at position zero. The isolated change in validate/engine.py requires an integer type and the expected value. Candidate detection required DQ-T03 with failed summary. Valid input passed, and tests/test_validate.py passed all 20 tests on both revisions. The trusted runner restricts this pilot to the inspected one-line patch, so it cannot certify arbitrary repairs.
- Re-exporting the Git objects in fresh namespaces reproduced all three comparisons. The same operator controls the test keys. This is a repeatability check. Independent review is unavailable, and the self-review attempt returned 3. Overall verdict blocked with 5. Missing log and wrong SHA also returned 5.
- Rollback removed only the four installed files and git status was clean in the pilot clone. Original checkout HEAD, dirty flag and inventory fingerprints were checked again. No user files were staged.

The corrected 0.1.1 run is in ../.local/pilot-3 relative to the harness root. Read result.json, task.json, route.json, freeze.json, bundle/manifest.json, replay/manifest.json, review.json and steps/. Never distribute the keys directory. Reproduce with PYTHONPATH=src python3 tools/pilot.py /path/to/local/jcheng-learning /new/private/directory. A fresh run has new timestamps, keys and candidate SHA. Reusing an existing output is refused. Owner authorization for adoption, a protected identity and independent replay are still required.

## Superseded observations

The first rehearsal at baba6c5 did not enforce the read-only adoption profile. Its business observation is useful, but its permission evidence is invalid. The next rehearsal at 77ce72d froze a signed data-qc profile and passed the corrected local checks. The 0.1.1 run above supersedes both, including the independent replay attempt. Historical envelopes require their original binaries and clocks within validity. The live validator deliberately blocks changed or expired locks.

The current task freeze digest is a87da8b36b27a14523039301620b6c5c3bbd8032f7e08954ca77474d0ea9d766. Its verification manifest digest is 7aa5e52425f40b8e9bff0ca5b444537cf558f5c7d129f44d973f271c52464bba. The routine used the wheel installed in ../.local/env3 from a clean clone. Run python3 tools/check_pilot.py ../.local/pilot-3 while the local grant is valid. Approval expires after 24 h. Never roll back the system clock for acceptance.
