"""Route pinned changes to the shared, read-only Code Taste references."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from .errors import WorkflowError
from .snapshot import git


SOURCE = {".py", ".js", ".jsx", ".ts", ".tsx", ".go", ".rs", ".cpp", ".c", ".h",
          ".java", ".kt", ".cs", ".php", ".rb", ".swift", ".scala", ".sql", ".fs", ".dart"}
LANGUAGE = {
    ".java": {
        "java/interfaces": r"\b(interface|implements)\b|\b\w+Impl\b|\(\([A-Z]\w*\)\s*\w+",
        "java/streams": r"\b([Ss]tream|parallelStream|peek|collect|Collectors|flatMap)\b",
        "java/dto": r"\b\w*(Dto|DTO|Mapper)\b|\brecord\b|\b(List|Map|Set)\.copyOf\b|Optional\.ofNullable\b",
        "java/builder": r"\b\w*[Bb]uilder\b|\.build\s*\(",
        "java/functions": r"->|::|\b(FunctionalInterface|\w*Function|Supplier|Consumer|Predicate|Runnable)\b",
    },
    ".cs": {
        "csharp/delegates": r"=>|\b(delegate|Func|Action|Predicate)\b",
        "csharp/interfaces": r"\binterface\b|:\s*I[A-Z]\w*",
        "csharp/events": r"\bevent\b|\b\w*EventHandler\b|\.\w+\s*[+-]=\s*\w+\s*;",
        "csharp/async-resources": r"\b(async|await|Task|ValueTask|CancellationToken|DisposeAsync|Dispose|IAsyncDisposable|IDisposable)\b",
        "csharp/layers": r"\b\w+(Service|Repository|Facade|Controller|Handler)\b",
    },
}
GENERAL = {
    "02-abstraction": r"\b(interface|abstract|implements|delegate|protocol|trait)\b",
    "03-state": r"\b(state|status|lock|async|await|synchronized|cancel\w*|dispose\w*|transaction)\b|\b\w+State\b",
    "04-boundary": r"\b(public|export|validate\w*|parse\w*|serialize\w*|request|response)\b|\b\w+Dto\b",
}
PATTERNS = {
    "strategy": r"Strategy\b", "factory": r"Factory\b", "builder": r"Builder\b",
    "adapter": r"Adapter\b", "decorator": r"Decorator\b", "observer": r"Observer\b",
    "chain-of-responsibility": r"ChainOfResponsibility\b", "state": r"\b(class|interface)\s+\w*State\b",
}


def routes(repo: Path, files: list[str]):
    for name in files:
        path = Path(name)
        suffix = path.suffix.lower()
        if suffix not in SOURCE:
            continue
        # Indentation can change Python behavior. Ignore only trailing whitespace there.
        whitespace = "--ignore-space-at-eol" if suffix == ".py" else "--ignore-all-space"
        patch = git(repo, "diff", "--cached", "--no-ext-diff", "--no-textconv", "--no-renames",
                    whitespace, "--unified=0", "--", ":(literal)" + name)
        _, _, hunks = patch.decode("utf-8", "replace").partition("\n@@")
        code = "\n".join(line[1:] for line in hunks.splitlines() if line.startswith(("+", "-")))
        if not code.strip():
            continue
        signals = path.stem + "\n" + code
        pages = ["principles/05-behavior"]
        if len(files) > 1:
            pages.append("principles/01-scope")
        for page, pattern in GENERAL.items():
            if re.search(pattern, signals, re.I):
                pages.append("principles/" + page)
        for page, pattern in LANGUAGE.get(suffix, {}).items():
            if re.search(pattern, signals):
                pages.append("languages/" + page)
        for page, pattern in PATTERNS.items():
            if re.search(pattern, signals, re.I):
                pages.append("patterns/" + page)
        yield name, pages


@dataclass
class TasteSelection:
    """Pin shared text once. Only the requested depth enters each agent's context."""
    record: dict
    header: str = ""
    pages: dict[str, str] = field(default_factory=dict)
    ids: dict[str, str] = field(default_factory=dict)
    selected: dict[str, list[str]] = field(default_factory=dict)

    def render(self, full: set[str]) -> str:
        if not self.pages:
            return ""
        return self.header + "\n\n".join(
            body if page in full else "\n\n".join(body.split("\n\n")[:2])
            for page, body in self.pages.items()
        )

    def _detail(self, item: dict) -> tuple[list[str], str]:
        available = self.selected.get(item["file"], [])
        cited = [p for p in available if self.ids.get(p) in item.get("taste_ids", [])]
        specific = [p for p in cited if self.ids[p] not in ("TASTE-01", "TASTE-05")]
        question = item.get("design_question")
        if cited and isinstance(question, str) and question.strip():
            return specific or cited, "design question"
        if len(specific) >= 2:
            return specific, "interacting principles"
        if "languages/java/builder" in cited and "patterns/builder" in available:
            return ["languages/java/builder"], "builder contract"
        resources = "languages/csharp/async-resources"
        events = "languages/csharp/events"
        if resources in cited or events in cited:
            return specific, "lifecycle"
        if item.get("category") == "concurrency" and resources in available:
            return [p for p in available if p in (resources, events)], "async lifecycle"
        return [], ""

    def expansions(self, candidates: list[dict]) -> dict[str, list[str]]:
        """Do not combine unrelated ID sets just because two observations were grouped."""
        reasons = {}
        for index, candidate in enumerate(candidates):
            for item in candidate["observations"]:
                targets, why = self._detail(item)
                available = self.selected.get(item["file"], [])
                if "languages/java/builder" in targets and "patterns/builder" in available:
                    targets.append("patterns/builder")
                for page in targets:
                    reason = f"#{index} {why}"
                    if reason not in reasons.setdefault(page, []):
                        reasons[page].append(reason)
        return reasons

    def prompt(self, step: str, mode: str, candidates: list[dict]) -> str:
        if not self.pages:
            return ""
        reasons = {}
        if mode == "full":
            reasons = {page: ["full mode"] for page in self.pages}
        elif mode == "auto" and step == "verify_findings":
            reasons = self.expansions(candidates)
        text = self.render(set(reasons))
        text += "\nApplicable IDs by file: " + json.dumps(self.record["by_file"], ensure_ascii=False)
        if mode == "auto" and step == "semantic_review":
            text += ("\nFor a concrete candidate whose design exception needs closer review, "
                     "add a short design_question and the specific applicable taste_ids. "
                     "This requests the full pages for independent verification. "
                     "Do not create a finding just to request a page.")
        self.record.setdefault("steps", {})[step] = {
            "full_references": list(reasons), "reasons": reasons, "prompt_bytes": len(text.encode())
        }
        return text


def select_taste(skill: Path, repo: Path, files: list[str]) -> TasteSelection:
    try:
        selected = dict(routes(repo, files))
        if not selected:
            return TasteSelection({"status": "NOT_APPLICABLE"})
        index = (skill / "SKILL.md").read_text(encoding="utf-8")
        version = re.search(r"^# Nomi Code Taste (v[\d.]+)", index, re.M)
        guidance = index.partition("## 只读审查")[2].strip()
        if not version or not guidance:
            raise ValueError("Invalid Code Taste index")
        pages = {}
        ids = {}
        for page in dict.fromkeys(p for group in selected.values() for p in group):
            text = (skill / "references" / (page + ".md")).read_text(encoding="utf-8")
            if not page.startswith("patterns/"):
                heading = re.match(r"# ((?:JAVA-|CS-)?TASTE-\d+)\b", text)
                if not heading:
                    raise ValueError(f"Missing Taste ID in {page}")
                ids[page] = heading[1]
            pages[page] = text
        record = {"status": "LOADED", "version": version[1], "references": list(pages),
                  "ids": list(ids.values()),
                  "by_file": {name: [ids[p] for p in group if p in ids] for name, group in selected.items()}}
        header = f"\n\n## Code Taste {version[1]} (advisory only)\n\n{guidance}\n\n"
        return TasteSelection(record, header, pages, ids, selected)
    except (WorkflowError, OSError, ValueError) as exc:
        return TasteSelection({"status": "ERROR", "error": str(exc)})


def load_taste(skill: Path, repo: Path, files: list[str]) -> tuple[dict, str]:
    """Full-text API retained for historical benchmark packet generation."""
    selection = select_taste(skill, repo, files)
    return selection.record, selection.render(set(selection.record.get("references", [])))
