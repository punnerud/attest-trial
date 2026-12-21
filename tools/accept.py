"""Takes one submitted result (the text of an issue, in $BODY), checks it against GitHub's attestation, and
writes pointer records under docs/. Run by .github/workflows/submit.yml only.

The text is data from a stranger. It is parsed as JSON and written out again in the one form the tool writes
(indent 1, sorted keys, one newline), so that its bytes are the attested bytes or the check fails. Nothing
from it reaches a shell. What is recorded about where it ran comes from the certificate, not from the text.
"""
import hashlib, json, os, re, subprocess, sys

TRUSTED = json.load(open("trusted.json"))


def refuse(why):
    print("REFUSED: " + why)
    with open("verdict.txt", "w") as f:
        f.write("Refused: " + why + "\n")
    sys.exit(0)


body = os.environ.get("BODY", "")
if len(body) > 200_000:
    refuse("the text is too long")
m = re.search(r"\{.*\}", body, re.S)
try:
    result = json.loads(m[0]) if m else None
except ValueError:
    result = None
if not isinstance(result, dict):
    refuse("no JSON object in the text")
repo, commit = result.get("repository"), result.get("commit")
if not (isinstance(repo, str) and re.fullmatch(r"[A-Za-z0-9_.-]{1,100}/[A-Za-z0-9_.-]{1,100}", repo)
        and isinstance(commit, str) and re.fullmatch(r"[0-9a-f]{40}", commit)):
    refuse("repository or commit is not well formed")
data = (json.dumps(result, indent=1, sort_keys=True) + "\n").encode()
os.makedirs("work", exist_ok=True)
with open("work/result.json", "wb") as f:
    f.write(data)
digest = hashlib.sha256(data).hexdigest()

cert = workflow = None
for wf, commits in TRUSTED.items():
    run = subprocess.run(["gh", "attestation", "verify", "work/result.json", "--repo", repo, "--signer-workflow", wf,
                          "--deny-self-hosted-runners", "--format", "json"], capture_output=True, text=True)
    if run.returncode == 0:
        c = json.loads(run.stdout)[0]["verificationResult"]["signature"]["certificate"]
        if c["buildSignerDigest"] in commits:
            cert, workflow = c, wf
            break
        refuse("signed by " + wf.rsplit("/", 1)[1] + " at a commit that is not trusted")
if cert is None:
    refuse("GitHub has no attestation of this result by a trusted workflow, for that repository")
if cert["sourceRepositoryURI"] != "https://github.com/" + repo or cert["sourceRepositoryDigest"] != commit:
    refuse("the result names another repository or commit than its certificate")
if cert["runnerEnvironment"] != "github-hosted":
    refuse("not a GitHub-hosted runner")

kind = "proof" if result.get("format") == "proof-1" else "hash" if result.get("format") == 1 else None
if kind is None or (kind == "proof" and result.get("accepted") is not True):
    refuse("a format that is not known, or a proof result that is not accepted")
record = {"repository": repo, "commit": commit, "kind": kind, "result_sha256": digest,
          "signer": {"workflow": workflow, "commit": cert["buildSignerDigest"]},
          "attestation": f"https://github.com/{repo}/attestations (subject sha256:{digest})", "result": result}
folder = os.path.join("docs", "records", repo)
os.makedirs(folder, exist_ok=True)
with open(os.path.join(folder, f"{commit}-{kind}.json"), "w") as f:
    json.dump(record, f, indent=1, sort_keys=True)
    f.write("\n")
n = 0
if kind == "hash":
    for fn in result.get("functions", []):
        h = fn.get("source_sha256")
        if not (isinstance(h, str) and re.fullmatch(r"[0-9a-f]{64}", h)):
            continue
        path = os.path.join("docs", "h", h[:2], h + ".json")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        rows = json.load(open(path)) if os.path.exists(path) else []
        row = {"repository": repo, "commit": commit, "path": str(fn.get("path"))[:300], "lines": fn.get("lines"),
               "blob": fn.get("blob"), "result_sha256": digest, "signer_commit": cert["buildSignerDigest"]}
        if row not in rows:
            rows.append(row)
        with open(path, "w") as f:
            json.dump(rows, f, indent=1, sort_keys=True)
            f.write("\n")
        n += 1
else:
    n = result.get("admitted", 0)
what = f"{n} function pointers" if kind == "hash" else f"{n} admitted declarations"
print("ACCEPTED:", repo, commit, kind, what)
with open("verdict.txt", "w") as f:
    f.write(f"Accepted: `{repo}` at `{commit}`, {what}, signed by `{workflow.rsplit('/', 1)[1]}` at `{cert['buildSignerDigest']}`.\n")
