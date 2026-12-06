"""Dump the custom-widget state of every registered node class.

Builds each node type in an offscreen GUI-mode graph (same bootstrap as the
round-trip test) and records, per class, every QSpinBoxWrapper/ImageWrapper
attribute with its full configuration: wrapper name/label, widget type,
decimals/min/max/step/value, image style, and whether changing the widget
value fires the connected slot (visible as a node-property change).

Used as an equivalence pin for the node-boilerplate refactor (feature P4
T5): run it before and after the refactor and diff the JSON output.

Run with the development venv:

    QT_QPA_PLATFORM=offscreen python tests/dump_node_widgets.py [out.json]
"""

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'src', 'electricalsim')
sys.path.insert(0, SRC)
sys.path.insert(0, HERE)

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from lib.main_components import ImageWrapper, QSpinBoxWrapper  # noqa: E402


def describe_spin(attr_name, wrapper, node):
    widget = wrapper.get_custom_widget()
    info = {
        'attr': attr_name,
        'class': 'QSpinBoxWrapper',
        'name': wrapper.get_name(),
        'label': wrapper.get_label(),
        'widget_type': type(widget).__name__,
        'minimum': float(widget.minimum()),
        'maximum': float(widget.maximum()),
        'single_step': float(widget.singleStep()),
        'value': float(widget.value()),
    }
    if hasattr(widget, 'decimals'):
        info['decimals'] = widget.decimals()

    # Pin the valueChanged slot: changing the widget value must update the
    # node property the wrapper is named after (the slot also writes the
    # net when an element index exists; here indices are always None).
    prop = wrapper.get_name()
    before = node.get_property(prop)
    try:
        current = widget.value()
        if isinstance(current, int):
            target = current + 1
        else:
            target = current + 0.5
            if math.isnan(target):
                target = 1.0
        widget.setValue(target)
        info['slot_updates_property'] = node.get_property(prop) != before
    except Exception as exc:  # noqa: BLE001
        info['slot_probe_error'] = repr(exc)
    return info


def describe_image(attr_name, wrapper):
    return {
        'attr': attr_name,
        'class': 'ImageWrapper',
        'name': wrapper.get_name(),
        'value': wrapper.get_value(),
    }


def dump(output_path=None):
    from test_egs_roundtrip import build_graph

    graph = build_graph()
    out = {}
    for ident in sorted(graph.registered_nodes()):
        node = graph.create_node(ident, name=ident.split('.')[0], pos=(0, 0))
        widgets = {}
        for attr_name in sorted(vars(node)):
            wrapper = vars(node)[attr_name]
            if isinstance(wrapper, QSpinBoxWrapper):
                widgets[attr_name] = describe_spin(attr_name, wrapper, node)
            elif isinstance(wrapper, ImageWrapper):
                widgets[attr_name] = describe_image(attr_name, wrapper)
        out[ident] = widgets
        graph.remove_node(node)

    if output_path:
        with open(output_path, 'w', encoding='utf-8') as fh:
            json.dump(out, fh, indent=1, sort_keys=True, default=repr)
    return out


if __name__ == '__main__':
    result = dump(sys.argv[1] if len(sys.argv) > 1 else None)
    print(json.dumps(result, indent=1, sort_keys=True, default=repr))
