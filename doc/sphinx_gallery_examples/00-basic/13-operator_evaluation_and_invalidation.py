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

"""
.. _ref_operator_evaluation_example:

Operator evaluation and invalidation
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

DPF operators compute their outputs only when you request them, and they cache
these outputs. When you request an output again, the operator gives the cached
output and does not compute again. This saves time when you request the same
output more than once, or when several operators use the same output.
DPF computes again only when an input connection changes.

This example shows this default behavior. It also shows two cases where DPF
cannot see a change, and how to use :func:`Operator.invalidate()
<ansys.dpf.core.dpf_operator.Operator.invalidate>` or the ``force_recompute``
argument to get up-to-date outputs.

.. note::
    This example requires DPF 2027.2.0pre0 (ansys-dpf-server-2027-2-pre0) or above.

"""

# Import the necessary modules
from pathlib import Path
import shutil
import tempfile

from ansys.dpf import core as dpf
from ansys.dpf.core import examples

###############################################################################
# Create an operator
# ~~~~~~~~~~~~~~~~~~
# Create a field with three values and connect it to a ``scale`` operator.
# The operator does not compute anything yet, so its status is
# ``not_up_to_date``.

# Create a Field
my_field = dpf.fields_factory.create_scalar_field(num_entities=3)
my_field.data = [1.0, 2.0, 3.0]

# Create the scale operator and connect its inputs
scale_op = dpf.operators.math.scale(field=my_field, weights=2.0)
print(scale_op.status)

###############################################################################
# Request the output
# ~~~~~~~~~~~~~~~~~~
# When you request the output, the operator computes it and caches it.
# The status changes to ``up_to_date``. If you request the output again,
# the operator gives the cached output and does not compute again.

# Get the output
print(scale_op.eval().data)
print(scale_op.status)

###############################################################################
# Change an input connection
# ~~~~~~~~~~~~~~~~~~~~~~~~~~
# When you connect a new input, DPF marks the operator as not up to date.
# The next request computes the output again with the new input.

# Connect a new weight
scale_op.inputs.weights.connect(3.0)
print(scale_op.status)

# Get the output computed with the new weight
print(scale_op.eval().data)

###############################################################################
# Change connected data in place
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# If you change the values of the connected field, the input connection does
# not change. DPF cannot see this change, so the status stays ``up_to_date``
# and the operator gives its cached output.

# Change the values of the connected Field
my_field.data = [10.0, 20.0, 30.0]
print(scale_op.status)
print(scale_op.eval().data)

###############################################################################
# Force the operator to compute again
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Use ``force_recompute=True`` to compute the output again. All the methods
# that evaluate an operator accept this argument.
#
# With ``eval()``, the operator computes again and returns its first output:

# Compute the output again with eval()
print(scale_op.eval(force_recompute=True).data)

###############################################################################
# With an output of the operator, the operator computes again and returns this
# output:

# Change the values of the connected Field and compute the output again
my_field.data = [100.0, 200.0, 300.0]
print(scale_op.outputs.field(force_recompute=True).data)

###############################################################################
# With ``get_output()``, the operator computes again and returns the output
# on the given pin, as the given type:

# Change the values of the connected Field and compute the output again
my_field.data = [1000.0, 2000.0, 3000.0]
forced_field = scale_op.get_output(pin=0, output_type=dpf.types.field, force_recompute=True)
print(forced_field.data)

###############################################################################
# With ``run()``, the operator computes again but returns nothing. Then, get
# the output from the cache without computing again:

# Change the values of the connected Field and compute the output again
my_field.data = [1.0, 1.0, 1.0]
scale_op.run(force_recompute=True)
print(scale_op.status)
print(scale_op.outputs.field().data)

###############################################################################
# Change a result file on disk
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# A solver can write new results to the same result file. DPF cannot see
# this change either. To show this, copy a result file to a temporary folder
# and compute the maximum norm of the displacement.

# Copy a result file to a temporary folder
result_path = Path(tempfile.mkdtemp()) / "result.rst"
shutil.copy(src=examples.find_simple_bar(), dst=result_path)

# Create the operators
my_data_sources = dpf.DataSources(result_path=str(result_path))
displacement_op = dpf.operators.result.displacement(data_sources=my_data_sources)
norm_op = dpf.operators.math.norm_fc()
max_op = dpf.operators.min_max.min_max_fc()

# Chain the operators: connect each input to the output of the previous operator
norm_op.inputs.fields_container.connect(displacement_op.outputs.fields_container)
max_op.inputs.fields_container.connect(norm_op.outputs.fields_container)

# Get the maximum norm of the displacement
print(max_op.outputs.field_max().data)

###############################################################################
# .. note::
#     Connect the output itself, ``displacement_op.outputs.fields_container``.
#     Do not call it: ``displacement_op.outputs.fields_container()`` computes
#     the output and connects only the resulting data. The operators are then
#     not chained, and ``invalidate()`` cannot reach the next operators.

###############################################################################
# Replace the result file with different results. The operators give their
# cached outputs.

# Replace the result file
shutil.copy(src=examples.find_static_rst(), dst=result_path)
print(max_op.outputs.field_max().data)

###############################################################################
# ``force_recompute=True`` on ``max_op`` is not sufficient: it computes only
# ``max_op`` again, with the cached outputs of the operators before it.
# Call ``invalidate()`` on the operator that reads the file. DPF then marks
# this operator and all the operators that use its outputs as not up to date.

# Invalidate the operator that reads the file
displacement_op.invalidate()
print(max_op.status)

# Get the maximum norm of the displacement from the new results
print(max_op.outputs.field_max().data)

###############################################################################
# Summary
# ~~~~~~~
# - An operator computes its outputs when you request them, and caches them.
#   The cache prevents unnecessary computations.
# - A new input connection makes DPF compute the outputs again.
# - DPF cannot see changes to connected data in place, or changes to files
#   on disk. In these cases, use ``force_recompute=True`` or ``invalidate()``.
# - ``force_recompute=True`` works with ``eval()``, ``run()``, ``get_output()``
#   and the outputs of the operator, for example ``outputs.field()``.
# - ``invalidate()`` and ``force_recompute=True`` affect the operator and the
#   operators that use its outputs. To compute a whole chain again, invalidate
#   the first operator of the chain.
