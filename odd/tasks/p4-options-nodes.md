# P4 — Generalize the *_options dialogs and node classes

Large ODD task. Source: maintainer-approved refactor plan (P4 of P1–P4).

## Specs

S1: "Evaluá qué se puede refactorizar para mejorar este aspecto" — reduce the
repetitive structure of the 26 `*_options` methods (~1,500 lines,
`lib/electricalGraph.py`) and the 26 node classes (`lib/main_components.py`).
S2: Requirement from maintainer: old `.egs` session files (from earlier
versions) must keep working — the pickle format and its migration shims must
not break (may be dropped in the future only by explicit decision).
S3: No behavior change: every dialog must keep the same widgets, wiring and
net mutation effects it has today (verified per element type before/after).
S4: The refactor must be covered by tests written BEFORE generalizing
(round-trip .egs session test and per-element options tests).
S5: Review findings R2-001/R2-002/R3-001/R3-002 (test hygiene from the
cc6cc3f review) are addressed as the preamble.

## Tasks

T1 (S5): Test hygiene: absolute-path assertion, failure-path-only quit,
docstring notes. Commit: pending
T2 (S4): .egs round-trip test: build a net with representative elements,
save/open/save again, assert equivalence. Commit: pending
T3 (S4): Map the 26 *_options methods and node classes (explorer report)
into a spec table for the dispatcher design. Commit: pending (doc only)
T4 (S1,S3): Design + implement the options dispatcher (spec-driven) behind
the existing method names, element group by element group, green tests per
group. Commit: pending
T5 (S1,S3): Generalize shared node-class boilerplate in main_components.py.
    DONE 2026-12-06: FlippableNodeMixin (13 identical flip() overrides;
    BaseNode2.flip() stays a no-op because the flip_nodes hotkey calls
    flip() on any selected node), connected_to_network default (single-port)
    + _connected_ports_product helper (9 two-port + 2 three-port classes),
    generic all-ports node_switch_connected in BaseNode2 (8 overrides),
    BaseNode2.add_spin_widget() replacing 21 QSpinBoxWrapper boilerplate
    blocks. Manual ImageWrapper blocks left as-is (non-equivalent variants:
    resource vs file-path styles, set_model differences). Equivalence proven
    by normalized-AST method-body comparison + full widget-state dump
    (tests/dump_node_widgets.py) identical before/after.
T6 (S2,S3): Full verification: all tests + boot smoke + user GUI
confirmation on real old .egs files. Commit: pending
    PARTIAL 2026-12-06: version bumped to 0.0.8.24.dev2 (maintainer noted
    .dev1 is already the latest on the remote; DATE 2026-12-06 in
    version.py). Full suite green (7/7 incl. boot smoke). PENDING: maintainer
    GUI confirmation on real old .egs session files before packaging.

## Log

L1: (user, verbatim) "El desarrollo lo hago en Linux (no Windows), aunque la
app debe ser multiplataforma." — context for test portability decisions.
L2: (user, verbatim) "OK. Aplicá todas las mejoras propuestas de Reliability."
L3: (user, verbatim) "Avanzá con P4" — authorizes starting P4 including the
review-follow-up hygiene as preamble.

## Log (continuación)

L4: (user, verbatim) "Los switches se conectan como decís. Con DCLine también debe
poder conectarse manualmente, aunque estoy viendo que hay un bug ahí, porque si la
conecto manualmente, no se agrega a la red de pandapower, o al menos no se ven en
los DataFrame que muestra la app. Arreglá este fallo."
L5: (user, verbatim) "Los FACTS se pueden conectar manualmente, mientras que los
TCSC también se pueden agregar desde el diálogo que se abre cuando desde la UI se
conectan 2 buses."
L6: FIX DCLine manual connection: root cause — the whole element-creation group
(DCLine, impedance, gen, load, ward, storage, switch, FACTS; ~950 lines) was
nested at 12sp inside the `elif bus->StdLine` body of connection_changed(), so
the DCLine branches were unreachable; additionally the DCLine branch required
node_to==BusDCNode, contradicting allowed_connections ({Bus,DCLine}) and
pandapower's dcline model (both ends are AC buses). Fix: dedent the group to
chain level + condition BusDCNode->BusNode. `git diff -w` shows only the
condition change. Tests: options harness 17/21 green (DCLine unskipped),
round-trip + boot smoke + full suite green.
L7: T4 step 2 — new generic runner run_options_dialog() (load props -> same-named
dialog widgets -> on accept: props + net write with save_rounding/int_fields/
net_round parameters). Converted: ward_options, xward_options, line_options,
dcline_options (bodies now one call each). Harness green (17/21), full suite +
boot smoke green. Next: motor/storage/impedance conversion (nan_opt fields),
then T5.
L8: T4 step 3 — runner extended (bool_fields, text_fields, nan_opt_fields with
'<name>_check' widgets, range_fields clamps, pre_dialog hook, save_rounding as
per-field dict). Converted: motor_options (4 nan-opt fields), storage_options
(per-field rounding 5/6, controllable bool, type text, p/q range clamps),
impedance_options (symmetry pre-checks hook, net round 5). Harness green,
full suite + boot smoke green. Converted so far: 7/26.
L9: T4 step 4 — runner: enum_fields (setCurrentIndex/currentIndex), none_opt_fields
(None variant), per-field nan rounding via save_rounding dict, None-safe
range/widget_sync, guard_connected flag. Converted: aload, load, shunt (int
step/max_step, none-opt vn_kv, max-only clamps), sgen (5 nan-opt, 2 enums incl.
generator_type with None), switch (no guard, in_ka nan round 6, z_ohm round 6).
14/26 converted; remaining bespoke: bus, bus_dc, stdline, stdtransformer,
transformer, transformer3w, stdtransformer3w, svc, ssc, tcsc, vsc.
All tests + boot smoke green.
L10: FACTS (svc/ssc/tcsc/vsc) + stdline conversions REVERTED to original bodies:
the FACTS dialogs have cross-coupled spinbox signals (min/max angle <-> firing
angle) that the generic load order disturbs (net angles reset to 90), and
stdline has no harness case proving equivalence. Principle applied: no
conversion without a passing behavior pin (S3). Final T4 state: 14 proven
conversions; bespoke by decision: bus, bus_dc (non-blocking open), trafo,
trafo3w, stdtrafo, stdtrafo3w (tap family + std tables), svc, ssc, tcsc, vsc
(mode-driven dialogs); stdline pending its own harness case.
L11: BUGFIX (user-reported): deleting a DC Bus from the GUI crashed with
AttributeError input_port2 - BusDCNode.node_switch_connected() summed the
4-port BusNode's secondary ports (commented out in BusDC). Fixed: use only
input_port/output_port. Regression test added (switch attached + full
remove_bus_dc flow). All tests + boot smoke green.
L12: Native review of 7f87d5a stopped at preflight (lens_context_budget_exceeded:
the ~950-line re-indentation inflates the diff beyond the reviewer context
budget). Maintainer decision: leave this exact candidate unreviewed; the test
suite (round-trip + options harness + boot smoke) covers it. Future smaller
commits get reviewed normally.
L13: T5 baseline repair (pre-existing failures at HEAD, not caused by T5):
(1) test_bus_dc_switch_connected_and_removal used a bare create_node, which
never assigns bus_index (only add_bus_dc does); it passed before only because
an older pandapower did not validate create_switch(bus=None). Fixed to use
add_bus_dc() and membership assertion (same bus on both switch ports yields
the switch twice, as with BusNode).
(2) Discovered app-level gap: current pandapower 3.x keeps DC buses in the
separate net.bus_dc table, so pp.create_switch cannot attach a switch
element to a DC bus — attaching a switch to a DC bus fails at runtime.
Reported to the maintainer; the test stubs create_switch to pin the
node-level regression.
(3) remove_bus_dc now dedupes node_switch_connected() results (a switch on
more than one port was deleted twice, crashing with a model KeyError).
Committed as 9457512.
L14: Native reviews of the T5 work (smaller candidates after the accumulated
cc6cc3f..HEAD range stopped at preflight with lens_context_budget_exceeded;
7f87d5a stays unreviewed per L12): lineage review-9b1e35f1fbf7e39d (T5,
9457512..bd36e7f, medium tier, risk/readability/reliability) APPROVED with
8 advisory findings (add_spin_widget widget_type param actually takes an
instance; QSpinBoxWrapper tap_pos/Tap defaults implicitly load-bearing for
trafo classes; FlippableNodeMixin is a concrete base, not a protocol;
connected_to_network name reads boolean but returns a count and a portless
node raises instead of returning 0; dump tool embeds slot-probe failures as
data instead of failing hard and has no stored baseline/assertions). Lineage
review-134fce6319d02135 (faa2e52..HEAD, medium tier, risk/reliability)
APPROVED with 3 advisory findings (membership assertion no longer pins
switch multiplicity/ordering; dump tool gives no automated CI protection;
slot probe swallows wiring regressions as data). All informational, no
corrections; both acknowledgements burned (approved authority consumed).
L15: MAINTAINER DECISION + FIX (switches on DC buses): pandapower 3.x has no
DC-side switch support (no switch table for net.bus_dc; 'todo if dc switches
are added' in its build_bus.py) and create_switch validates the bus against
net.bus, so a DC-bus index could silently attach a switch to an unrelated AC
bus with the same index. Options A (guard) / B (decorative switch) /
C (simulate DC switching) / D (document only) presented; maintainer chose A:
includes_switch() now rejects BusDC node_bus with a clear QMessageBox and
creates neither a SwitchNode nor a net element. Legacy-session switches
attached at graph level still get cleaned up by remove_bus_dc (remove_switch
tolerates a missing net element). Regression test added; the BusDC removal
test now wires a legacy-style switch at graph level instead of stubbing
create_switch.
