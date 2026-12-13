"""Recalculate the tables, figures, reports and repository overview."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kurzschluss import faults, sensitivity, study  # noqa: E402
import presentation  # noqa: E402
import verify_delivery  # noqa: E402


if __name__ == "__main__":
    faults.main()
    study.main()
    sensitivity.main()
    presentation.main()
    verify_delivery.main()
