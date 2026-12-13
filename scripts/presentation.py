"""Build figures and German PDF reports from CSV."""

import figures
import reports
from study_data import Study


def main():
    d = Study()
    figures.style()
    figures.render(d)
    reports.render(d)


if __name__ == "__main__":
    main()
