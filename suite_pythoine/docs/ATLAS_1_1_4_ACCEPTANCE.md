# Pythoine Atlas 1.1.4 — Live acceptance checklist

These tests require a PyQt6 Qt6 desktop environment. No checkbox is pre-accepted.

- [ ] Launch Suite Pythoine from source under Fedora KDE Wayland and X11; exit without Qt warnings or core dump.
- [ ] Dashboard renders at 1180×760 and minimum 850×560 with no clipped hero, metrics, search or action buttons.
- [ ] Verify dark/light/system changes (including external KDE Dark → Light → Dark) with existing Dashboard cards, sidebar, floating launcher and Application Details pages open.
- [ ] Verify text/icon contrast and native button/dialog styles under each mode; Atlas surfaces must repaint without dark-text-on-dark-surface artefacts.
- [ ] Verify grid/list switching, sorting, searching and component signal routing; no inventory rescan on keystrokes.
- [ ] Verify Sidebar Left, Right, Floating and hidden modes, including saved splitter width and keyboard navigation.
- [ ] Verify all card actions (New/Open/Launch/Details) and drag-drop and URL routing against baseline.
- [ ] Verify Application Detail, current version, desktop integration and installed-app management controls retain their actions.
- [ ] Verify Portable installation, AppImage installation, removal, rollback and Recovery with fixture assets; these engine paths must remain unchanged.
- [ ] Verify source PNG assets remain identical and their alpha/transparency is preserved.

**Release status:** source candidate; appearance and live UI acceptance pending.
