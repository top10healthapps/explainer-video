"""Video candidates only. API keys are read from the environment, never exported."""

import html
import json
import os
import re
import subprocess
from urllib.parse import urlencode, quote, urlsplit

AGENT = "ExplainerVideo/1.0 (https://github.com/top10healthapps/explainer-video)"
HOSTS = (
    "wikimedia.org",
    "archive.org",
    "nasa.gov",
    "loc.gov",
    "pexels.com",
    "pixabay.com",
    "dvidshub.net",
)


def public_media(url):
    u = urlsplit(url)
    return (
        u.scheme == "https"
        and not u.username
        and u.hostname
        and any(u.hostname == h or u.hostname.endswith("." + h) for h in HOSTS)
    )


def request(url, target=None, limit=8000000):
    if not public_media(url):
        raise ValueError("Unrecognized provider host")
    # Pass URLs via stdin so provider tokens stay out of process listings.
    args = [
        "curl",
        "-q",
        "-fsS",
        "--proto",
        "=https",
        "--proto-redir",
        "=https",
        "--max-time",
        "90" if target else "15",
        "--max-filesize",
        str(limit),
        "-A",
        AGENT,
        "-K",
        "-",
    ]
    if target:
        args.extend(["-o", str(target)])
    for _ in range(5):
        if not public_media(url) or any(ord(c) < 32 or c in '"\\' for c in url):
            raise ValueError("Unsafe provider redirect")
        import tempfile

        with tempfile.TemporaryDirectory() as d:
            header = d + "/headers"
            res = subprocess.run(
                args + ["-D", header],
                input=('url = "' + url + '"\n').encode(),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            if res.returncode:
                raise RuntimeError("HTTP request failed (curl %d)" % res.returncode)
            with open(header, encoding="latin1") as f:
                raw = f.read()
            loc = re.findall(r"(?im)^location: *(.+)$", raw)
            if not loc:
                return None if target else json.loads(res.stdout)
            from urllib.parse import urljoin

            url = urljoin(url, loc[-1].strip())
    raise RuntimeError("Redirect limit")


def api(base, **params):
    return request(base + "?" + urlencode(params))


def item(title, source, url, author="", license="", terms="", height=0):
    def clean(x):
        return html.unescape(re.sub("<[^>]*>", "", str(x))).strip()

    return dict(
        title=clean(title),
        source=source,
        url=url,
        creator=clean(author),
        license=clean(license),
        license_url=terms,
        height=height,
    )


def wikimedia(q, n):
    data = api(
        "https://commons.wikimedia.org/w/api.php",
        action="query",
        format="json",
        generator="search",
        gsrnamespace=6,
        gsrsearch=q + " filetype:video",
        gsrlimit=n,
        prop="imageinfo",
        iiprop="url|size|extmetadata",
    )
    if "error" in data:
        raise RuntimeError(data["error"].get("code", "Commons search failed"))
    for page in data.get("query", {}).get("pages", {}).values():
        x = page["imageinfo"][0]

        def val(k):
            return x["extmetadata"].get(k, {}).get("value", "")

        yield item(
            page["title"],
            x["descriptionurl"],
            x["url"],
            val("Artist"),
            val("LicenseShortName"),
            val("LicenseUrl"),
            x["height"],
        )


def nasa(q, n):
    data = api(
        "https://images-api.nasa.gov/search", q=q, media_type="video", page_size=n
    )
    for x in data["collection"]["items"][:n]:
        m = x["data"][0]
        yield item(
            m["title"],
            "https://images.nasa.gov/details/" + quote(m["nasa_id"]),
            x["href"].replace("http://", "https://"),
            m.get("center", ""),
            "NASA review",
            "https://www.nasa.gov/nasa-brand-center/images-and-media/",
        )


def archive(q, n):
    data = api(
        "https://archive.org/advancedsearch.php",
        q="title:(" + q + ") AND mediatype:movies AND licenseurl:*",
        fl="identifier,title,licenseurl,creator",
        rows=n,
        output="json",
    )
    for x in data["response"]["docs"]:
        id = quote(x["identifier"], safe="")
        yield item(
            x["title"],
            "https://archive.org/details/" + id,
            "https://archive.org/metadata/" + id,
            x.get("creator", ""),
            x.get("licenseurl", ""),
            x.get("licenseurl", ""),
        )


def loc(q, n):
    for x in api("https://www.loc.gov/film-and-videos/", q=q, fo="json", c=n)[
        "results"
    ]:
        yield item(
            x["title"],
            x["url"],
            x["url"].rstrip("/") + "/?fo=json",
            x.get("contributor", ""),
            "Review item rights",
            x["url"],
        )


def pixabay(q, n):
    data = api(
        "https://pixabay.com/api/videos/",
        key=os.environ["PIXABAY_API_KEY"],
        q=q,
        safesearch="true",
        per_page=max(3, n),
    )
    for x in data["hits"][:n]:
        v = next(
            v
            for v in (x["videos"][k] for k in ["large", "medium", "small"])
            if v["url"]
        )
        yield item(
            x["tags"],
            x["pageURL"],
            v["url"],
            x["user"],
            "Pixabay Content License",
            "https://pixabay.com/service/license-summary/",
            v["height"],
        )


def pexels(q, n):
    # Pexels uses an Authorization header instead of a query string.
    from urllib.request import Request, urlopen

    req = Request(
        "https://api.pexels.com/videos/search?" + urlencode(dict(query=q, per_page=n)),
        headers={"Authorization": os.environ["PEXELS_API_KEY"], "User-Agent": AGENT},
    )
    with urlopen(req, timeout=15) as f:
        data = json.load(f)
    for x in data["videos"]:
        v = max(
            (v for v in x["video_files"] if v["file_type"] == "video/mp4"),
            key=lambda v: v["width"] or 0,
        )
        yield item(
            x["url"].split("/")[-2].replace("-", " "),
            x["url"],
            v["link"],
            x["user"]["name"],
            "Pexels License",
            "https://www.pexels.com/license/",
            v["height"],
        )


def dvids(q, n):
    data = api(
        "https://api.dvidshub.net/search",
        q=q,
        type="video",
        max_results=n,
        api_key=os.environ["DVIDS_API_KEY"],
    )
    for x in data["results"]:
        yield item(
            x["title"],
            x["url"],
            x["id"],
            x.get("unit", ""),
            "Review item copyright",
            "https://www.dvidshub.net/about/copyright",
        )


providers = {
    f.__name__: f for f in (wikimedia, nasa, archive, loc, pexels, pixabay, dvids)
}


def resolve(candidate):
    url = candidate["url"]
    src = candidate["provider"]
    if src == "archive":
        data = request(url)
        meta = data["metadata"]
        if meta.get("licenseurl") != candidate["license_url"]:
            raise ValueError("Archive rights metadata changed")
        variants = [
            x
            for x in data["files"]
            if x["name"].lower().endswith(".mp4")
            and 0 < int(x.get("size", 0)) <= 512 * 1024 * 1024
        ]
        best = max(variants, key=lambda f: int(f.get("height") or 0))
        return (
            "https://archive.org/download/"
            + quote(meta["identifier"])
            + "/"
            + quote(best["name"])
        )
    if src == "nasa":
        variants = request(url)
        return next(
            v.replace("http://", "https://")
            for suffix in ("~large.mp4", "~medium.mp4", ".mp4")
            for v in variants
            if v.endswith(suffix)
        )
    if src == "loc":
        return next(
            f["url"]
            for r in request(url)["resources"]
            for group in r.get("files", [])
            for f in group
            if f.get("mimetype") == "video/mp4"
        )
    if src == "dvids":
        result = api(
            "https://api.dvidshub.net/asset",
            id=url,
            api_key=os.environ["DVIDS_API_KEY"],
        )["results"]
        return next(f["src"] for f in result["files"] if ".mp4" in f["src"])
    return url
