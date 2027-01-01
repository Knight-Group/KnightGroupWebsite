#!/usr/bin/env python3
"""Guard public HTML against self-licensing or regulated plumbing/electrical claims.

Policy (AGENTS.md §2.6 & BBB Gate 2 cure): Knight Group Handyman Services LLC is
'experienced, registered and insured' operating strictly within Florida's non-permitted
<$2,500 handyman scope (F.S. 489.103(9) & 489.117(4)(a)1). Never claim or imply
licensed plumbing, electrical, HVAC, roofing, or GC contracting.
"""

from __future__ import annotations

import runpy
from pathlib import Path


def main() -> int:
    print(
        "Verifying public HTML has zero self-licensing or regulated plumbing/electrical "
        "titles, H1s, or credential claims."
    )
    result = runpy.run_path(str(Path(__file__).with_name("verify-licensed-wording.py")))
    return int(result.get("main", lambda: 0)())


if __name__ == "__main__":
    raise SystemExit(main())
