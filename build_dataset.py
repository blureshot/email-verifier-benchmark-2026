"""Build the controlled test set for the email verifier benchmark.

Writes two files:
  dataset.csv         99 rows with ground truth (12 rows masked, not scored)
  dataset_upload.csv  the 87 scored addresses, one column "email", ready to upload to any verifier

The set contains no customer data. Valid rows are published contact addresses
(security.txt files and vendor documentation) or mailboxes operated by the benchmark author.
Invalid rows are random local parts generated with a fixed seed, nonexistent domains,
syntax errors and typo domains. Rerunning this script produces the same file byte for byte.

Usage: python3 build_dataset.py
"""
import csv
import hashlib
import random
import string

SEED = 1763
random.seed(SEED)


def rnd(n=14):
    return random.choice(string.ascii_lowercase) + "".join(
        random.choice(string.ascii_lowercase + string.digits) for _ in range(n - 1))


def sha(email):
    return hashlib.sha256(email.strip().lower().encode()).hexdigest()


# Rows that are kept for transparency but not scored, and whose address is not published:
# 1. "likely valid" consumer mailboxes with short common names (ground truth cannot be proven),
# 2. two random Outlook.com / Hotmail local parts whose ground truth is ambiguous (see README).
LIKELY = [  # (masked address, sha256 of the lowercase address, group)
    ("j***@gmail.com", "142d78e466cacab37c3751a6ba0d288ce40db609ce9c49617ea6b24665f1aa9c", "gmail"),
    ("d***@gmail.com", "c925f0c486796b3da3c6e3b6fee4fb19735875c4c2851ed84c448500da11e874", "gmail"),
    ("m***@gmail.com", "6d048debc02c91ae203c47de537b24b650528f0735ebfc703acde96872325983", "gmail"),
    ("j***@outlook.com", "50d8da3026cfccb062dbb6748072d5c8557e868571a2f6085bb4f94f7f456db4", "outlook_consumer"),
    ("j***@hotmail.com", "6ff18c0dc971d4250638cc0c178f79c70e15635a4d86eb7d617e21ae595e2be2", "outlook_consumer"),
    ("m***@hotmail.com", "246a84478a123076bb195bb595c875d7de3898100c3028bd7c672751f36c3444", "outlook_consumer"),
    ("j***@yahoo.com", "2f32c3c0790eb804973140e474eb520240f9e9ee13f7b41a1d3add72cb7ea1d9", "yahoo"),
    ("m***@yahoo.com", "f765d474161e7b080fd5afcb7da3c40a61dd21e158df8cdfd029af581c2e05ee", "yahoo"),
    ("d***@yahoo.com", "1cca0ce2b2ab8f4a7396dd0b9242c572560478d45c436d5a1e818caa3aca848b", "yahoo"),
    ("s***@yahoo.com", "ab21ad665e0e1e8f9ef639681b42f5001d2401c95e21ba4528ff583b5614129f", "yahoo"),
]
AMBIGUOUS = {
    "f87ad8f01229661f3db3d6dd7d82a008db06b651557d4bb893264280fed94442",
    "372b518df93bb2d0b792d0595df8f1e9251d54ce6a5265d7e7c4781e444b2812",
}

rows = []


def add(email, group, truth, conf="high", note="", digest=None, masked=None):
    digest = digest or sha(email)
    scored = conf == "high" and digest not in AMBIGUOUS
    if digest in AMBIGUOUS:
        conf, note = "ambiguous", "random local part, ground truth ambiguous, not scored"
    if not scored and masked is None:
        local, _, domain = email.partition("@")
        masked = f"{local[:1]}***@{domain}"
    rows.append({"id": f"r{len(rows) + 1:03d}", "email": masked or email, "email_sha256": digest,
                 "group": group, "truth": truth, "confidence": conf, "scored": "yes" if scored else "no",
                 "note": note})


# Known valid, published contact addresses
for e in ["security@google.com", "security@mozilla.org", "security@shopify.com", "security@docker.com",
          "security@digitalocean.com", "security@intercom.com", "support@stripe.com", "security@stripe.com",
          "security-notifications@hubspot.com"]:
    add(e, "google_workspace", "valid", note="security.txt / vendor docs")
for e in ["secure@microsoft.com", "security@ethz.ch", "abuse@tudelft.nl", "productsecurity@philips.com",
          "security@ncsc.gov.uk", "psirt@nvidia.com", "psirt@amd.com"]:
    add(e, "m365", "valid", note="security.txt / vendor docs")
for e in ["security@atlassian.com", "security-reports@zoom.us", "security@okta.com", "security@yahooinc.com"]:
    add(e, "gateway_proofpoint", "valid", note="security.txt")
for e in ["support@veribulk.com", "listings@veribulk.com"]:
    add(e, "own_domain", "valid", note="mailbox operated by the benchmark author")
# Likely valid consumer mailboxes (not scored, masked)
for masked, digest, group in LIKELY:
    add("", group, "valid", "likely", "common short name, not scored", digest=digest, masked=masked)
# Accept-all control domains operated by the benchmark author
for d, n in [("bulko.io", 4), ("wavstock.com", 3)]:
    for _ in range(n):
        add(f"{rnd()}@{d}", "catch_all_control", "catch_all", note="accept-all control domain")
# Nonexistent mailboxes at real providers
for d, n, g in [("gmail.com", 5, "gmail"), ("outlook.com", 2, "outlook_consumer"), ("hotmail.com", 2, "outlook_consumer"),
                ("yahoo.com", 4, "yahoo"), ("aol.com", 2, "yahoo"), ("icloud.com", 2, "icloud"),
                ("google.com", 2, "google_workspace"), ("stripe.com", 2, "google_workspace"), ("mozilla.org", 1, "google_workspace"),
                ("shopify.com", 1, "google_workspace"), ("docker.com", 1, "google_workspace"), ("digitalocean.com", 1, "google_workspace"),
                ("microsoft.com", 3, "m365"), ("github.com", 2, "m365"), ("nasa.gov", 1, "m365"), ("ethz.ch", 1, "m365"),
                ("unilever.com", 1, "m365"), ("philips.com", 1, "m365"), ("sap.com", 1, "m365"),
                ("atlassian.com", 1, "gateway_proofpoint"), ("okta.com", 1, "gateway_proofpoint"), ("dell.com", 1, "gateway_proofpoint"),
                ("kpmg.com", 1, "gateway_proofpoint")]:
    for _ in range(n):
        add(f"{rnd()}@{d}", g, "invalid", note="random local part")
# Domain level invalid
for _ in range(5):
    add(f"info@{rnd(18)}.com", "bad_domain", "invalid", note="nonexistent domain")
add("info@example.com", "bad_domain", "invalid", note="null MX")
for e in ["john..smith@gmail.com", "plainaddress", "john@", "john smith@gmail.com"]:
    add(e, "syntax", "invalid", note="syntax error")
for e in [f"{rnd()}@gmial.com", f"{rnd()}@hotmial.com", f"{rnd()}@yaho.com"]:
    add(e, "typo_domain", "invalid", note="typo domain")
# Disposable inbox services
for d in ["mailinator.com", "yopmail.com", "guerrillamail.com", "sharklasers.com", "temp-mail.org", "10minutemail.com",
          "trashmail.com", "maildrop.cc"]:
    add(f"{rnd()}@{d}", "disposable", "disposable", note="disposable domain")

if __name__ == "__main__":
    with open("dataset.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with open("dataset_upload.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["email"])
        w.writerows([[r["email"]] for r in rows if r["scored"] == "yes"])
    print(len(rows), "rows,", sum(r["scored"] == "yes" for r in rows), "scored")
