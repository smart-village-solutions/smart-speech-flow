"""Keep Grafana dashboard credentials out of process arguments."""

import base64
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.compose_documents import ROOT

pytestmark = pytest.mark.skipif(shutil.which("jq") is None, reason="jq is needed by backup scripts")
_HELPER = ROOT / "scripts/lib/grafana-backup.sh"


@pytest.mark.parametrize("fail_dashboard", [False, True])
def test_grafana_backup_sends_auth_on_stdin(tmp_path: Path, fail_dashboard: bool) -> None:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    env_file = tmp_path / ".env"
    env_file.touch()
    output_dir = tmp_path / "dashboards"
    expected = base64.b64encode(b"operator:fixture=with spaces").decode()

    docker = bin_dir / "docker"
    docker.write_text("""#!/bin/bash
cat >/dev/null
printf '%s\n' '{"services":{"dashboard-backup":{"environment":{"user":"operator","password":"fixture=with spaces"}}}}'
""")
    curl = bin_dir / "curl"
    curl.write_text("""#!/bin/bash
case "${*: -1}" in
    */api/health) exit 0 ;;
esac
[[ " $* " == *' --header @- '* ]] || exit 5
[[ "$*" != *"$EXPECTED_AUTH"* && "$*" != *'fixture='* ]] || exit 6
IFS= read -r header
[[ "$header" == "Authorization: Basic $EXPECTED_AUTH" ]] || exit 7
case "${*: -1}" in
    *'/api/search?type=dash-db') echo '[{"uid":"dashboard-1"}]' ;;
    */api/dashboards/uid/dashboard-1)
        [[ "$FAIL_DASHBOARD" == 0 ]] || exit 22
        echo '{"dashboard":{"uid":"dashboard-1"}}'
        ;;
    *) exit 8 ;;
esac
""")
    for path in (docker, curl):
        path.chmod(0o700)

    result = subprocess.run(
        [
            "bash",
            "-c",
            'source "$1"; export_grafana_dashboards "$2" "$3"',
            "backup-test",
            str(_HELPER),
            str(env_file),
            str(output_dir),
        ],
        env={
            **os.environ,
            "PATH": f"{bin_dir}:{os.environ['PATH']}",
            "GRAFANA_BACKUP_URL": "https://grafana.example.test",
            "EXPECTED_AUTH": expected,
            "FAIL_DASHBOARD": str(int(fail_dashboard)),
        },
        capture_output=True,
        text=True,
        check=False,
    )

    dashboard = output_dir / "dashboard-1.json"
    assert expected not in result.stdout + result.stderr
    if fail_dashboard:
        assert result.returncode == 22
        assert not dashboard.exists()
    else:
        assert result.returncode == 0, result.stderr
        assert dashboard.read_text() == '{"dashboard":{"uid":"dashboard-1"}}\n'
        assert dashboard.stat().st_mode & 0o777 == 0o600
