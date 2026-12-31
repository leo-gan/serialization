"""Render the link index from data/catalog.yml.

The start page calls hub_page. Run python main.py to rewrite README.md so it matches.
The hub lists Learn, then Serializer Benchmarks, then Kiln, then the GLD
libraries under one heading, with one group per language in alphabetical order.
A Kiln library stays in its language group as well.
The standards page calls standards_table.
A URL must start with https://. A serializer type is schema or schema-less.
A library must name a standard that exists in the catalog.

To add a library, add a catalog entry and run python main.py.
A language that is not already listed also needs an entry in LANGUAGES and LANGUAGE_LABELS.
The start page and the README then list its documentation link.
"""

from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent
CATALOG_PATH = ROOT / "data" / "catalog.yml"

BENCHMARK_FIELDS = ("name", "repository", "site", "dashboard")
STANDARD_FIELDS = ("id", "name", "type")
LIBRARY_FIELDS = ("id", "name", "standard", "language", "repository", "documentation")
LANGUAGES = (
    "mojo",
    "python",
    "rust",
    "c",
    "cpp",
    "typescript",
    "go",
    "java",
    "swift",
    "zig",
    "csharp",
    "php",
    "kotlin",
    "fortran",
    "asm",
    "blood",
    "rattle",
)
SERIALIZER_TYPES = {"schema", "schema-less"}
RETIRED_KEYS = ("measurements", "planned_measurements", "languages")
URL_FIELDS = {
    "benchmark": ("repository", "site", "dashboard"),
    "library": ("repository", "documentation"),
}


def _require(item: dict, fields: tuple[str, ...], label: str) -> None:
    missing = [field for field in fields if item.get(field) in (None, "")]
    if missing:
        joined = ", ".join(missing)
        raise ValueError(f"{label} is missing {joined}")
    unexpected = sorted(set(item) - set(fields))
    if unexpected:
        joined = ", ".join(unexpected)
        raise ValueError(f"{label} has unexpected fields: {joined}")


def _unique(items: list[dict], field: str, label: str) -> None:
    seen: set[str] = set()
    for item in items:
        value = item[field]
        if value in seen:
            raise ValueError(f"Duplicate {label}: {value}")
        seen.add(value)


def _https(url: object, label: str) -> None:
    if not isinstance(url, str) or not url.startswith("https://"):
        raise ValueError(f"{label} must start with https://")


def _load() -> dict:
    with CATALOG_PATH.open(encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    if not isinstance(data, dict):
        raise ValueError("catalog.yml must be a mapping")
    retired = [key for key in RETIRED_KEYS if key in data]
    if retired:
        joined = ", ".join(retired)
        raise ValueError(f"catalog.yml still has {joined}")
    for key in ("benchmark", "standards", "libraries"):
        if key not in data:
            raise ValueError(f"catalog.yml is missing {key}")

    benchmark = data["benchmark"]
    standards = data["standards"]
    libraries = data["libraries"]
    if not isinstance(benchmark, dict):
        raise ValueError("benchmark must be a mapping")
    if not isinstance(standards, list) or not isinstance(libraries, list):
        raise ValueError("standards and libraries must be lists")

    _require(benchmark, BENCHMARK_FIELDS, "benchmark")
    for field in URL_FIELDS["benchmark"]:
        _https(benchmark[field], f"benchmark.{field}")

    for index, standard in enumerate(standards):
        label = f"standards[{index}]"
        if not isinstance(standard, dict):
            raise ValueError(f"{label} must be a mapping")
        _require(standard, STANDARD_FIELDS, label)
        if standard["type"] not in SERIALIZER_TYPES:
            raise ValueError(f"{standard['id']} type must be schema or schema-less")
    _unique(standards, "id", "standard id")

    standard_ids = {item["id"] for item in standards}
    for index, library in enumerate(libraries):
        label = f"libraries[{index}]"
        if not isinstance(library, dict):
            raise ValueError(f"{label} must be a mapping")
        _require(library, LIBRARY_FIELDS, label)
        if library["standard"] not in standard_ids:
            raise ValueError(f"{library['id']} names an unknown standard")
        for field in URL_FIELDS["library"]:
            _https(library[field], f"{library['id']}.{field}")
        if library["language"] not in LANGUAGES:
            raise ValueError(f"{library['id']} has unknown language {library['language']}")
    _unique(libraries, "id", "library id")

    return data


# The visible label is Learn. The address is the Serialization 101 course.
PERSPECTIVES = (
    ("History", "theory/101/historical_perspective/"),
    ("Data science", "theory/101/data_science_perspective/"),
    ("Engineering", "theory/101/engineer_perspective/"),
)
# The Kiln name links to the specification. The phrase after it is the description.
KILN_SPEC = "https://leo-gan.github.io/gld-kiln/spec/"
KILN_SUFFIX = " - serialization standard for AI/ML and Web"
# The count is the README summary. It is not a total computed from the catalog.
BENCHMARK_SUFFIX = " for 16 languages, ~30 standards, ~400 serializers, Compliance tests"
GLD_GROUP = "GLD serializers - cover missed standards and Kiln"


def _cell(text: str) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ").strip()


def _named_link(label: str, url: str, *, nowrap: bool = False) -> str:
    link = f"[{_cell(label)}]({url})"
    # The class exists only on the start page. The README stays plain Markdown.
    if nowrap:
        return link + "{: .hub-name}"
    return link


# The GLD heading already says these are serializers, so each language is only its name.
LANGUAGE_LABELS = {
    "mojo": "Mojo",
    "python": "Python",
    "rust": "Rust",
    "c": "C",
    "cpp": "C++",
    "typescript": "TypeScript",
    "go": "Go",
    "java": "Java",
    "swift": "Swift",
    "zig": "Zig",
    "csharp": "C#",
    "php": "PHP",
    "kotlin": "Kotlin",
    "fortran": "Fortran",
    "asm": "Assembly",
    "blood": "Blood",
    "rattle": "Rattle",
}


def _language_sort_key(language: str) -> str:
    return LANGUAGE_LABELS[language].casefold()


def _library_links(libraries: list[dict], separator: str, *, page: bool) -> str:
    return separator.join(
        _named_link(library["name"], library["documentation"], nowrap=page)
        for library in libraries
    )


def hub_markdown(benchmark: dict, libraries: list[dict], *, page: bool = False) -> str:
    """Return the README, or the start page when page is true.

    Link to documentation only. Each docs site links to its repository.
    Order is Learn, Serializer Benchmarks, Kiln, then language groups from
    A to Z under one GLD heading. A Kiln library stays in its language group
    as well.
    The page drops the colon after each group and Learn. The badge already
    separates each label from the links that follow.
    """
    site = benchmark["site"].rstrip("/")
    # The space before the dot does not break, so a wrapped line does not start with "·".
    separator = "\u00a0· "
    perspectives = separator.join(
        _named_link(label, f"{site}/{path}") for label, path in PERSPECTIVES
    )
    course = _named_link("Learn", f"{site}/theory/101/")
    colon = "" if page else ":"
    lines = [
        "# Serialization",
        "",
        f"- **{course}**{colon} {perspectives}",
        f"- **{_named_link('Serializer Benchmarks', benchmark['site'])}**{BENCHMARK_SUFFIX}",
    ]
    kiln = [library for library in libraries if library["standard"] == "kiln"]
    kiln.sort(key=lambda library: (_language_sort_key(library["language"]), library["name"]))
    if kiln:
        kiln_name = _named_link("Kiln", KILN_SPEC)
        # The colon follows the description, so the page keeps it. Dropping it would join the description to the first library.
        lines.append(
            f"- **{kiln_name}**{KILN_SUFFIX}: {_library_links(kiln, separator, page=page)}"
        )
    grouped = []
    for language in sorted(LANGUAGES, key=_language_sort_key):
        group = [library for library in libraries if library["language"] == language]
        if group:
            grouped.append((language, group))
    if grouped:
        # The README keeps this colon inside the heading. The page chip omits it.
        gld_heading = f"**{GLD_GROUP}**" if page else f"**{GLD_GROUP}:**"
        lines.append(f"- {gld_heading}")
        for language, group in grouped:
            lines.append(
                f"    - **{LANGUAGE_LABELS[language]}**{colon} "
                f"{_library_links(group, separator, page=page)}"
            )
    lines.append("")
    return "\n".join(lines)


def define_env(env) -> None:
    catalog = _load()
    benchmark = catalog["benchmark"]
    standards = catalog["standards"]
    libraries = catalog["libraries"]

    expected = hub_markdown(benchmark, libraries)
    readme = ROOT / "README.md"
    actual = readme.read_text(encoding="utf-8")
    if actual != expected:
        raise ValueError(
            "README.md does not match data/catalog.yml. Run python main.py to rewrite it."
        )

    @env.macro
    def hub_page() -> str:
        return hub_markdown(benchmark, libraries, page=True)

    @env.macro
    def standards_table() -> str:
        rows = ["| Standard | Type |", "| --- | --- |"]
        for item in standards:
            rows.append(f"| {_cell(item['name'])} | {_cell(item['type'])} |")
        return "\n".join(rows)


def main() -> None:
    catalog = _load()
    text = hub_markdown(catalog["benchmark"], catalog["libraries"])
    (ROOT / "README.md").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
