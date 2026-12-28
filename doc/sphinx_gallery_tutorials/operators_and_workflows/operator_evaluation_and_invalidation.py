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

# _order: 1
"""
.. _ref_tutorials_operators_and_workflows_operator_evaluation_and_invalidation:

Control operator evaluation and invalidation
============================================

Learn when DPF operators compute their outputs, how they cache them, and how to
force a new computation when DPF cannot detect a change.

DPF operators compute their outputs only when you request them, and they cache
these outputs. When you request an output again, the |Operator| returns the
cached output instead of computing it again. This saves time when you request
the same output more than once, or when several operators use the same output.
DPF computes again only when an input connection changes.

This tutorial shows this default behavior. It then shows two cases where DPF
cannot detect a change, and how to use the ``force_recompute`` argument or
:func:`Operator.invalidate() <ansys.dpf.core.dpf_operator.Operator.invalidate>`
to get up-to-date outputs.

.. note::

    This tutorial requires DPF 2027.2.0pre0 or above.
"""
###############################################################################
# Import the required modules
# ---------------------------
#
# Import the ``ansys.dpf.core`` module, the ``examples`` module to get a result
# file, and the standard library modules used to copy this file to a temporary
# folder.

from pathlib import Path
import shutil
import tempfile

from ansys.dpf import core as dpf
from ansys.dpf.core import examples

###############################################################################
# Create an operator
# ------------------
#
# Create a |Field| with three values and connect it to a ``scale`` operator.
# The operator does not compute anything yet, so its ``status`` is
# ``not_up_to_date``.

# Create a Field with three values
my_field = dpf.fields_factory.create_scalar_field(num_entities=3)
my_field.data = [1.0, 2.0, 3.0]

# Create the scale Operator and connect its inputs
scale_op = dpf.operators.math.scale(field=my_field, weights=2.0)

# Print the status of the Operator
print(scale_op.status)

###############################################################################
# Request the output
# ------------------
#
# When you request the output, the operator computes it and caches it. Its
# ``status`` changes to ``up_to_date``. If you request the output again, the
# operator returns the cached output and does not compute again.

# Evaluate the Operator and print the output data
print(scale_op.eval().data)

# Print the status of the Operator
print(scale_op.status)

###############################################################################
# Change an input connection
# --------------------------
#
# When you connect a new input, DPF marks the operator as not up to date. The
# next request computes the output again with the new input.

# Connect a new weight
scale_op.inputs.weights.connect(3.0)

# Print the status of the Operator
print(scale_op.status)

# Evaluate the Operator with the new weight
print(scale_op.eval().data)

###############################################################################
# Change the connected data in place
# ----------------------------------
#
# If you change the values of the connected |Field|, the input connection does
# not change. DPF cannot detect this change, so the ``status`` stays
# ``up_to_date`` and the operator returns its cached output.

# Change the values of the connected Field
my_field.data = [10.0, 20.0, 30.0]

# Print the status of the Operator and its output
print(scale_op.status)
print(scale_op.eval().data)

###############################################################################
# Force the operator to compute again
# -----------------------------------
#
# Use ``force_recompute=True`` to compute the output again. All the methods
# that evaluate an operator accept this argument:
#
# - ``eval()`` computes again and returns the first output.
# - An output of the operator, such as ``outputs.field()``, computes again and
#   returns this output.
# - ``get_output()`` computes again and returns the output on the given pin, as
#   the given type.
# - ``run()`` computes again but returns nothing.
#
# Use ``eval()`` to compute again and get the first output.

# Evaluate the Operator again with eval()
print(scale_op.eval(force_recompute=True).data)

###############################################################################
# Use an output of the operator to compute again and get this output.

# Change the values of the connected Field
my_field.data = [100.0, 200.0, 300.0]

# Evaluate the Operator again from its output
print(scale_op.outputs.field(force_recompute=True).data)

###############################################################################
# Use ``get_output()`` to compute again and get the output on a given pin, as a
# given type.

# Change the values of the connected Field
my_field.data = [1000.0, 2000.0, 3000.0]

# Evaluate the Operator again with get_output()
forced_field = scale_op.get_output(pin=0, output_type=dpf.types.field, force_recompute=True)
print(forced_field.data)

###############################################################################
# Use ``run()`` to compute again without getting an output. Then, get the
# output from the cache without computing again.

# Change the values of the connected Field
my_field.data = [1.0, 1.0, 1.0]

# Run the Operator again
scale_op.run(force_recompute=True)

# Print the status of the Operator and get the cached output
print(scale_op.status)
print(scale_op.outputs.field().data)

###############################################################################
# Chain operators that read a result file
# ---------------------------------------
#
# A solver can write new results to the same result file. DPF cannot detect
# this change either. To show this, copy a result file to a temporary folder.
# Then, chain three operators to compute the maximum norm of the displacement:
#
# #. A ``displacement`` operator reads the result file through a |DataSources|.
# #. A ``norm_fc`` operator computes the norm of the displacement.
# #. A ``min_max_fc`` operator computes the maximum of the norm.

# Copy a result file to a temporary folder
result_file_path = Path(tempfile.mkdtemp()) / "result.rst"
shutil.copy(src=examples.find_simple_bar(), dst=result_file_path)

# Create the DataSources object
ds = dpf.DataSources(result_path=str(result_file_path))

# Create the Operators
displacement_op = dpf.operators.result.displacement(data_sources=ds)
norm_op = dpf.operators.math.norm_fc()
max_op = dpf.operators.min_max.min_max_fc()

# Chain the Operators: connect each input to the output of the previous Operator
norm_op.inputs.fields_container.connect(displacement_op.outputs.fields_container)
max_op.inputs.fields_container.connect(norm_op.outputs.fields_container)

# Get the maximum norm of the displacement
print(max_op.outputs.field_max().data)

###############################################################################
# .. note::
#
#     Connect the output itself, ``displacement_op.outputs.fields_container``.
#     Do not call it: ``displacement_op.outputs.fields_container()`` computes
#     the output and connects only the resulting data. The operators are then
#     not chained, and ``invalidate()`` cannot reach the next operators.

###############################################################################
# Change the result file on disk
# ------------------------------
#
# Replace the result file with different results. The operators do not detect
# the change and return their cached outputs.

# Replace the result file
shutil.copy(src=examples.find_static_rst(), dst=result_file_path)

# Get the maximum norm of the displacement
print(max_op.outputs.field_max().data)

###############################################################################
# Invalidate the operator that reads the file
# -------------------------------------------
#
# Using ``force_recompute=True`` on ``max_op`` is not enough: it computes only
# ``max_op`` again, with the cached outputs of the operators before it.
#
# Instead, call ``invalidate()`` on the operator that reads the file. DPF then
# marks this operator and all the operators that use its outputs as not up to
# date.

# Invalidate the Operator that reads the file
displacement_op.invalidate()

# Print the status of the last Operator of the chain
print(max_op.status)

# Get the maximum norm of the displacement from the new results
print(max_op.outputs.field_max().data)

###############################################################################
# Summary
# -------
#
# - An operator computes its outputs when you request them, and caches them.
#   The cache prevents unnecessary computations.
# - A new input connection makes DPF compute the outputs again.
# - DPF cannot detect changes to connected data in place, or changes to files
#   on disk. In these cases, use ``force_recompute=True`` or ``invalidate()``.
# - ``force_recompute=True`` works with ``eval()``, ``run()``, ``get_output()``
#   and the outputs of the operator, for example ``outputs.field()``.
# - ``invalidate()`` and ``force_recompute=True`` affect the operator and the
#   operators that use its outputs. To compute a whole chain again, invalidate
#   the first operator of the chain.
