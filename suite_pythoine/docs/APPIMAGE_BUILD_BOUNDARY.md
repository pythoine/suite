# Suite Pythoine 1.0.6 — in-Suite AppImage Builder boundary

This is an internal source ownership note, not an external Factory build guide.

- `appimage_build/appimage_build_wizard.py` retains the original Qt build workflow,
  exact-source staging, artifact verification, install/commit and rollback logic.
- `appimage_build/appimage_build_controller.py` retains the original Developer Mode
  gate, Linux/identity/source preflight, wizard construction, callbacks, desktop
  reconciliation, inventory refresh and completion-status logic.
- `appimage_build/host_contract.py` documents the callback and state interface
  that the existing `SuiteWindow` supplies. It is imported only by type checkers.
- The original public `SuiteWindow` build/desktop methods remain delegates.
- `developer/developer_controller.py` remains the sole Developer Mode state owner.
- `ui/pages/version_history_page.py` retains the existing Developer-only Build /
  Rebuild button and availability/visibility behavior.
- `appimage_wizard.py` and `appimage_inspection.py` are **installation** modules,
  not the integrated AppImage **build** subsystem.
- The separate external Factory handles release packaging of Suite itself.

Scope: interface clarification and acceptance, not an algorithm or transaction
rewrite. Historical source projection and the full static QA must pass.
Real Fedora/KDE build, Qt callback lifecycle and rollback tests are still required
for runtime acceptance; simulated/headless tests cannot establish that parity.
