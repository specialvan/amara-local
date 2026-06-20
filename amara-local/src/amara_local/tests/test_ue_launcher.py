import json
from pathlib import Path

import pytest

from amara_local import ue_launcher


class FakeProcess:
    def __init__(self, pid=4321, exit_code=None):
        self.pid = pid
        self._exit_code = exit_code

    def poll(self):
        return self._exit_code


def test_mcp_port_from_url_reads_explicit_port():
    assert ue_launcher.mcp_port_from_url("http://127.0.0.1:8586/mcp") == 8586
    assert ue_launcher.mcp_port_from_url("http://127.0.0.1/mcp") == 80


def test_unreal_editor_command_starts_mcp_on_requested_port():
    command = ue_launcher.unreal_editor_command(
        Path(r"G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe"),
        Path(r"D:\workspace\ue5-niagara\amara-research\UE58McpProbe\UE58McpProbe.uproject"),
        8586,
    )

    assert command[-2:] == [
        "-ModelContextProtocolStartServer",
        "-ModelContextProtocolPort=8586",
    ]


def test_ensure_ue_mcp_running_skips_launch_when_endpoint_ready():
    launch_calls = []

    result = ue_launcher.ensure_ue_mcp_running(
        mcp_url="http://127.0.0.1:8586/mcp",
        probe_func=lambda url: True,
        launch_func=lambda **kwargs: launch_calls.append(kwargs),
        port_owner_func=lambda url: {
            "pid": 28604,
            "local_address": "127.0.0.1",
            "local_port": 8586,
            "state": "LISTENING",
            "process_name": "UnrealEditor.exe",
        },
    )

    assert result["status"] == "already_running"
    assert result["started"] is False
    assert result["ready"] is True
    assert result["port_owner"]["pid"] == 28604
    assert result["port_owner"]["process_name"] == "UnrealEditor.exe"
    assert launch_calls == []


def test_ensure_ue_mcp_running_launches_and_waits_until_ready(tmp_path):
    ue_root = tmp_path / "UE_5.8"
    editor = ue_root / "Engine" / "Binaries" / "Win64" / "UnrealEditor.exe"
    project = tmp_path / "UE58McpProbe.uproject"
    editor.parent.mkdir(parents=True)
    editor.write_text("", encoding="utf-8")
    project.write_text("{}", encoding="utf-8")
    probes = [False, False, True]
    launch_calls = []

    def fake_probe(url):
        return probes.pop(0)

    def fake_launch(**kwargs):
        launch_calls.append(kwargs)
        return FakeProcess(pid=9876)

    result = ue_launcher.ensure_ue_mcp_running(
        mcp_url="http://127.0.0.1:8586/mcp",
        ue_root=ue_root,
        uproject=project,
        timeout_seconds=10,
        probe_func=fake_probe,
        launch_func=fake_launch,
        port_owner_func=lambda url: {
            "pid": 9876,
            "local_address": "127.0.0.1",
            "local_port": 8586,
            "state": "LISTENING",
        },
        sleep_func=lambda seconds: None,
        monotonic_func=iter([0.0, 0.5, 0.75]).__next__,
    )

    assert result["status"] == "started"
    assert result["started"] is True
    assert result["ready"] is True
    assert result["pid"] == 9876
    assert result["mcp_port"] == 8586
    assert result["port_owner"]["pid"] == 9876
    assert launch_calls[0]["command"] == [
        str(editor),
        str(project),
        "-ModelContextProtocolStartServer",
        "-ModelContextProtocolPort=8586",
    ]


def test_ensure_ue_mcp_running_reports_missing_root():
    with pytest.raises(ue_launcher.UELaunchError) as exc_info:
        ue_launcher.ensure_ue_mcp_running(
            mcp_url="http://127.0.0.1:8586/mcp",
            ue_root=Path(r"Z:\missing\UE_5.8"),
            uproject=Path(r"Z:\missing\Probe.uproject"),
            probe_func=lambda url: False,
        )

    assert "UE5.8 root does not exist" in str(exc_info.value)


def test_find_mcp_port_owner_reads_windows_listener_and_process_info():
    calls = []

    def fake_run(command):
        calls.append(command)
        if command[0] == "netstat":
            return """
  TCP    127.0.0.1:8586         0.0.0.0:0              LISTENING       28604
  TCP    127.0.0.1:8587         0.0.0.0:0              LISTENING       11111
"""
        if command[0] == "powershell":
            assert "ProcessId = 28604" in command[-1]
            return json.dumps(
                {
                    "ProcessId": 28604,
                    "Name": "UnrealEditor.exe",
                    "CommandLine": (
                        r"G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64"
                        r"\UnrealEditor.exe Probe.uproject "
                        "-ModelContextProtocolPort=8586"
                    ),
                }
            )
        raise AssertionError(command)

    owner = ue_launcher.find_mcp_port_owner(
        "http://127.0.0.1:8586/mcp",
        run_func=fake_run,
    )

    assert owner == {
        "pid": 28604,
        "local_address": "127.0.0.1",
        "local_port": 8586,
        "state": "LISTENING",
        "process_name": "UnrealEditor.exe",
        "command_line": (
            r"G:\SteamLibrary\UE_5.8\Engine\Binaries\Win64"
            r"\UnrealEditor.exe Probe.uproject "
            "-ModelContextProtocolPort=8586"
        ),
    }
    assert calls[0] == ["netstat", "-ano", "-p", "TCP"]


def test_ensure_ue_mcp_running_keeps_ready_when_port_owner_probe_fails():
    def raise_owner_error(url):
        raise RuntimeError(f"port probe failed for {url}")

    result = ue_launcher.ensure_ue_mcp_running(
        mcp_url="http://127.0.0.1:8586/mcp",
        probe_func=lambda url: True,
        launch_func=lambda **kwargs: None,
        port_owner_func=raise_owner_error,
    )

    assert result["status"] == "already_running"
    assert result["ready"] is True
    assert result["port_owner"] == {
        "status": "unavailable",
        "error": "port probe failed for http://127.0.0.1:8586/mcp",
    }


def test_ensure_ue_mcp_running_rejects_non_default_mcp_path(tmp_path):
    with pytest.raises(ue_launcher.UELaunchError) as exc_info:
        ue_launcher.ensure_ue_mcp_running(
            mcp_url="http://127.0.0.1:8586/custom",
            ue_root=tmp_path,
            probe_func=lambda url: False,
        )

    assert "default /mcp path only" in str(exc_info.value)
