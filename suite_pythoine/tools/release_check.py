"""Target 1.3.9: cumulative ZIP, bridge and routing consistency checks."""
from suite_pythoine.qa.zip_contract_134 import run_candidate_checks
from suite_pythoine.qa.catalogue_134_routing import CatalogueRoutingTests

if __name__ == '__main__':
    run_candidate_checks("1.3.9")
    import unittest
    from suite_pythoine.qa.developer_handoff_131 import DeveloperHandoffTests
    from suite_pythoine.qa.delegated_intake_132 import DelegatedIntakeTests
    from suite_pythoine.qa.organisation_c01_regressions import OrganisationTests, NativeOrganisationTests
    from suite_pythoine.qa.organisation_c02_regressions import CustomTests, NativeCustomTests
    from suite_pythoine.qa.organisation_c03_regressions import ClosureTests, NativeClosureTests
    from suite_pythoine.qa.dashboard_settings_135 import DashboardSettingsTests, NativeDashboardSettingsTests
    from suite_pythoine.qa.factory_136_compatibility import FactoryCompatibilityTests
    from suite_pythoine.qa.component_refresh_138 import ComponentRefreshTests
    from suite_pythoine.qa.retired_organisation_139 import CorrectiveTests, NativeCorrectiveTests
    suite = unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(cls) for cls in (DeveloperHandoffTests, DelegatedIntakeTests, CatalogueRoutingTests, OrganisationTests, NativeOrganisationTests, CustomTests, NativeCustomTests, ClosureTests, NativeClosureTests, DashboardSettingsTests, NativeDashboardSettingsTests, FactoryCompatibilityTests, ComponentRefreshTests, CorrectiveTests, NativeCorrectiveTests)])
    result = unittest.TextTestRunner().run(suite)
    if not result.wasSuccessful():
        raise SystemExit(1)
    raise SystemExit('RELEASE BLOCKED: native Qt, current standalone manifest corpus and complete real-package qualification outstanding; use qa.zip_contract_134 for headless candidate checks')
