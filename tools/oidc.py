"""Checks a GitHub Actions OIDC token the way a receiving service would, with the standard library only.

    verify(token, audience, workflow, commits) -> claims, or raises Refused

The service that receives a write (a small web function in front of the index) runs exactly this: the signature
against GitHub's published keys, the issuer, the audience, the time, a GitHub-hosted runner, and that the job ran
the expected reusable workflow at an expected commit. The caller's repository and commit are then read from the
claims, not from anything the caller says.
"""
import base64, hashlib, json, time, urllib.request

ISSUER = "https://token.actions.githubusercontent.com"
SHA256_PREFIX = bytes.fromhex("3031300d060960864801650304020105000420")


class Refused(Exception):
    pass


def b64(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def keys():
    with urllib.request.urlopen(ISSUER + "/.well-known/jwks", timeout=20) as r:
        return {k["kid"]: k for k in json.load(r)["keys"]}


def verify(token, audience, workflow, commits, jwks=None, now=None):
    try:
        head, body, sig = token.split(".")
        header, claims = json.loads(b64(head)), json.loads(b64(body))
    except ValueError:
        raise Refused("not a token")
    if header.get("alg") != "RS256":
        raise Refused("another algorithm than RS256")
    key = (jwks if jwks is not None else keys()).get(header.get("kid"))
    if key is None or key.get("kty") != "RSA":
        raise Refused("signed by a key that GitHub does not publish")
    n, e = int.from_bytes(b64(key["n"]), "big"), int.from_bytes(b64(key["e"]), "big")
    size = (n.bit_length() + 7) // 8
    digest = hashlib.sha256(f"{head}.{body}".encode()).digest()
    want = b"\x00\x01" + b"\xff" * (size - len(SHA256_PREFIX) - len(digest) - 3) + b"\x00" + SHA256_PREFIX + digest
    if size < 256 or pow(int.from_bytes(b64(sig), "big"), e, n).to_bytes(size, "big") != want:
        raise Refused("the signature does not match")
    now = time.time() if now is None else now
    if claims.get("iss") != ISSUER:
        raise Refused("another issuer")
    if claims.get("aud") != audience:
        raise Refused("made for another audience")
    if not claims.get("nbf", 0) - 60 <= now <= claims.get("exp", 0):
        raise Refused("not valid at this time")
    if claims.get("runner_environment") != "github-hosted":
        raise Refused("not a GitHub-hosted runner")
    ref = claims.get("job_workflow_ref", "")
    if ref.split("@")[0] != workflow:
        raise Refused("the job ran another workflow: " + ref)
    if claims.get("job_workflow_sha") not in commits:
        raise Refused("the workflow is at a commit that is not trusted")
    return claims
