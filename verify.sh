#!/bin/bash
# verify.sh RESULT.json EXPECTED_WORKFLOW_COMMIT [REPOSITORY]
# REPOSITORY is where the validation ran (default punnerud/attest-trial). The signer is always attest-trial's workflow.
# Checks a result against GitHub's attestation, then shows that a changed file and a wrong signer are refused.
set -u
f=$1 want=$2 repo=${3:-punnerud/attest-trial} wf=punnerud/attest-trial/.github/workflows/validate.yml
out=$(gh attestation verify "$f" --repo $repo --signer-workflow $wf --deny-self-hosted-runners --format json) \
  || { echo "REFUSED: no valid attestation"; exit 1; }
python3 -I -c '
import json, sys
want, result = sys.argv[1], json.load(open(sys.argv[2]))
ext = json.load(sys.stdin)[0]["verificationResult"]["signature"]["certificate"]
signer, source = ext["buildSignerDigest"], ext["sourceRepositoryDigest"]
print("signer workflow commit:", signer)
print("source commit:         ", source, "of", ext["sourceRepositoryURI"])
print("runner:                ", ext["runnerEnvironment"])
if signer != want: sys.exit("REFUSED: signed by another commit of the workflow")
if source != result["commit"]: sys.exit("REFUSED: the result names another commit than the certificate")
if ext["sourceRepositoryURI"] != "https://github.com/" + result["repository"]: sys.exit("REFUSED: the result names another repository than the certificate")
print("ACCEPTED:", len(result["functions"]), "records")
' "$want" "$f" <<<"$out" || exit 1
t=$(mktemp -d) && sed 's/"format": 1/"format": 2/' "$f" > $t/result.json
gh attestation verify $t/result.json --repo $repo --signer-workflow $wf >/dev/null 2>&1 \
  && { echo "FAULT: a changed file was accepted"; exit 1; } || echo "ok: a changed file is refused"
gh attestation verify "$f" --repo $repo --signer-workflow punnerud/attest-trial/.github/workflows/trial.yml >/dev/null 2>&1 \
  && { echo "FAULT: a wrong signer was accepted"; exit 1; } || echo "ok: a wrong signer workflow is refused"
