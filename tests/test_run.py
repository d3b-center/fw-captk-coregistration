import json
import pathlib
import subprocess

import pytest

RUN = pathlib.Path(__file__).resolve().parents[1] / "run"


def run_gear(tmp_path, name):
    base = tmp_path / "v0"
    (base / "input/moving_image").mkdir(parents=True)
    (base / "input/fixed_image").mkdir(parents=True)
    (base / "input/moving_image/m.nii.gz").write_text("synthetic")
    (base / "input/fixed_image/f.nii.gz").write_text("synthetic")
    (base / "config.json").write_text(json.dumps({"config": {
        "registration_type": "Affine",
        "intermediate_files": 0,
        "output_file_name": name,
    }}))
    bindir = tmp_path / "captk/bin"
    bindir.mkdir(parents=True)
    fake = bindir / "Preprocessing"
    fake.write_text('#!/bin/bash\necho "$@" > "$(dirname "$0")/args"\n')
    fake.chmod(0o755)
    # Point the container paths at the tmp dir
    script = tmp_path / "run"
    script.write_text(RUN.read_text()
                      .replace("FLYWHEEL_BASE=/flywheel/v0", f"FLYWHEEL_BASE={base}")
                      .replace("CaPTk_dir=/opt/captk/1.8.1/usr", f"CaPTk_dir={tmp_path / 'captk'}"))
    work = tmp_path / "work"
    (work / "output").mkdir(parents=True)
    proc = subprocess.run(["bash", str(script)], cwd=work, capture_output=True, text=True, check=False)
    return proc, work, bindir / "args"


@pytest.mark.parametrize("name", ["../x", "a/b.nii.gz", ".", "..", "", "  "])
def test_invalid_output_name_rejected(tmp_path, name):
    proc, work, args = run_gear(tmp_path, name)
    assert proc.returncode == 1
    assert "Invalid output_file_name" in proc.stdout
    assert not args.exists()
    assert list((work / "output").iterdir()) == []
    assert not (tmp_path / "x").exists()


def test_plain_output_name_runs(tmp_path):
    proc, _, args = run_gear(tmp_path, "reg.nii.gz")
    assert proc.returncode == 0, proc.stdout
    assert "-o output/reg.nii.gz" in args.read_text()
