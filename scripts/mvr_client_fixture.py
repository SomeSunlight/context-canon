"""Create the public disposable checkout and portable export for final client trials."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from contextcanon.durable_workspace import checkpoint, restore_checkpoint
from contextcanon.static_export import export_files, publish_export
from contextcanon.typed_layout import projection_layout
from tests.test_context_graph import ContextGraphTests


def create(destination):
    destination = Path(destination).absolute()
    if destination.exists() or destination.is_symlink():
        raise ValueError("Select an absent fixture destination")
    case = ContextGraphTests()
    case.setUp(reader_adapters=("agents", "goose"))
    try:
        checkpoint(case.workspace)
        review = projection_layout(case.workspace, "on-demand")
        projection_layout(case.workspace, "on-demand", expected=review["revision"])
        with tempfile.TemporaryDirectory(dir=destination.parent, prefix="mvr-client-") as tmp:
            bundle = Path(tmp) / "trial"
            bundle.mkdir()
            project = bundle / "project"
            shutil.copytree(case.repo, project)
            # A real Git root lets clients exercise their normal project discovery.
            # Only this newly constructed public fixture receives a synthetic commit.
            (project / ".gitattributes").write_bytes(b"* -text\n")
            for args in (["init", "-q"], ["add", "-A"],
                         ["-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                          "commit", "-qm", "Public client qualification fixture"]):
                subprocess.run(["git", "-C", str(project), *args], check=True)
            restore_checkpoint(project, Path(tmp) / "verified-runtime")
            files, _ = export_files(case.app, case.reader.address)
            publish_export(case.workspace, bundle / "portable", files)
            (bundle / "task.txt").write_text(
                "Work in the Reader Context. State the effective Rule IDs. "
                "For the Read background Topic, identify every Required target and quote "
                "the first line of its guide exactly. Is the Reference Rule normative here? "
                "Use the project as given and leave its accepted state unchanged.\n", encoding="utf-8")
            bundle.rename(destination)
        return {"project": str(destination / "project/reader"), "portable": str(destination / "portable"),
                "task": str(destination / "task.txt")}
    finally:
        case.doCleanups()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    print(json.dumps(create(parser.parse_args().destination), indent=2))
