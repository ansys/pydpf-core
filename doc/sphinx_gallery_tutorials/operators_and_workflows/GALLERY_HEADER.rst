.. _ref_tutorials_operators_and_workflows:

=========================================
Process data with operators and workflows
=========================================

An operator is the main object used to create, transform, and stream data in DPF.

They can perform different modifications of the data: direct mathematical operations,
averaging on the mesh, changes in the model locations... They can also be chained
together to create workflows for more complex operations and customizable results.

The tutorials in this section present how to create and use these operators and
workflows in PyDPF-Core.

.. grid:: 1 1 3 3
    :gutter: 2
    :padding: 2
    :margin: 2

    .. grid-item-card:: Use operators
        :text-align: center
        :class-header: sd-bg-light sd-text-dark
        :class-footer: sd-bg-light sd-text-dark

        This tutorial shows how to use DPF operators.

        +++
        Coming soon

    .. grid-item-card:: Create workflows
        :text-align: center
        :class-header: sd-bg-light sd-text-dark
        :class-footer: sd-bg-light sd-text-dark

        This tutorial shows how to create and run DPF workflows.

        +++
        Coming soon

    .. grid-item-card:: Control operator evaluation and invalidation
        :link: ref_tutorials_operators_and_workflows_operator_evaluation_and_invalidation
        :link-type: ref
        :text-align: center

        Learn when DPF operators compute their outputs, how they cache them, and how to
        force a new computation when DPF cannot detect a change.

.. raw:: html

   <style>.sphx-glr-thumbnails { display: none; }</style>
