"""Offline validation suite for pylon-runtime-docs.

Validates YAML syntax, OpenAPI 3.1 structure and internal $ref resolution,
OpenShift restricted-v2 security fields, Markdown internal links, file line
limits, required official references, and prohibited content hygiene.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Iterator

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
MAX_LINES = 600
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".venv", "venv"}

REQUIRED_FILES = [
    "README.md",
    "LICENSE",
    "SECURITY.md",
    "CONTRIBUTING.md",
    ".gitignore",
    ".github/workflows/ci.yml",
    "docs/architecture.md",
    "docs/openshift-deployment.md",
    "docs/security-model.md",
    "deploy/openshift/deployment.yaml",
    "deploy/openshift/service.yaml",
    "deploy/openshift/networkpolicy.yaml",
    "deploy/openshift/kustomization.yaml",
    "openapi/pylon-inference-v1.yaml",
    "tests/test_docs_and_manifests.py",
]

# Patterns are assembled from segments so this test file contains no raw hits.
FORBIDDEN_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("business_term_1", re.compile("da" + "pp", re.IGNORECASE)),
    ("business_term_2", re.compile("wal" + "let", re.IGNORECASE)),
    ("business_term_3", re.compile("with" + "draw", re.IGNORECASE)),
    ("business_term_4", re.compile("sta" + "king", re.IGNORECASE)),
    ("business_term_5", re.compile("divi" + "dends", re.IGNORECASE)),
    ("business_term_6", re.compile("refe" + "rral", re.IGNORECASE)),
    ("legacy_brand_ascii", re.compile(r"(?<![A-Za-z0-9])" + "hu" + "hu" + r"b?(?![A-Za-z0-9])", re.IGNORECASE)),
    ("legacy_brand_cjk", re.compile("\u547c" + "\u547c")),
    ("isolated_brand", re.compile("token" + r"\s*" + "plus", re.IGNORECASE)),
    ("crypto_term_1", re.compile("air" + "drop", re.IGNORECASE)),
    ("crypto_term_2", re.compile("token" + "omics", re.IGNORECASE)),
    ("crypto_term_3", re.compile(r"\b" + "web" + "3" + r"\b", re.IGNORECASE)),
    ("legacy_hex_1", re.compile("0x4ce" + "320", re.IGNORECASE)),
    ("legacy_hex_2", re.compile("0x853" + "02", re.IGNORECASE)),
    ("legacy_id", re.compile(r"(?<!\d)" + "1928" + "6734" + r"(?!\d)")),
    ("restricted_tld", re.compile(r"\." + "net" + r"(?![A-Za-z0-9])", re.IGNORECASE)),
    ("real_ip_prefix_1", re.compile(r"(?<!\d)" + "51" + r"\." + "79" + r"\.")),
    ("real_ip_prefix_2", re.compile(r"(?<!\d)" + "54" + r"\." + "179" + r"\.")),
    ("real_ip_prefix_3", re.compile(r"(?<!\d)" + "15" + r"\." + "235" + r"\.")),
    ("real_ip_prefix_4", re.compile(r"(?<!\d)" + "100" + r"\.")),
    ("local_abs_path", re.compile("/" + "work" + "space" + "/")),
    ("promise_phrase_1", re.compile("guaran" + r"teed\s+(?:return|yield|profit)", re.IGNORECASE)),
    ("promise_phrase_2", re.compile("risk" + r"[-\s]*" + "free", re.IGNORECASE)),
    ("placeholder_tag", re.compile(r"\[" + "INSERT_")),
    ("template_residual", re.compile("sui" + r"\.io|" + "mys" + "ten|" + "wal" + "rus|" + "deep" + "book", re.IGNORECASE)),
    ("cliche_phrase", re.compile("delve" + r"\s+into|" + "game-" + "changer|" + "revolu" + "tionary|" + "unlock" + r"\s+the\s+future", re.IGNORECASE)),
    ("cjk_char", re.compile(r"[\u4e00-\u9fff]")),
]

FENCE_RE = re.compile(r"^\s*(```|~~~)")
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")


def _iter_repo_files() -> Iterator[Path]:
    for path in sorted(REPO_ROOT.rglob("*")):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(REPO_ROOT).parts):
            continue
        yield path


def _load_yaml_docs(path: Path) -> list[dict[str, Any]]:
    raw = path.read_text(encoding="utf-8")
    docs = [doc for doc in yaml.safe_load_all(raw) if doc is not None]
    assert docs, f"Empty YAML file: {path.relative_to(REPO_ROOT)}"
    for doc in docs:
        assert isinstance(doc, dict), f"Top-level YAML must be a mapping: {path.relative_to(REPO_ROOT)}"
    return docs


def _iter_refs(obj: Any) -> Iterator[str]:
    if isinstance(obj, dict):
        if "$ref" in obj and isinstance(obj["$ref"], str):
            yield obj["$ref"]
        for value in obj.values():
            yield from _iter_refs(value)
    elif isinstance(obj, list):
        for item in obj:
            yield from _iter_refs(item)


def _resolve_pointer(doc: dict[str, Any], pointer: str) -> Any:
    assert pointer.startswith("#/"), f"External or unsupported $ref: {pointer}"
    node: Any = doc
    for part in pointer[2:].split("/"):
        key = part.replace("~1", "/").replace("~0", "~")
        assert isinstance(node, dict) and key in node, f"Unresolved $ref: {pointer}"
        node = node[key]
    return node


def _strip_fences(text: str) -> list[str]:
    lines: list[str] = []
    in_fence = False
    for line in text.splitlines():
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if not in_fence:
            lines.append(line)
    return lines


def _slugify(title: str) -> str:
    slug = re.sub(r"`([^`]*)`", r"\1", title.strip().lower())
    slug = re.sub(r"[^a-z0-9\s-]", "", slug)
    return re.sub(r"\s+", "-", slug).strip("-")


def _heading_slugs(md_path: Path) -> set[str]:
    slugs: set[str] = set()
    for line in _strip_fences(md_path.read_text(encoding="utf-8")):
        match = HEADING_RE.match(line)
        if match:
            slugs.add(_slugify(match.group(2)))
    return slugs


def test_required_files_and_license() -> None:
    missing = [rel for rel in REQUIRED_FILES if not (REPO_ROOT / rel).is_file()]
    assert not missing, f"Missing required files: {missing}"
    license_text = (REPO_ROOT / "LICENSE").read_text(encoding="utf-8")
    assert "Apache License" in license_text and "Version 2.0, January 2004" in license_text


def test_all_yaml_files_parse() -> None:
    yaml_files = [p for p in _iter_repo_files() if p.suffix.lower() in {".yaml", ".yml"}]
    assert len(yaml_files) >= 6
    for path in yaml_files:
        _load_yaml_docs(path)


def test_openapi_spec_structure_and_refs() -> None:
    spec_path = REPO_ROOT / "openapi/pylon-inference-v1.yaml"
    spec = _load_yaml_docs(spec_path)[0]
    assert str(spec.get("openapi", "")).startswith("3.1.")
    assert spec["info"]["license"]["name"] == "Apache-2.0"

    paths = spec["paths"]
    for route, method in [
        ("/healthz", "get"),
        ("/v1/models", "get"),
        ("/v1/chat/completions", "post"),
    ]:
        assert route in paths, f"Missing OpenAPI route: {route}"
        assert method in paths[route], f"Missing method {method.upper()} on {route}"
        assert paths[route][method].get("responses"), f"Missing responses for {method.upper()} {route}"

    assert paths["/healthz"]["get"].get("security") == []
    assert "bearerAuth" in spec["components"]["securitySchemes"]

    refs = list(_iter_refs(spec))
    assert refs, "Expected internal $ref definitions in OpenAPI spec"
    for ref in refs:
        _resolve_pointer(spec, ref)


def test_openshift_manifests_security_invariants() -> None:
    deploy = _load_yaml_docs(REPO_ROOT / "deploy/openshift/deployment.yaml")[0]
    service = _load_yaml_docs(REPO_ROOT / "deploy/openshift/service.yaml")[0]
    netpol = _load_yaml_docs(REPO_ROOT / "deploy/openshift/networkpolicy.yaml")[0]
    kustom = _load_yaml_docs(REPO_ROOT / "deploy/openshift/kustomization.yaml")[0]

    assert deploy["kind"] == "Deployment"
    pod_spec = deploy["spec"]["template"]["spec"]
    pod_sc = pod_spec["securityContext"]
    assert pod_spec.get("automountServiceAccountToken") is False
    assert pod_sc.get("runAsNonRoot") is True
    assert "runAsUser" not in pod_sc
    assert pod_sc["seccompProfile"]["type"] == "RuntimeDefault"

    containers = pod_spec["containers"]
    assert len(containers) >= 1
    for c in containers:
        sc = c["securityContext"]
        assert sc.get("runAsNonRoot") is True
        assert sc.get("allowPrivilegeEscalation") is False
        assert sc.get("readOnlyRootFilesystem") is True
        assert sc.get("privileged") is not True
        assert "runAsUser" not in sc
        assert "ALL" in sc["capabilities"]["drop"]
        assert sc["seccompProfile"]["type"] == "RuntimeDefault"
        assert c["resources"]["requests"] and c["resources"]["limits"]
        for probe in ("startupProbe", "readinessProbe", "livenessProbe"):
            assert probe in c, f"Missing {probe} on container {c['name']}"

    pod_labels = deploy["spec"]["template"]["metadata"]["labels"]
    svc_selector = service["spec"]["selector"]
    assert service["spec"]["type"] == "ClusterIP"
    assert all(pod_labels.get(k) == v for k, v in svc_selector.items())

    assert set(netpol["spec"]["policyTypes"]) == {"Ingress", "Egress"}
    assert netpol["spec"].get("ingress") and netpol["spec"].get("egress")
    np_selector = netpol["spec"]["podSelector"]["matchLabels"]
    assert all(pod_labels.get(k) == v for k, v in np_selector.items())

    expected_resources = {"deployment.yaml", "service.yaml", "networkpolicy.yaml"}
    assert expected_resources.issubset(set(kustom["resources"]))
    for res in kustom["resources"]:
        assert (REPO_ROOT / "deploy/openshift" / res).is_file()


def test_ci_workflow_minimal_permissions() -> None:
    ci = _load_yaml_docs(REPO_ROOT / ".github/workflows/ci.yml")[0]
    assert ci.get("permissions") == {"contents": "read"}
    raw = (REPO_ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "pytest" in raw and "tests/test_docs_and_manifests.py" in raw


def test_line_limits_and_content_hygiene() -> None:
    violations: list[str] = []
    for path in _iter_repo_files():
        rel = path.relative_to(REPO_ROOT).as_posix()
        text = path.read_text(encoding="utf-8")
        line_count = len(text.splitlines())
        assert line_count <= MAX_LINES, f"{rel} exceeds {MAX_LINES} lines ({line_count})"
        for label, pattern in FORBIDDEN_PATTERNS:
            match = pattern.search(text)
            if match:
                violations.append(f"{rel}: matched {label} ({match.group(0)!r})")
    assert not violations, "Hygiene violations found:\n" + "\n".join(violations)


def test_markdown_internal_links() -> None:
    broken: list[str] = []
    for md_path in [p for p in _iter_repo_files() if p.suffix.lower() == ".md"]:
        rel = md_path.relative_to(REPO_ROOT).as_posix()
        for line in _strip_fences(md_path.read_text(encoding="utf-8")):
            for raw_target in LINK_RE.findall(line):
                target = raw_target.strip().split()[0]
                if target.startswith(("http://", "https://", "mailto:")):
                    continue
                path_part, _, frag = target.partition("#")
                dest = (md_path.parent / path_part).resolve() if path_part else md_path.resolve()
                if not dest.exists():
                    broken.append(f"{rel} -> {target} (missing path)")
                elif frag and dest.suffix.lower() == ".md" and frag not in _heading_slugs(dest):
                    broken.append(f"{rel} -> {target} (missing heading #{frag})")
    assert not broken, "Broken internal Markdown links:\n" + "\n".join(broken)


def test_readme_official_references_and_verify_isolation() -> None:
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    verify_host = "pyloncompute" + ".com"
    required_snippets = [
        "https://pyloncompute.us",
        "#20913675",
        "https://catalog.redhat.com/en/software/applications/detail/6b168d5dcb9c2b9959e2d1fe",
        "#30000036684",
        "https://www.intel.com/content/www/us/en/partner/showcase/storefront/a5Scv000000AVybEAG/pylon-compute.html",
        f"https://{verify_host}/verify/",
        "https://github.com/pylon-compute",
    ]
    for snippet in required_snippets:
        assert snippet in readme, f"README.md missing official reference: {snippet}"

    for path in _iter_repo_files():
        rel = path.relative_to(REPO_ROOT).as_posix()
        if rel == "README.md":
            continue
        assert verify_host not in path.read_text(encoding="utf-8").lower(), f"Unexpected cross-domain ref in {rel}"
