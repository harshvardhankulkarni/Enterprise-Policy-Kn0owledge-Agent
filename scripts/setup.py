"""Private setup scaffolding and structural validation; never calls Zoho."""

import argparse
import csv
import io
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path, PureWindowsPath


ROOT = Path(__file__).resolve().parents[1]
CONFIG_TEMPLATE = "templates/automation/setup.example.json"
REQUIRED_TEXT = (
    "company.legal_name", "company.short_name", "company.data_center",
    "contacts.hr_contact", "contacts.content_owner", "contacts.technical_owner",
    "contacts.folder_owner_account", "policies.source_description",
    "scope.audience", "scope.answer_language", "agent.name", "agent.folder_name",
)
MARKERS = re.compile(r"\{\{|\}\}|<!--|\b(?:UNKNOWN|TBD)\b")
ENUMS = {
    "execution.mode": {"prepare", "assisted", "connected"},
    "scope.cliq_access_level": {"Personal", "Team", "Organization"},
    "agent.sync_frequency": {"daily", "weekly", "monthly"},
}


class SetupError(Exception):
    """Operational failure whose message contains no company data."""


def git(root, *args):
    try:
        return subprocess.run(
            ["git", "-C", str(root), *args], capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=15,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise SetupError("Git is unavailable or timed out; use the manual private-directory workflow.") from exc


def private_path(root, relative):
    """Reject traversal and redirected local files, including Windows junctions."""
    if Path(relative).is_absolute() or PureWindowsPath(relative).drive:
        raise SetupError("Private output paths must be relative to local/.")
    if ".." in Path(relative).parts or "\\" in relative:
        raise SetupError("Private output paths must not traverse directories.")
    base = root.resolve() / "local"
    path = base / relative
    if path.resolve() != path.absolute():
        raise SetupError("A local path is redirected by a symlink or junction; use an ordinary private directory.")
    return path


def check_privacy(root):
    top = git(root, "rev-parse", "--show-toplevel")
    if top.returncode or Path(top.stdout.strip()).resolve() != root.resolve():
        raise SetupError("Run this helper from a Git checkout of this repository; see the manual workflow otherwise.")
    private_path(root, "")
    tracked = git(root, "ls-files", "--", "local")
    if tracked.returncode or tracked.stdout.strip():
        raise SetupError("local/ contains tracked files or cannot be checked. Resolve tracking before writing private data.")
    ignored = git(root, "check-ignore", "-q", "--", "local/.privacy-probe")
    if ignored.returncode != 0:
        raise SetupError("local/ is not ignored by Git. Restore its ignore rule before continuing.")


def check_output(root, relative):
    path = private_path(root, relative)
    ignored = git(root, "check-ignore", "-q", "--", "local/" + relative)
    if ignored.returncode != 0:
        raise SetupError("A required local output is not ignored by Git; correct ignore rules before continuing.")
    return path


def read_text(path):
    return path.read_text(encoding="utf-8-sig")


def initialize(root):
    check_privacy(root)
    sources = {
        "setup.json": CONFIG_TEMPLATE,
        "setup-session.md": "templates/automation/setup-session.md",
        "deployment-record.md": "templates/deployment-record.md",
        "intake/company-profile.md": "templates/intake/company-profile.md",
        "intake/policy-inventory.csv": "templates/intake/policy-inventory.csv",
        "policy-register.csv": "templates/policy-register.csv",
        "tests/test-questions.csv": "templates/test-questions.csv",
    }
    payloads = {}
    for dest, source in sources.items():
        check_output(root, dest)
        text = read_text(root / source)
        if dest in {"intake/policy-inventory.csv", "policy-register.csv"}:
            # Examples are deliberately not promoted into actual company inputs.
            text = text.splitlines()[0] + "\n"
        payloads[dest] = text
    for directory in ("intake", "policies", "agent", "tests"):
        check_output(root, directory + "/.privacy-probe")
    # Inspect existing descendants before creating anything; never follow redirects.
    local = root / "local"
    if local.exists():
        for path in local.rglob("*"):
            private_path(root, path.relative_to(local).as_posix())
    created, preserved = [], []
    for directory in ("intake", "policies", "agent", "tests"):
        private_path(root, directory).mkdir(parents=True, exist_ok=True)
    for dest, text in payloads.items():
        path = check_output(root, dest)
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with path.open("x", encoding="utf-8", newline="\n") as handle:
                handle.write(text)
            created.append("local/" + dest)
        except FileExistsError:
            if not path.is_file():
                raise SetupError("An expected private file is a directory; correct the local layout.")
            preserved.append("local/" + dest)
    return {"ok": True, "action": "init", "created": created, "preserved": preserved,
            "next": "Fill local/setup.json and the real policy inventory; then validate --stage intake."}


def get_field(config, field):
    value = config
    for part in field.split("."):
        if not isinstance(value, dict):
            return None
        value = value.get(part)
    return value


def complete_text(value):
    return (isinstance(value, str) and bool(value.strip())
            and value.strip().upper() not in {"UNKNOWN", "TBD", "TODO", "NULL"}
            and not MARKERS.search(value))


def validate(root, stage):
    check_privacy(root)
    errors = []

    def error(code, path, message):
        errors.append({"code": code, "path": path, "message": message})

    def load(relative):
        path = check_output(root, relative)
        if not path.is_file():
            error("missing_file", "local/" + relative, "Create the required private file; init creates intake scaffolding.")
            return None
        try:
            return read_text(path)
        except (UnicodeError, OSError):
            error("unreadable_file", "local/" + relative, "Use a readable UTF-8 text file.")
            return None

    raw = load("setup.json")
    config = None
    parsed = False
    if raw is not None:
        try:
            config = json.loads(raw)
            parsed = True
        except json.JSONDecodeError:
            error("invalid_json", "local/setup.json", "Use valid JSON with null for unknown values.")
    template = json.loads(read_text(root / CONFIG_TEMPLATE))

    def shape(value, model, path):
        if not isinstance(value, dict):
            error("invalid_type", path, "Expected an object matching setup.example.json.")
            return
        if set(value) - set(model):
            error("unknown_fields", path, "Remove fields not defined in setup.example.json; keep decisions in session notes and secrets in the client secret store.")
        for key, expected in model.items():
            field = path + "." + key
            if key not in value:
                error("missing_field", field, "Restore this field from setup.example.json.")
                continue
            actual = value[key]
            if isinstance(expected, dict):
                shape(actual, expected, field)
            elif expected is None:
                if actual is not None and not isinstance(actual, str):
                    error("invalid_type", field, "Expected a string or null.")
            elif type(actual) is not type(expected):
                error("invalid_type", field, "Use the JSON type shown in setup.example.json.")
            elif isinstance(expected, list) and not all(complete_text(item) for item in actual):
                error("invalid_list", field, "Each list entry must be nonempty confirmed text.")

    if parsed:
        shape(config, template, "setup")
        if get_field(config, "schema_version") != 1 or type(get_field(config, "schema_version")) is not int:
            error("schema_version", "setup.schema_version", "Only schema_version 1 is supported.")
        if get_field(config, "intake_confirmed") is not True:
            error("unconfirmed_intake", "setup.intake_confirmed", "Have the user confirm recorded facts and defaults before setting true; this is not deployment approval.")
        for field in REQUIRED_TEXT:
            if not complete_text(get_field(config, field)):
                error("required_value", "setup." + field, "Collect and confirm this value; do not guess.")
        for field, options in ENUMS.items():
            value = get_field(config, field)
            if not isinstance(value, str) or value not in options:
                error("invalid_choice", "setup." + field, "Choose one of: " + ", ".join(sorted(options)) + ".")
        topics = get_field(config, "scope.forbidden_topics")
        if not isinstance(topics, list) or not topics:
            error("required_topics", "setup.scope.forbidden_topics", "Record at least one confirmed restriction.")

    def csv_rows(relative, template_relative):
        content = load(relative)
        if content is None:
            return []
        expected = next(csv.reader(io.StringIO(read_text(root / template_relative))))
        try:
            rows = list(csv.reader(io.StringIO(content), strict=True))
        except csv.Error:
            error("invalid_csv", "local/" + relative, "Use a valid CSV with the template headers.")
            return []
        if not rows or rows[0] != expected:
            error("csv_headers", "local/" + relative, "Use exactly the template's header names and order.")
            return []
        if any(len(row) != len(expected) for row in rows[1:]):
            error("csv_columns", "local/" + relative, "Each row must match the header width; quote values containing commas.")
            return []
        return [dict(zip(expected, row)) for row in rows[1:]]

    inventory = csv_rows("intake/policy-inventory.csv", "templates/intake/policy-inventory.csv")
    if not inventory:
        error("empty_inventory", "local/intake/policy-inventory.csv", "Add at least one actual approved policy; do not use example rows.")
    filenames = set()
    titles = set()
    for index, row in enumerate(inventory, 2):
        row_path = "local/intake/policy-inventory.csv:row" + str(index)
        for field in ("policy_title", "current_version", "owner", "applies_to", "source_location", "source_format"):
            if not complete_text(row[field]):
                error("required_value", row_path + "." + field, "Confirm this policy detail with HR.")
        if row["is_latest_approved"].strip().casefold() != "yes":
            error("unapproved_policy", row_path + ".is_latest_approved", "HR must confirm the latest approved version; record Yes only with evidence.")
        if stage == "prepared" and row["confidential_sections_removed"].strip().casefold() not in {"yes", "n/a"}:
            error("redaction_review", row_path + ".confidential_sections_removed", "Review redactions and record Yes or N/A, with evidence in the deployment record.")
        for date_format in ("%Y-%m-%d", "%d.%m.%Y"):
            try:
                datetime.strptime(row["effective_date"].strip(), date_format)
                break
            except ValueError:
                pass
        else:
            error("invalid_date", row_path + ".effective_date", "Use a real date in YYYY-MM-DD or DD.MM.YYYY format.")
        name = row["workdrive_file_name"]
        if (not complete_text(name) or not name.lower().endswith(".md")
                or re.search(r'[<>:"/\\|?*\x00-\x1f]', name)
                or name != name.strip() or name.startswith(".")
                or PureWindowsPath(name).is_reserved()):
            error("unsafe_filename", row_path + ".workdrive_file_name", "Use a simple Markdown filename without directory components or reserved characters.")
            continue
        key = name.casefold()
        title = row["policy_title"].strip().casefold()
        if key in filenames or key == "company profile.md" or title in titles:
            error("duplicate_policy", row_path, "Use unique titles and filenames; Company Profile.md is reserved for the profile.")
        filenames.add(key)
        titles.add(title)

    if stage == "prepared":
        expected = filenames | {"company profile.md"}
        directory = check_output(root, "policies")
        actual = {}
        if directory.is_dir():
            for path in directory.iterdir():
                relative = path.relative_to(root / "local").as_posix()
                path = check_output(root, relative)
                if not path.is_file() or path.suffix.lower() != ".md":
                    error("unexpected_upload", "local/policies", "Keep only approved Markdown upload files here; remove subdirectories and other artifacts.")
                    continue
                key = path.name.casefold()
                if key in actual:
                    error("duplicate_upload", "local/policies", "Filenames must be unique ignoring case.")
                actual[key] = relative
        if set(actual) != expected:
            error("upload_inventory", "local/policies", "Files must match inventory filenames exactly (ignoring case), plus Company Profile.md; no extra files.")
        for relative in actual.values():
            content = load(relative)
            if content is not None and (not content.strip() or MARKERS.search(content)):
                error("unfinished_upload", "local/policies", "Remove unresolved placeholders, UNKNOWN lines, TBD markers, and HTML comments from every upload file.")
        for field in ("role", "description", "instructions", "rules"):
            content = load("agent/" + field + ".txt")
            if content is None:
                continue
            if not content.strip() or MARKERS.search(content) or "```" in content:
                error("unfinished_prompt", "local/agent/" + field + ".txt", "Provide only the filled paste-ready field, with no unresolved markers or code fences.")
            limit = {"role": 1000, "description": 500}.get(field)
            if limit and len(content.strip()) > limit:
                error("field_length", "local/agent/" + field + ".txt", "Exceeds the template's documented character limit.")
        tests = csv_rows("tests/test-questions.csv", "templates/test-questions.csv")
        if not tests:
            error("empty_tests", "local/tests/test-questions.csv", "Prepare tests for the actual policies and applicable adversarial cases.")
        ids = set()
        for index, row in enumerate(tests, 2):
            if not all(complete_text(value) for value in row.values()) or row["id"] in ids:
                error("invalid_test", "local/tests/test-questions.csv:row" + str(index), "Use a unique test ID and fill every test field.")
            ids.add(row["id"])

    return {"ok": not errors, "stage": stage, "errors": errors,
            "scope": "Local structure only; HR review, remote identity, live tests, and release approval are not verified."}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init", help="Create missing private setup files without overwriting existing files.")
    check = commands.add_parser("validate", help="Check local intake or prepared artifacts; never authorizes release.")
    check.add_argument("--stage", choices=("intake", "prepared"), default="intake")
    args = parser.parse_args(argv)
    try:
        result = initialize(ROOT) if args.command == "init" else validate(ROOT, args.stage)
    except SetupError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}))
        return 2
    except (OSError, UnicodeError):
        print(json.dumps({"ok": False, "error": "A required local file is inaccessible or not UTF-8; check permissions and the documented layout."}))
        return 2
    print(json.dumps(result, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
