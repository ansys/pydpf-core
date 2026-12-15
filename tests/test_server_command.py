# Copyright (C) 2020 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
#
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.


"""Test local server command construction without initializing a DPF server."""

from pathlib import Path

import pytest

from ansys.dpf.core.server_context import ServerContext
from ansys.dpf.core.server_factory import GrpcMode, _resolve_grpc_mode
from ansys.dpf.core.server_types import _build_launch_server_command


def _build_windows_command(**kwargs):
    return _build_launch_server_command(
        "Ans.Dpf.Grpc.bat",
        "127.0.0.1",
        50054,
        platform_name="nt",
        **kwargs,
    )


def test_windows_quotes_custom_context_path_with_spaces():
    command = _build_windows_command(
        context=ServerContext(
            2, r"C:\Program Files\ANSYS Inc\v271\dpf\utilities\DpfCoreStandalone.xml"
        )
    )

    assert (
        r'--context "C:\Program Files\ANSYS Inc\v271\dpf\utilities\DpfCoreStandalone.xml"'
        in command
    )


def test_windows_keeps_context_path_without_spaces_unquoted():
    command = _build_windows_command(context=ServerContext(2, r"C:\DPF\DpfCoreStandalone.xml"))

    assert r"--context C:\DPF\DpfCoreStandalone.xml" in command


def test_posix_keeps_custom_context_path_as_one_argument():
    xml_path = "/opt/ansys inc/custom context.xml"
    command = _build_launch_server_command(
        "./Ans.Dpf.Grpc.sh",
        "127.0.0.1",
        50054,
        context=ServerContext(2, xml_path),
        platform_name="posix",
    )

    assert command[command.index("--context") + 1] == xml_path


def test_uses_numeric_value_for_non_custom_context():
    command = _build_windows_command(context=ServerContext(3, "ignored.xml"))

    assert "--context 3" in command


def test_omits_context_for_default_context():
    command = _build_windows_command()

    assert "--context" not in command


def test_formats_address_and_port_as_separate_arguments_on_posix():
    command = _build_launch_server_command(
        "./Ans.Dpf.Grpc.sh", "127.0.0.1", 50054, platform_name="posix"
    )

    assert command[1:5] == ["--address", "127.0.0.1", "--port", "50054"]


def test_formats_insecure_mode():
    command = _build_windows_command(grpc_mode=GrpcMode.Insecure)

    assert command.endswith("--mode 0")


def test_formats_mtls_mode():
    command = _build_windows_command(grpc_mode=GrpcMode.mTLS)

    assert command.endswith("--mode 3")


def test_formats_localsecure_mode():
    command = _build_windows_command(grpc_mode=GrpcMode.LocalSecure)

    assert command.endswith("--mode 4")


def test_default_mode_lets_server_choose():
    command = _build_windows_command(certificates_dir=Path("certs"))

    assert "--mode" not in command
    assert command.endswith("--certs-dir certs")


def test_default_mode_lets_server_choose():
    command = _build_windows_command(certificates_dir=Path("certs"))

    assert "--mode" not in command
    assert command.endswith("--certs-dir certs")


@pytest.mark.parametrize("env_mode", [GrpcMode.Insecure, GrpcMode.mTLS, GrpcMode.LocalSecure])
def test_grpc_mode_environment_override(monkeypatch, env_mode):
    monkeypatch.setenv("DPF_DEFAULT_GRPC_MODE", env_mode)

    assert _resolve_grpc_mode(GrpcMode.mTLS) == env_mode


def test_grpc_mode_ignores_unknown_environment_value(monkeypatch):
    monkeypatch.setenv("DPF_DEFAULT_GRPC_MODE", "unknown")

    assert _resolve_grpc_mode(GrpcMode.Insecure) == GrpcMode.Insecure


def test_windows_quotes_certificates_directory_with_spaces():
    command = _build_windows_command(
        grpc_mode=GrpcMode.mTLS,
        certificates_dir=Path("client certificates"),
    )

    assert command.endswith('--mode 3 --certs-dir "client certificates"')
