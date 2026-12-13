"""Quick checks on the published files. No power-system calculations."""

import re
import shutil
import subprocess
from urllib.parse import unquote, urlsplit

from PIL import Image

from figures import DRAWINGS
from study_data import AUTHOR, DATE, LONG, OUT, ROOT, SHORT, Study, de, require


def public_text(name, content):
    patterns = [
        r"/(?:home|Users|tmp)/",
        r"[A-Za-z]:[\\/]Users[\\/]",
        r"[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}",
        r"-----BEGIN [\w ]*PRIVATE KEY",
        r"\b(?:gh[pousr]_|github_pat_)[a-zA-Z0-9_]{20,}",
    ]
    for pattern in patterns:
        require(
            not re.search(pattern, content),
            f"Review possible private information in {name}",
        )


def check_links(path, body):
    count = 0
    for target in re.findall(r"\]\(([^)]+)\)", body):
        url = urlsplit(target)
        if url.scheme == "https":
            continue
        dest = (path.parent / unquote(url.path)).resolve() if url.path else path
        require(
            not url.scheme
            and not url.netloc
            and dest.is_relative_to(ROOT)
            and dest.exists(),
            f"Broken local link in {path.name}: {target}",
        )
        if url.fragment:
            document = dest.read_text(encoding="utf-8")
            headings = re.findall(r"^#+ (.+)$", document, re.M)
            targets = {s.removesuffix("?").lower().replace(" ", "-") for s in headings}
            require(
                url.fragment in targets,
                f"Missing link target: {target}",
            )
        count += 1
    return count


def pdf_text(tool, *args):
    require(shutil.which(tool), f"Poppler tool required: {tool}")
    return subprocess.check_output([tool, *args], encoding="utf-8")


def check_report(name, d):
    path = OUT / "reports" / name
    info = pdf_text("pdfinfo", path)
    require(
        re.search(r"^Author:\s+" + re.escape(AUTHOR) + r"$", info, re.M),
        f"Wrong author: {name}",
    )
    content = pdf_text("pdftotext", "-layout", path, "-")
    public_text(name, info + content)
    pages = [" ".join(page.split()) for page in content.split("\f") if page.strip()]
    gaps = [d.gap(option) + " ms" for option in "ABC"]
    minima = [de(value) + " ms" for value in d.worst]
    light = d.events.query("event=='violation'")
    pickups = [d.starts(u).iloc[[0, -1]] for u in d.voltages]
    limits = [
        de(d.crossing(1.02, "mv_max").pv_mva, 2),
        de(d.crossing(1, "load_265").pv_mva, 2),
        *(de(rows.iloc[0].pv_mva, 2) for rows in pickups),
    ]
    anchors = (
        [gaps + minima + limits + ["M = 20"]]
        if name == SHORT
        else [
            minima,
            [
                de(d.split.at[d.pv, "initial_265_imax_ka"], 3),
                de(d.earth.ikss_ka, 3),
                de(d.earth.initial_fault_ka, 3),
            ],
            gaps,
            [
                de(d.end_gap) + " ms",
                "maßgebenden Varianten",
                "249 ms",
                f"{de(d.worst.existing)} und {de(d.worst.adapted)} ms",
                de(d.z.ikss_ka.min(), 3),
                de(d.z.ikss_ka.max(), 3),
                de(d.z.initial_fault_ka.max(), 3),
                de(d.lv_z.at[0.7], 1),
                de(d.lv_z.at[1.3], 1),
            ],
            [
                de(d.initial_current, 1) + " A",
                "bei 1,02 pu ohne PV",
                *(d.interval(r.source_pu, r.criterion) for r in light.itertuples()),
            ],
            [
                *minima,
                de(len(d.extra)),
                "Gerätetoleranzen",
                "Dreipoliger Kurzschluss in Abgang B",
                "11,25 MVA",
                "12,25 MVA",
                "0,592 s",
                "5,52 s",
                "Die Öffnung folgt jeweils 80 ms später.",
                *(
                    f"{de(r.source_pu, 2)} {de(r.pv_mva, 2)} {de(r.i_265_a)} "
                    f"{de(r.trip_265_s, 0 if r.trip_265_s >= 100 else 1)}"
                    for rows in pickups
                    for r in rows.itertuples()
                ),
            ],
            [
                "0,50 s",
                de(d.duty_max("cb_270", "ac").maximum, 3),
                de(d.duty_max("cb_270", "peak").maximum, 1),
                de(d.duty_max("bus_39", "peak").maximum, 1),
                de(d.duty_max("bus_39", "energy").maximum, 2),
                de(d.duty_max("cable_60", "energy").maximum, 3),
                de(d.duty_max("bus_39", "energy").limit),
                de(d.duty_max("cable_60", "energy").limit, 1),
            ],
            [
                "Abweichung unter 0,01 %",
                *(f"{de(r.z_ohm, 3)} {de(r.hand_ka, 3)}" for r in d.hand.itertuples()),
            ],
        ]
    )
    require(len(pages) == len(anchors), f"Unexpected page count: {name}")
    for i, (page, expected) in enumerate(zip(pages, anchors, strict=True), 1):
        require(
            page.replace(" ", "").endswith(f"{i}/{len(pages)}"), f"Wrong footer: {name}"
        )
        for item in [AUTHOR, DATE, *expected]:
            require(item in page, f"Missing {item} on page {i} of {name}")


def main():
    d = Study()
    count = 0
    for filename in [
        "README.md",
        "METHODIK.md",
        "THIRD_PARTY.md",
        "data/QUELLEN.md",
        "LICENSE",
    ]:
        path = ROOT / filename
        body = path.read_text(encoding="utf-8")
        public_text(filename, body)
        require(AUTHOR in body, f"Missing author in {filename}")
        count += check_links(path, body)
    for name in DRAWINGS:
        with Image.open(OUT / "figures" / (name + ".png")) as img:
            require(
                img.format == "PNG" and img.width >= 1500 and img.height >= 600,
                f"Invalid image: {name}",
            )
            require(img.info.get("Author") == AUTHOR, f"Wrong author: {name}")
            public_text(name, str(img.info))
            img.verify()
    for name in (SHORT, LONG):
        check_report(name, d)
    print(
        f"OK: {count} local links, {len(DRAWINGS)} figures, 2 reports, document and result checks"
    )


if __name__ == "__main__":
    main()
