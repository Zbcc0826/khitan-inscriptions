"""The only downloader. Opt in by group. No cookies, no credentials and no URL from a user record."""

import subprocess
import urllib.parse
import urllib.request
from pathlib import Path

from . import __version__
from .core import CORPUS, DATA, SOURCES, atomic, read, require, sha


def selected(group):
    if group == "ling":
        return read(DATA / "studies/ling/inputs.tsv")
    if group == "gather-scan":
        return selected("gather") + read(DATA / "studies/gather/extra.tsv")
    if group == "gather":
        return read(DATA / "studies/gather/inputs.tsv")
    if group == "shape":
        return [dict(r, id=r["name"]) for r in read(DATA / "studies/shape/inputs.tsv")]
    entries = [r for r in read(CORPUS / "sources.lock.tsv") if r["group"] == group]
    require(entries, f"Unknown source group: {group}")
    return entries


def checked(entry, folder=SOURCES):
    require(Path(entry["name"]).name == entry["name"], "bad source name")
    path = Path(folder) / entry["name"]
    require(path.is_file(), f"Missing {path} — provide this edition from {entry['url']}")
    require(
        path.stat().st_size == int(entry["bytes"]) and sha(path) == entry["sha256"],
        f"{path.name} differs from the locked source. Do not overwrite a different edition.",
    )
    return path


def check_group(group, folder=SOURCES):
    return {r["id"]: checked(r, folder) for r in selected(group)}


HOSTS = {
    "raw.githubusercontent.com",
    "altaica.c4.starlingdb.org",
    "journal.num.edu.mn",
    "real.mtak.hu",
    "ir.library.osaka-u.ac.jp",
    "www.unicode.org",
    "konfuciuszintezet.hu",
    "www.qiwentop.com",
    "img.toyobunko-lab.jp",
    "www.babelstone.co.uk",
}


def permitted(url):
    parsed = urllib.parse.urlparse(url)
    require(
        parsed.scheme == "https"
        and parsed.hostname in HOSTS
        and not parsed.username
        and not parsed.password
        and parsed.port in (None, 443),
        f"Unlisted source host. Please supply a local copy: {url}",
    )


class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        permitted(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(group, folder=SOURCES, curl=False):
    results = []
    for r in selected(group):
        permitted(r["url"])
        name = r["name"]
        require(Path(name).name == name, "bad source name")
        path = Path(folder) / name
        if not path.exists():
            expected = int(r["bytes"])
            require(0 < expected <= 100_000_000, "bad file size")
            request = urllib.request.Request(
                r["url"], headers={"User-Agent": f"khitan-inscriptions/{__version__}"}
            )
            with atomic(path) as new:
                if curl:
                    # Useful on installations where Python cannot use the system CA store.
                    # No curlrc, no redirects, no HTTP downgrade or TLS bypass.
                    subprocess.run(
                        [
                            "curl",
                            "-q",
                            "-fsS",
                            "--proto",
                            "=https",
                            "--compressed",
                            "--retry",
                            "1",
                            "--max-time",
                            "600",
                            "--max-filesize",
                            str(expected),
                            "-o",
                            str(new),
                            "--",
                            r["url"],
                        ],
                        check=True,
                    )
                    total = new.stat().st_size
                else:
                    with (
                        urllib.request.build_opener(Redirect()).open(request, timeout=90) as src,
                        new.open("wb") as dest,
                    ):
                        total = 0
                        for chunk in iter(lambda: src.read(131072), b""):
                            total += len(chunk)
                            require(total <= expected, f"unexpected file size for {name}")
                            dest.write(chunk)
                require(
                    total == expected and sha(new) == r["sha256"],
                    f"Changed or incomplete {name}. Check the source group manifest",
                )
        checked(r, folder)
        results.append(name)
    return results
