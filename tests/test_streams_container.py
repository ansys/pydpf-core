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

import gc
from pathlib import Path
import shutil
import tempfile

import pytest

from ansys import dpf
from ansys.dpf.core.server_factory import CommunicationProtocols, ServerConfig
from ansys.dpf.core.server_types import RUNNING_DOCKER


def test_create_streams_container(server_in_process, simple_bar):
    model = dpf.core.Model(simple_bar, server=server_in_process)
    streams_provider = model.metadata.streams_provider
    sc = streams_provider.outputs.streams_container()
    assert hasattr(sc, "release_handles")


def test_release_handles(server_in_process, simple_bar):
    simple_bar = Path(simple_bar)
    copy_path = simple_bar.parent / (simple_bar.stem + "copy" + simple_bar.suffix)
    shutil.copyfile(simple_bar, copy_path)
    model = dpf.core.Model(str(copy_path), server=server_in_process)
    # Evaluate something from the rst
    _ = model.metadata.meshed_region
    streams_provider = model.metadata.streams_provider
    sc = streams_provider.outputs.streams_container()
    sc.release_handles()
    copy_path.unlink()


def test_release_streams_model(server_in_process, simple_bar):
    simple_bar = Path(simple_bar)
    copy_path = simple_bar.parent / (simple_bar.stem + "copy2" + simple_bar.suffix)
    shutil.copyfile(simple_bar, copy_path)
    model = dpf.core.Model(str(copy_path), server=server_in_process)
    # Evaluate something from the rst
    _ = model.metadata.meshed_region
    model.metadata.release_streams()
    copy_path.unlink()


def test_release_streams_model_empty(server_in_process):
    model = dpf.core.Model(server=server_in_process)
    model.metadata.release_streams()


@pytest.mark.parametrize(
    "server_config",
    [
        ServerConfig(protocol=CommunicationProtocols.gRPC, legacy=True),
        ServerConfig(protocol=CommunicationProtocols.gRPC, legacy=False),
        ServerConfig(protocol=CommunicationProtocols.InProcess, legacy=False),
    ],
    ids=["ansys-grpc-dpf", "gRPC CLayer", "in Process CLayer"],
)
def test_server_shutdown_releases_model_streams(server_config, testfiles_dir):
    if server_config.protocol == CommunicationProtocols.InProcess and RUNNING_DOCKER.use_docker:
        pytest.skip("InProcess unavailable for Docker")

    server = dpf.core.start_local_server(config=server_config, as_global=False)
    try:
        with tempfile.TemporaryDirectory(dir=testfiles_dir) as tmp_dir:
            local_file_path = Path(tmp_dir) / "file.rst"
            server_file_path = server.docker_config.replace_with_mounted_volumes(
                str(local_file_path)
            )
            shutil.copyfile(
                dpf.core.examples.find_simple_bar(return_local_path=True), local_file_path
            )
            model = dpf.core.Model(server_file_path, server=server)
            results = model.results

            if server_config.protocol == CommunicationProtocols.InProcess:
                server.shutdown()
                assert model.results is results
            else:
                del results
                del model
                gc.collect()
                server.shutdown()
    finally:
        server.shutdown()

    assert not local_file_path.exists()


def test_create_from_streams_container(server_in_process, simple_bar):
    model = dpf.core.Model(simple_bar, server=server_in_process)
    streams_provider = model.metadata.streams_provider
    sc = streams_provider.outputs.streams_container()
    dpf.core.streams_container.StreamsContainer(streams_container=sc, server=server_in_process)


def test_model_uses_given_streams_container(server_in_process, simple_bar):
    ds = dpf.core.DataSources(simple_bar, server=server_in_process)
    sc = dpf.core.operators.metadata.streams_provider(
        data_sources=ds, server=server_in_process
    ).eval()
    model = dpf.core.Model(sc, server=server_in_process)

    assert model.metadata.streams_provider is None
    assert model.metadata.data_sources.result_files == sc.datasources.result_files

    mesh_provider = model.metadata.mesh_provider
    displacement = model.results.displacement()
    for op in (mesh_provider, displacement):
        streams_pin = op.inputs.streams_container._pin
        assert op.inputs._connected_inputs[streams_pin]() is sc


def test_model_from_streams_container_uses_container_server(server_in_process, simple_bar):
    ds = dpf.core.DataSources(simple_bar, server=server_in_process)
    model = dpf.core.Model(ds.streams_container)

    assert model._server is server_in_process


def test_release_streams_model_from_streams_container(server_in_process, simple_bar):
    simple_bar = Path(simple_bar)
    copy_path = simple_bar.parent / (simple_bar.stem + "copy3" + simple_bar.suffix)
    shutil.copyfile(simple_bar, copy_path)
    ds = dpf.core.DataSources(str(copy_path), server=server_in_process)
    sc = dpf.core.operators.metadata.streams_provider(
        data_sources=ds, server=server_in_process
    ).eval()
    model = dpf.core.Model(sc)
    _ = model.metadata.meshed_region
    model.metadata.release_streams()
    copy_path.unlink()


def test_streams_container_datasources(server_in_process, simple_bar):
    ds = dpf.core.DataSources(simple_bar, server=server_in_process)
    streams = dpf.core.operators.metadata.streams_provider(
        data_sources=ds, server=server_in_process
    ).eval()
    ds2 = streams.datasources
    assert ds.result_files[0] == ds2.result_files[0]


def test_retrieve_ip(server_in_process):
    start_server = dpf.core.Operator("grpc::stream_provider", server=server_in_process)
    in_thread = 1
    should_start_server = 3

    start_server.connect(2, in_thread)
    start_server.connect(3, should_start_server)

    streams = start_server.get_output(0, dpf.core.types.streams_container)
    ds = streams.datasources

    # look for ip
    assert len(ds.result_files) == 1
    assert ds.result_key == "grpc"

    addr = ds.result_files[0]
    import re

    # can match 999.999.999.999:99999, 0.0.0.0:0, dns:///127.0.0.1:50052
    # but not 0.0.0:0, 9999.999.999.999:999, 0.0.0.0
    ip_addr_regex = r"^(dns:///)?([0-9]{1,3}\.){3}[0-9]{1,3}:[0-9]{1,5}$"
    # can match unix:///path/to/file.sock
    unix_socket_regex = r"^unix:///.+\.sock$"
    assert re.match(ip_addr_regex, addr) or re.match(unix_socket_regex, addr), addr


from ansys.dpf.core.stream import Stream


class DummyStream(Stream):
    def __init__(self, file_path=None, server=None):
        super().__init__(file_path=file_path)
        self._server = server

    @property
    def time_freq_support(self) -> dpf.core.TimeFreqSupport:
        return dpf.core.TimeFreqSupport()

    @property
    def result_info(self) -> dpf.core.ResultInfo:
        return dpf.core.ResultInfo()

    @property
    def stream_type_name(self) -> str:
        return "dummy_stream"


def test_streams_container_add_stream(server_in_process, simple_bar):
    dummy_stream = DummyStream(file_path=simple_bar)

    sc = dpf.core.StreamsContainer(server=server_in_process)
    sc.add_stream(stream=dummy_stream, group=1, is_result=1, result=1)


def test_streams_container_add_stream_from_datasources(server_in_process, simple_bar):
    ds = dpf.core.DataSources(simple_bar, server=server_in_process)
    sc = dpf.core.StreamsContainer(data_sources=ds, server=server_in_process)
    dummy_stream = DummyStream(file_path=simple_bar)
    # No labels needed: the file path is matched against the DataSources entries.
    sc.add_stream(stream=dummy_stream)


def test_stream_release(server_in_process, simple_bar):
    """Stream.release() must close the file handle and set _handle to None."""
    dummy_stream = DummyStream(file_path=simple_bar)
    assert dummy_stream._handle is not None
    dummy_stream.release()
    assert dummy_stream._handle is None


def test_stream_release_frees_file(server_in_process, simple_bar):
    """After Stream.release() the underlying file must be deletable (OS handle fully freed)."""
    simple_bar = Path(simple_bar)
    copy_path = simple_bar.parent / (simple_bar.stem + "_stream_rel" + simple_bar.suffix)
    shutil.copyfile(simple_bar, copy_path)
    dummy_stream = DummyStream(file_path=copy_path, server=server_in_process)
    sc = dpf.core.StreamsContainer(server=server_in_process)
    sc.add_stream(stream=dummy_stream, group=1, is_result=1, result=1)
    dummy_stream.release()
    copy_path.unlink()  # Would raise PermissionError on Windows if the handle were still open
