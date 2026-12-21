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
