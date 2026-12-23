import base64
import json
import shutil
import subprocess
import sysconfig


def run(*args, command="cscience-maintenance", cwd=None, check=True):
    script = shutil.which(command, path=sysconfig.get_path("scripts"))
    assert script is not None, f"Install the maintenance package to run {command}"
    return subprocess.run(
        [script, *map(str, args)], cwd=cwd, text=True, capture_output=True, check=check
    )


def test_tools_and_existing_entry_points(tmp_path):
    for command in ("to-base64", "build-fixtures", "export", "create-feature-template"):
        assert command in run("--help").stdout
        assert "--help" in run(command, "--help").stdout
    assert run(check=False).returncode == 2

    source = tmp_path / "source.bin"
    source.write_bytes(b"\0fixture\xff")
    run("to-base64", "--image", source)
    assert (
        base64.b64decode(source.with_suffix(".txt").read_text()) == source.read_bytes()
    )
    run("to-base64", "--image", source, "--format", "json")
    payload = json.loads(source.with_suffix(".json").read_text())
    assert (
        payload["encoding"] == "base64"
        and base64.b64decode(payload["data"]) == source.read_bytes()
    )
    run("to_base64", "--image", source, command="fixtures")

    preview = run(
        "create-feature-template",
        "--name",
        "my-feature",
        "--root",
        tmp_path,
        "--dry-run",
    )
    assert (
        preview.stdout
        == run(
            "--name",
            "my-feature",
            "--root",
            tmp_path,
            "--dry-run",
            command="create-feature-template",
        ).stdout
    )
    assert not (tmp_path / "packages").exists()
    run("create-feature-template", "--name", "my-feature", "--root", tmp_path)
    for prefix, name in [(("export",), "cscience-maintenance"), ((), "exporting")]:
        output = tmp_path / name
        run(
            *prefix,
            "--root",
            tmp_path / "packages",
            "--out-dir",
            output,
            "--no-toml",
            command=name,
        )
        assert "my_feature" in (output / "exported_code.py").read_text()
        assert not (output / "exported_toml.toml").exists()


def test_maintenance_delegates_fixture_build(tmp_path):
    source = tmp_path / "test.bin"
    source.write_bytes(b"fixture")
    manifest = tmp_path / "recipes.json"
    manifest.write_text(
        json.dumps(
            [
                {
                    "package": "example",
                    "id": "test",
                    "source_type": "local",
                    "source": source.name,
                    "goal_format_serialized": "json",
                    "labels": ["smoke"],
                }
            ]
        )
    )
    output = tmp_path / "generated"
    run(
        "build-fixtures",
        "--sources",
        manifest,
        "--label",
        "smoke",
        "--offline",
        "--out-dir",
        output,
    )
    result = json.loads((output / "test" / "fixture.json").read_text())
    assert base64.b64decode(result["data"]) == source.read_bytes()
