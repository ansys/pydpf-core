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

import pytest
import json

import ansys.dpf.core as dpf
from ansys.dpf.core import errors, operators as ops


def test_server_exception_from_operator():
    ds = dpf.DataSources(r"dummy/file.rst")
    op = ops.result.displacement(data_sources=ds)
    with pytest.raises(errors.DPFServerException) as exception_note:
        op.eval()

    exception = exception_note.value
    assert hasattr(exception, "__notes__"), "The exception does not contain any note"
    assert exception.__notes__


def test_server_exception_from_workflow():
    op = dpf.operators.result.displacement(data_sources=dpf.DataSources("toto.rst"))

    wf = dpf.Workflow()
    wf.add_operator(op)
    wf.set_output_name("out", op.outputs.fields_container)

    with pytest.raises(errors.DPFServerException) as exception_note:
        wf.get_output("out", output_type=dpf.FieldsContainer)

    exception = exception_note.value
    assert hasattr(exception, "__notes__"), "The exception does not contain any note"
    assert exception.__notes__


def test_server_exception_structure_from_operator():
    """Trigger a real operator error and show how to handle the structured error.

    The operator points at a non-existing result file, so the server raises a
    failure while evaluating it.
    """
    ds = dpf.DataSources(r"dummy/file.rst")
    op = ops.result.displacement(data_sources=ds)

    with pytest.raises(errors.DPFServerException) as exception_info:
        op.eval()

    exception = exception_info.value

    # A short, human-readable message is always available for display.
    assert str(exception)

    if exception.type is not None:
        # Structured server error: the typed root cause is separated from the
        # operator chain instead of being concatenated into one flat string.
        assert exception.what
        assert exception.what in str(exception)
        # `fields` holds the root-cause typed attributes (e.g. a file path),
        # `chain` lists the operators the error passed through.
        assert isinstance(exception.fields, dict)
        assert isinstance(exception.chain, list)
        for frame in exception.chain:
            assert frame.name  # the failing operator is reported through the chain
        # Client code branches on the stable `type` to recover from a category,
        # for example a missing input file:
        if exception.type == "file_not_found":
            assert "filepath" in exception.fields or exception.suggestion is not None
    else:
        # Legacy flat-string server: the operator chain is kept as a note.
        assert exception.__notes__


def test_server_exception_structure_from_workflow():
    """Trigger a real workflow error and show how to identify the failing operator."""
    op = dpf.operators.result.displacement(data_sources=dpf.DataSources("toto.rst"))

    wf = dpf.Workflow()
    wf.add_operator(op)
    wf.set_output_name("out", op.outputs.fields_container)

    with pytest.raises(errors.DPFServerException) as exception_info:
        wf.get_output("out", output_type=dpf.FieldsContainer)

    exception = exception_info.value
    assert str(exception)

    if exception.type is not None:
        assert exception.what
        assert exception.what in str(exception)
        # In a chained workflow, `chain` identifies which operators the error
        # crossed, from the outermost operator down to the root cause.
        assert isinstance(exception.chain, list)
        assert all(frame.name for frame in exception.chain)
    else:
        assert exception.__notes__


def test_server_exception_legacy_flat_string():
    exception = errors.DPFServerException("V:751<-native::recursor:1930<-actual root cause")
    assert str(exception) == "actual root cause"
    assert exception.__notes__ == ["V:751<-native::recursor:1930"]
    # Structured attributes stay empty for legacy errors.
    assert exception.type is None
    assert exception.what is None
    assert exception.suggestion is None
    assert exception.fields == {}
    assert exception.chain == []
    assert exception.frames == []


def test_server_exception_legacy_no_chain():
    exception = errors.DPFServerException("a plain error message")
    assert str(exception) == "a plain error message"
    assert exception.type is None


def test_server_exception_structured():
    payload = {
        "depth": 3,
        "frames": {
            "2": {
                "type": "kernel_clayer",
                "what": 'Exception raised through CLayer function "Operator_run".',
                "function_name": "Operator_run",
            },
            "1": {
                "type": "opframe",
                "what": 'Operator "U" (42) threw.',
                "operator_name": "U",
                "operator_id": 42,
            },
            "0": {
                "type": "ansys.dpf.lsdyna.file_not_found",
                "what": "d3plot file not found: /wrong/path/to/d3plot",
                "filepath": "/wrong/path/to/d3plot",
                "suggestion": "Check that the file path is correct and that the file is accessible.",
            },
        },
    }
    exception = errors.DPFServerException(json.dumps(payload))

    assert exception.type == "ansys.dpf.lsdyna.file_not_found"
    assert exception.what == "d3plot file not found: /wrong/path/to/d3plot"
    assert exception.suggestion == "Check that the file path is correct and that the file is accessible."
    assert exception.fields == {"filepath": "/wrong/path/to/d3plot"}
    assert exception.chain == [errors.OperatorFrame("U", 42)]
    # Root cause and suggestion form the user-facing message.
    assert exception.what in str(exception)
    assert exception.suggestion in str(exception)
    # The operator chain is kept as a developer note.
    assert exception.__notes__ == ["Operator chain: U (42)"]


def test_server_exception_structured_multiple_operator_frames():
    payload = {
        "depth": 4,
        "frames": {
            "3": {"type": "kernel_clayer", "what": "clayer", "function_name": "Operator_run"},
            "2": {"type": "opframe", "what": "outer", "operator_name": "V", "operator_id": 751},
            "1": {
                "type": "opframe",
                "what": "inner",
                "operator_name": "native::recursor",
                "operator_id": 1930,
            },
            "0": {"type": "resource_exhaustion", "what": "Out-of-memory.", "resource": "heap_memory"},
        },
    }
    exception = errors.DPFServerException(json.dumps(payload))

    assert exception.type == "resource_exhaustion"
    assert exception.suggestion is None
    assert exception.fields == {"resource": "heap_memory"}
    # Outermost operator first, down to the root cause.
    assert exception.chain == [
        errors.OperatorFrame("V", 751),
        errors.OperatorFrame("native::recursor", 1930),
    ]
    assert str(exception) == "Out-of-memory."


def test_server_exception_structured_plugin_context():
    payload = {
        "depth": 3,
        "frames": {
            "2": {
                "type": "kernel_clayer",
                "what": "Plugin load failed at the CLayer boundary.",
                "function_name": "DataProcessing_load_library",
            },
            "1": {
                "type": "plugin_load",
                "what": "Failed to load Python plugin.",
                "plugin_key": "py_custom_plugin",
                "plugin_path": "/plugins/custom_plugin",
                "entry_point": "load_operators",
                "phase": "module_import",
            },
            "0": {
                "type": "python_exception",
                "what": "ModuleNotFoundError: No module named 'plugin_dependency'",
                "python_exception_type": "ModuleNotFoundError",
                "python_traceback": "Traceback: missing plugin_dependency",
            },
        },
    }
    exception = errors.DPFServerException(json.dumps(payload))

    assert exception.type == "python_exception"
    assert exception.fields["python_exception_type"] == "ModuleNotFoundError"
    assert exception.frames == [payload["frames"][str(index)] for index in range(3)]
    assert exception.frames[1]["plugin_key"] == "py_custom_plugin"
    assert exception.frames[1]["phase"] == "module_import"
    assert exception.chain == []
    assert str(exception) == payload["frames"]["0"]["what"]


def test_python_plugin_registration_failure_keeps_original_exception(monkeypatch):
    from ansys.dpf.core import custom_operator

    original_error = ValueError("Invalid operator specification")

    class InvalidOperator:
        def _call_back(self):
            raise original_error

    monkeypatch.setattr(dpf, "SERVER", object())
    with pytest.raises(ValueError) as exception_info:
        custom_operator.record_operator(InvalidOperator())

    assert exception_info.value is original_error
    assert str(original_error) == "Invalid operator specification"
    assert getattr(original_error, "_dpf_plugin_load_phase") == "operator_registration"


def test_python_plugin_registration_failure_tags_class_and_wrapper_path(monkeypatch):
    from ansys.dpf.core import custom_operator

    original_error = RuntimeError("Wrapper registration failed")
    calls = []

    class Operator:
        name = "my_operator"
        _internal_specification = None

        def _call_back(self):
            return None

    class ExternalOperatorAPI:
        @staticmethod
        def external_operator_record_with_abstract_core_and_wrapper(*args):
            calls.append("record_with_wrapper")
            raise original_error

    monkeypatch.setattr(dpf, "SERVER", None)
    monkeypatch.setattr(
        custom_operator.settings,
        "set_server_configuration",
        lambda config: calls.append("set_server_configuration"),
    )
    monkeypatch.setattr(
        custom_operator.server,
        "start_local_server",
        lambda **kwargs: calls.append("start_local_server"),
    )
    monkeypatch.setattr(custom_operator, "external_operator_api", ExternalOperatorAPI)

    with pytest.raises(RuntimeError) as exception_info:
        custom_operator.record_operator(Operator, (1,), (2,))

    assert exception_info.value is original_error
    assert calls == ["set_server_configuration", "start_local_server", "record_with_wrapper"]
    assert getattr(original_error, "_dpf_plugin_load_phase") == "operator_registration"


@pytest.mark.parametrize("structured", [False, True])
def test_legacy_grpc_plugin_load_error_contract(monkeypatch, structured):
    from grpc import RpcError

    from ansys.dpf.gate import data_processing_grpcapi

    payload = {
        "depth": 1,
        "frames": {
            "0": {
                "type": "plugin_load",
                "what": "Python wrapper is missing.",
                "plugin_key": "py_plugin",
                "phase": "wrapper_library",
            },
        },
    }
    details = json.dumps(payload) if structured else "native legacy load failure"

    class LoadFailure(RpcError):
        def details(self):
            return details

        def __str__(self):
            return f"RPC envelope: {details}"

    class Stub:
        def Load(self, request):
            raise LoadFailure()

    monkeypatch.setattr(data_processing_grpcapi, "_get_stub", lambda client: Stub())
    with pytest.raises(errors.DPFServerException) as exception_info:
        data_processing_grpcapi.DataProcessingGRPCAPI.data_processing_load_library_on_client(
            "py_plugin", "/plugins/plugin", "load_operators", object()
        )

    exception = exception_info.value
    if structured:
        assert exception.type == "plugin_load"
        assert exception.fields["plugin_key"] == "py_plugin"
        assert exception.fields["phase"] == "wrapper_library"
        assert str(exception) == "Python wrapper is missing."
        assert "RPC envelope" not in str(exception)
    else:
        assert exception.type is None
        assert 'Unable to load library "/plugins/plugin"' in str(exception)
        assert "native legacy load failure" in str(exception)


def test_server_exception_not_structured_json():
    # Valid JSON but not a DPF structured error: treated as a plain message.
    exception = errors.DPFServerException('{"unexpected": "payload"}')
    assert exception.type is None
    assert str(exception) == '{"unexpected": "payload"}'


def test_server_exception_structured_with_legacy_banner():
    # The CAPI path prefixes the JSON with a legacy C-layer banner; it must
    # still be parsed as a structured error.
    payload = {
        "depth": 3,
        "frames": {
            "2": {
                "type": "kernel_clayer",
                "what": "Exception occurred in C Layer function: dataProcessing::Operator_run",
                "function_name": "dataProcessing::Operator_run",
            },
            "1": {
                "type": "opframe",
                "what": 'Operator "fft_eval" (1) threw.',
                "operator_name": "fft_eval",
                "operator_id": "1",
            },
            "0": {
                "type": "cppexception",
                "what": "DPF issue due to licensing context: execution stopped. "
                "Apply Premium context to unlock this capability.",
            },
        },
    }
    banner = "a 'data processing core error' error occurred: "
    exception = errors.DPFServerException(banner + json.dumps(payload))

    assert exception.type == "cppexception"
    assert exception.what == (
        "DPF issue due to licensing context: execution stopped. "
        "Apply Premium context to unlock this capability."
    )
    # The banner is dropped; the message is the human-readable root cause.
    assert str(exception) == exception.what
    assert banner not in str(exception)
    assert exception.chain == [errors.OperatorFrame("fft_eval", "1")]
    assert exception.__notes__ == ["Operator chain: fft_eval (1)"]


def test_format_dpf_error_startup_banner():
    # Server startup stderr prefixes the JSON with a "DPF Error:" banner; the
    # raw JSON must be rendered as a readable message (see bug 1502483).
    payload = {
        "depth": 3,
        "frames": {
            "2": {
                "type": "kernel_clayer",
                "what": "Exception occurred in C Layer function: "
                "dataProcessing::Operator_getoutput_streams",
                "function_name": "dataProcessing::Operator_getoutput_streams",
            },
            "1": {
                "type": "opframe",
                "what": 'Operator "grpc::stream_provider" (0) threw.',
                "operator_name": "grpc::stream_provider",
                "operator_id": "0",
            },
            "0": {
                "type": "cppexception",
                "what": "error code 10:DPF gRPC mTLS: Missing certificates directory "
                "on pin 7, define ANSYS_GRPC_CERTIFICATES or use --certs-dir",
            },
        },
    }
    errstr = "DPF Error: " + json.dumps(payload)
    formatted = errors.format_dpf_error(errstr)

    assert "{" not in formatted  # no raw JSON leaks through
    assert formatted.startswith(
        "error code 10:DPF gRPC mTLS: Missing certificates directory"
    )
    assert "Operator chain: grpc::stream_provider (0)" in formatted


def test_format_dpf_error_embedded_in_multiline_stderr():
    # The structured payload may be one line among several in server stderr.
    payload = {"depth": 1, "frames": {"0": {"type": "cppexception", "what": "boom"}}}
    errstr = "some warning\nDPF Error: " + json.dumps(payload) + "\ntrailing line"
    assert errors.format_dpf_error(errstr) == "boom"


def test_format_dpf_error_passthrough():
    # Plain, non-structured stderr is returned unchanged.
    assert errors.format_dpf_error("plain server stderr") == "plain server stderr"
