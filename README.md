# attest-trial

A trial of one idea: a repository validates its own code in its own GitHub Actions run, with a workflow that
somebody else wrote and pinned, and anyone can later check the result without running anything.

- `.github/workflows/validate.yml` is the reusable workflow. It hashes every Python function of the caller's
  repository and attests `result.json` with a GitHub artifact attestation. The tool is inline in the workflow
  file, so the commit of that file pins all of the code that ran.
- `.github/workflows/trial.yml` calls it, pinned by full commit hash, on the twenty functions in `samples/`.
- `verify.sh` checks a downloaded `result.json`: that GitHub attests it, that the signer is the reusable
  workflow at the expected commit, and that no self-hosted runner was used. It also shows that a changed file
  and a wrong signer are refused.

The hashes here are a stand-in for a real validation result. The trial is about the chain of trust only.

## A contributor in another repository

[attest-trial-contributor](https://github.com/punnerud/attest-trial-contributor) calls the workflow from its own
repository. `./verify.sh result.json <workflow commit> punnerud/attest-trial-contributor` accepts its result and
refuses the one that the same repository forged with a workflow of its own. Without the signer check GitHub's
tool accepts the forged file too: the attestation only says which workflow produced a file, so the check must
always name the expected workflow and its commit.

## The real checker, and writing the index

- `.github/workflows/prove.yml` checks a caller's AnTT proofs with the kernel of
  [punnerud/rattle](https://github.com/punnerud/rattle) at a pinned commit, built in the run with no cache, under a
  project file that this workflow writes (no axioms, no mounts of the caller's). It attests the result. The
  contributor repository has three index facts that are accepted and a false one that is refused.
- `.github/workflows/submit.yml` is the only writer of the index under `docs/`. A result is submitted as the text
  of an issue; the workflow checks it against GitHub's attestation, with the signer workflows and commits in
  `trusted.json`, and commits pointer records. A forged result and a changed one are refused.
- `tools/oidc.py` is what a receiving web service would run on a GitHub Actions OIDC token. `prove.yml` runs it on
  a live token: accepted, and refused for another audience, another workflow and an untrusted commit. The
  "changed body" case was refused before the signature check (the changed text was no longer JSON), so a
  wrong signature on well-formed claims is not tested here.

Limits: the link between a piece of source code and the statement that was proved is not part of this trial; a
contributor under another owner has not been tried; no web service is deployed.
