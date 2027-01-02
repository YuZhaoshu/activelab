# Policy pull request

**Preview only.** Once submissions open, target `YuZhaoshu/activelab:participant-sdk`. Start from that branch. Add one new directory per version.

```text
policy/<team_id>/<version>/
  policy.py
  src/
  requirements.txt  or  environment.yml
  README.md
```

Keep all source files byte-identical to the SDK package. Describe installation, model initialization, action conversion, dependencies and licenses in your README. Put only public details in the PR. Send the repository ID, paths and credentials-free access details privately through Eval.

## PR description

Copy the following fields and replace the placeholders. The SHA-256 is the `archive_sha256` in `recheck.json`.

```text
Team ID / model / version:
Adapter and method:
SDK self-check and archive recheck (verdict, counts):
Archive SHA-256:
Dependencies and licenses:
```

Include this download example, with variables left unexpanded. The organizers use their own authenticated client and the pinned values from Eval.

```python
import os
from huggingface_hub import hf_hub_download

for path in ("ARCHIVE_PATH", "RECHECK_PATH"):
    hf_hub_download(repo_id=os.environ["HF_REPO_ID"], revision=os.environ["HF_REVISION"],
                    filename=os.environ[path], local_dir="delivery", token=True)
```
