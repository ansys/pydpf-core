.. _user_guide_troubleshooting:

===============
Troubleshooting
===============
This page explains how to resolve the most common issues encountered when
using PyDPF-Core. It also includes suggestions for improving scripts.

.. _user_guide_troubleshooting_gcc12:

GCC 12 dependencies
--------------------
Starting with Ansys 2026 R1, DPF on Linux requires the C++ runtime libraries of GCC 12
(``libstdc++.so.6`` and ``libgcc_s.so.1``). On systems whose default C++ runtime is older,
importing ``ansys-dpf-core`` or starting a DPF server can fail when loading the DPF libraries
with an error such as:

.. code-block:: text

    libDataProcessingCore.so: /lib64/libstdc++.so.6: version `GLIBCXX_3.4.29' not found

The error can also mention another ``GLIBCXX_3.4.xx`` version, another DPF library, or a
plugin such as ``Ans.Dpf.CFF``.

To resolve this issue, set the ``LD_PRELOAD`` environment variable to the C++ runtime libraries
shipped with the Ansys installation before starting Python or the DPF server. A DPF server
started from Python inherits this environment variable.

The following settings use the ``AWP_ROOT###`` environment variable, where ``###`` is the
three-digit Ansys version, such as ``261``. Because the Ansys installer does not always define
this variable on Linux, define it explicitly if needed:

.. code-block:: bash

    export AWP_ROOT261=/path/to/ansys_inc/v261

The following settings have been tested on the supported Linux platforms:

.. list-table::
   :header-rows: 1
   :widths: 15 35 50

   * - Ansys release
     - Operating system
     - ``LD_PRELOAD`` setting
   * - 2026 R1
     - Ubuntu 24.04
     - Do not set ``LD_PRELOAD``.
   * - 2026 R1
     - Other supported Linux distributions
     - ``export LD_PRELOAD=$AWP_ROOT261/Framework/bin/Linux64/libstdc++.so.6``
   * - 2027 R1
     - Red Hat Enterprise Linux 8 and 9
     - ``export LD_PRELOAD=$AWP_ROOT271/Framework/bin/Linux64/libstdc++.so.6:$AWP_ROOT271/aisol/lib/linx64/libgcc_s.so.1``
   * - 2027 R1
     - Red Hat Enterprise Linux 10 and SUSE Linux Enterprise Server 15
     - ``export LD_PRELOAD=$AWP_ROOT271/Framework/bin/Linux64/libstdc++.so.6``
   * - 2027 R1
     - Ubuntu 24.04 and SUSE Linux Enterprise Server 16
     - Do not set ``LD_PRELOAD``.

For a standalone DPF Server installation, the same libraries are located relative to the root
folder of the standalone server, such as ``/path/to/standalone/ansys/dpf/server_2027_1_pre0``:
``Framework/bin/Linux64/libstdc++.so.6`` and ``aisol/lib/linx64/libgcc_s.so.1``. Set
``AWP_ROOT###`` to this root folder, or replace ``$AWP_ROOT###`` with it in the preceding
settings.

Alternatively, use an operating system whose default C++ runtime comes from GCC 12 or later,
such as Ubuntu 24.04.

.. _user_guide_troubleshooting_server_issues:

Server issues
-------------

Start the DPF server
~~~~~~~~~~~~~~~~~~~~~
When using PyDPF-Core to start the server with the
:py:meth:`start_local_server() <ansys.dpf.core.server.start_local_server>` method
or when starting the server manually with the ``Ans.Dpf.Grpc.sh`` or ``Ans.Dpf.Grpc.bat``
file, a Python error might occur: ``TimeoutError: Server did not start in 10 seconds``.
This kind of error might mean that the server or its dependencies were not found. Ensure that
the ``AWP_ROOT{VER}`` environment variable is set when using DPF from an Ansys unified install,
where ``VER`` is the three-digit numeric format for the version, such as ``221`` or ``222``.

Connect to the DPF server
~~~~~~~~~~~~~~~~~~~~~~~~~
If an issue appears while using PyDPF code to connect to an initialized server with the
:py:meth:`connect_to_server() <ansys.dpf.core.server.connect_to_server>` method, ensure that the
IP address and port number that are set as parameters are applicable for a DPF server started
on the network.

Import the ``pydpf-core`` package
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Assume that you are importing the ``PyDPF-Core`` package:

.. code-block:: default

    from ansys.dpf import core as dpf

If an error lists missing modules, see :ref:`ref_compatibility`.
For ``PyDPF-Core``0.10.0, the `ansys.grpc.dpf <https://pypi.org/project/ansys-grpc-dpf/>`_ module
should always be synchronized with its server version.

.. _user_guide_troubleshooting_model_issues:




Model issues
------------

Invalid UTF-8 error
~~~~~~~~~~~~~~~~~~~
Assume that you are trying to access the :class:`ansys.dpf.core.model.Model` class.
The following error might be raised:

.. code-block:: default

    [libprotobuf ERROR C:\.conan\897de8\1\protobuf\src\google\protobuf\wire_format_lite.cc:578] 
    String field 'ansys.api.dpf.result_info.v0.ResultInfoResponse.user_name' contains invalid UTF-8 
    data when serializing a protocol buffer. Use the 'bytes' type if you intend to send raw bytes.

Invalid UTF-8 data is preventing the model from being accessed. To avoid this error, ensure that
you are using PyDPF-Core version 0.3.2 or later. While a warning is still raised, the invalid UTF-8
data should not prevent you from using the :class:`ansys.dpf.core.model.Model` class.

Then, with result files reproducing this issue, you can prevent the warning from being raised with:

.. code-block:: default

    from ansys.dpf import core as dpf
    dpf.settings.set_dynamic_available_results_capability(False)
	
However, the preceding code disables the reading and generation of the available results for the model.
Any static results that are available for the model are used instead.

.. _user_guide_troubleshooting_plotting_issues:

Plotting issues
---------------

When trying to plot a result with DPF, the following error might be raised:

.. code-block:: default

    ModuleNotFoundError: No module named 'pyvista'

In that case, install `PyVista <https://pyvista.org/>`_` with this command:

.. code-block:: default

    pip install pyvista

Another option is to install PyVista along with PyDPF-Core. For more information, see 
:ref:`Install with plotting capabilities<target_to_install_with_plotting_capabilities>`

.. _user_guide_troubleshooting_performance_issues:

Performance issues
------------------

Get and set a field's data
~~~~~~~~~~~~~~~~~~~~~~~~~~
Using the :py:class:`Field<ansys.dpf.core.field.Field>` class to get or set field data entity
by entity can be slow if the field's size is large or if the server is far from the Python client.
To improve performance, use the :py:meth:`as_local_field()<ansys.dpf.core.field.Field.as_local_field>`
method in a context manager to bring the field data from the server to your local machine. For an
example, see :ref:`ref_use_local_data_example`.

Autocompletion in notebooks
~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Autocompletion in Jupyter notebook can sometimes be slow for large models. The interpreter might
evaluate the getters of some properties when the tab key is pressed. To disable this capability, use the
:py:meth:`disable_interpreter_properties_evaluation()<ansys.dpf.core.settings.disable_interpreter_properties_evaluation>`
method:

.. code-block:: default

    from ansys.dpf import core as dpf
    dpf.settings.disable_interpreter_properties_evaluation()

Additional help resources
-------------------------

You can find additional assistance via the following means.

Start a discussion
~~~~~~~~~~~~~~~~~~

Complex topics may require a discussion. Whether you want to know how to use
PyDPF-Core for solving your specific problem or you have a suggestion for a new
feature, a discussion is a good place to start.

You can open a new discussion in the `PyDPF-Core discussions`_ section.

Post issues
~~~~~~~~~~~

Use the `PyDPF-Core issues`_ page to submit questions, report bugs, and request new features. When possible, you should use these issue templates:

- Bug, problem, error: For filing a bug report
- Documentation issue: For requesting modifications to the documentation
- Adding an example: For proposing a new example
- New feature: For requesting enhancements to the code

If your issue does not fit into one of these template categories, you can click the link for opening a blank issue.
To reach the project support team, email pyansys.core@ansys.com.


Ansys developer ecosystem resources
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Ansys also has an extensive developer ecosystem where you can find assistance for a variety of issues.

- `Developer Portal`_: Blog posts, documentation, and guide
- `Developer Forum`_: Scripting and usage support for PyAnsys and other Ansys developer tools
- `Ansys Innovation Space`_: Product support forum and training materials
- `Ansys Learning Hub`_: Training, courses and learning plans
