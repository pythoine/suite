"""x2.8: authorized disabled palette + KDE theme persistence (Qt-free gate)."""
from __future__ import annotations

import ast
import hashlib
from pathlib import Path
from types import SimpleNamespace

from .theme_x28_compat import x27_source

ROOT = Path(__file__).resolve().parents[2]
PKG = ROOT / 'suite_pythoine'
X27_PRODUCTION_SHA256 = {'self_bootstrap.py': 'a11e65cb4b5c0dd60386f7e6d490d86b6fb73b4945e18e3c759d26d21b7818f6', 'suite_uninstall_worker.py': '11349c8dbefd6c02e3ca25dd09fd8ab791abd669b6a38908cf8f4a5e61a04488', 'editor_watcher.py': '46d12fb7dcb35bf4752653f57d0056d163e8ae0f08aa48188031d3d080460e42', 'perf_trace.py': '617d61d65a4e6626c1803db5a379d158ac552e405e82d5ef383259f69674c355', 'installer.py': 'd3bab55187892e68b65700c5ed5092ebe292afdeb1c222fa68399f02bb586da3', 'root_transition.py': '04088ce4be6c8c1fd087e28ba9f749bf3c94d58e71680d09eacec015efa9b0f5', 'config.py': '2b992d3a18d00837daf2e47b43731da19da075f450d519b83ce20ee303850ceb', 'app.py': 'cd3df6091551f7421b9fb5938f3d028386863533e6520db7620f75081d070a6c', 'version_history.py': 'f758e7928bcd6a8aefed610f54d5c7014c1eff8eab0bf24a2af51039db39850b', 'install_inspection.py': '5e02028c4f93ef8d810e81efec68d3b5f441b9f3360f6ac527dcd59ae22a4f06', 'appimage_inspection.py': 'b014f9a366ed6f9c2890a66f79bd3a7e4f2184c03df2b5902755503e3e01d448', 'asset_removal.py': 'c09283c8c6171057e0b2cdcda963829fae848784745748c0bd995e17dc107329', 'appimage_wizard.py': '30cc1d93cecd03815d86de742797476e339314f94903b0fb634d7419d8cad0c8', 'storage_layout.py': '5310804ae5cc817ae0df358168e1cebd93df4b67a081e74c97dcf5299fd169e4', 'suite_uninstall.py': '555d0bdcf97489503368c45291b37a16153ee4ea0f6cca644cfc027b9aaafb02', 'gui_errors.py': 'bb0640c8f8bce19722055177fbf7188b6fcfcfb416269535f9cbc1026018abca', 'self_update.py': 'd8d3a19c0ceee21e3d59496aa4f38cea1d5fc0d5ee8866b565349af4c5069f4f', 'migration_wizard.py': 'ac0e798f07f39c0ea1cc08f91be5cb9fc79227494347ec8723c7154d9d234b5e', 'storage_migration.py': '3648d0f4941cc7262b9661008e4a6a64d767f2ce831a177928e19d3a8a57c2a6', 'suite_self_restore_worker.py': 'f70892f10457706b6ecb4870875a88cb41c0e4c333b68b918167cfa4cfc56e96', 'versioning.py': '3f8b48a2957556b618bafdcb939a8210a15574ecdb6e4d72defad7da49b1a915', 'ui_titles.py': '23fbf126cdec44ac5ddf08c897c4a25ff0b54871e98c52a28fa12ae40281b705', 'operation_ui.py': 'de924e66ed6b487d1737dc6efd092a351c00d39bdf2b4e666e62887d5e00fb19', 'self_restore.py': '9600066432423b6bedc8ec240c68e5356646c72c35cf807a4b355a021e7ae466', 'registry.py': 'ab1517d47f2f6f35c955de04307705844bd0d1a4ba789c6b973217e3c6605f73', 'recovery_restore_wizard.py': '8a9b10d13130283d4c09a8542ca1e7835c7d1502e1c0277ca93354121e60eed2', 'install_wizard.py': '95a59a54678706a69f6b1762a79e1fe26ad5983fadc36846563c5dea8e66722b', 'recovery.py': 'ef6022441d845a8c489f1c798fedb2cca1787e17514bf59ce12a9da2f9cb7c5b', 'registry_retirement.py': '08f5d66eb7ab05f186939d1f18959a5de930736da183f7f21557e05c1d490a6f', 'installation_state.py': 'f014818e0706dfdefe129f4eda54592c5fe2772dc18be5ebff84d1672f85ea19', 'version_management.py': 'a1aca2487a0f1762db02c00c11d278d1abf6f50da9c38058b20eb1f8a6f3e5ce', 'purge_assets.py': '1d2f19b2c43bf2510f892851e76b8e2ca0f23c14883bf01ec88c0c016e1370ad', 'prune_policy.py': '91b0c15cbc9f456923aac99aa19bdca08457b7bc9088204d34ba0bd05597e8d2', 'purge_wizard.py': '2d18d849fdce23f704069904130aca1f615ade2f1f4f1050a2fdaa598d3f843a', 'appimage_build_wizard.py': '33cec36c89ccd90ff6dff0a1c5d75a4d828a30539e429ab22a662b82a65f7bcb', 'developer/developer_intake.py': '65e2a752347532af48c84326cc2e3da1da8e22807f02b18a325d4448ffe8d947', 'developer/developer_archive.py': 'ab11629a9e68cadda8b8c16963c48c270aa5c175a07c439e80b0b234b9b017d2', 'developer/developer_intake_vault.py': '9b3af996dd900485e3ac890be461986c89fdeb5a2362aeeba86ae408b780e75c', 'developer/developer_policy.py': '316f74a639d0d0300201338d028bd12251152b928280f64e617215b29e30283e', 'routing/routing_chooser.py': '3053015d481af01aefd93fd41bda4960cc84f6cb5a3c708c766f129d1d1444a9', 'routing/routing_index.py': 'b3eece1e3ebb64624a945500963dc774244b42e19c86e9d666eb3c0dc58327fe', 'routing/silent_dispatch.py': 'ed12b589d96f637086532fda8df7f416826fe4a1d1b1d7317e65f750c07518ca', 'store/store_bridge.py': 'ebda2a34fa34be937684c04cf0181059bf6b1cac1f3ce662fb7a90450b79d1a2', 'store/store_content.py': '1680417a6bd7427b0615660328027823bfc35fbef075826546542328839cef3b', 'ui/diagnostic_helpers.py': '050c2ca1a36bd0f78bef25ee54eac8df41bc6cf3454a10c76df824db68a1f389', 'ui/helpers.py': '8c319f7195d7ab7cb00af6435f60534261f0f2febf209d24efa9fdb13ed6a1b7', 'catalogue/component_policy.py': '91aeb7d848beeea4af4ab9f370dd303cfbfd7fac9a5920ffbb7b423c030ab8d1', 'catalogue/component_catalog.py': '00108bef483d3ae7218f284a9a3973c71b0db7aefaccef24ee51744580dac93f', 'runtime/runtime_paths.py': 'c3356768429619fdf527f84eada961803496fe881c5c89b4404bd521e8c993f6', 'runtime/runtime_launcher.py': '1d360644dd088f138ce2ebbeabc2735c22e026991d9e8a089f3a8464f36b2ffd', 'ui/shell/dashboard_model.py': '6671f6a2116727da5e4b5bd76ef9fecfd938e63ecb63fce4d373ecec3bea4d48', 'ui/shell/sidebar_launcher.py': '19efdd2fde4073ac1646571455b8ac966b52bc8416aa6a0c426169e08b230d25', 'ui/shell/sidebar_search.py': '291d3301c95c0815f310650e240e7fd0f5a5d72eed50b5b382e3e3408759e295', 'ui/shell/dashboard.py': '6d5c47556566f7bd655b0851c7f40ec1779d3459efa71632f009677ee20d80fa', 'ui/shell/suite_theme.py': '880f77b11d4e8d02cc46400d4f95b7ba136f3009be80bf95b45b43c583b65e15', 'ui/pages/application.py': '72a7ed7a366a2b0cbb08682b15fbdd19e0ed4874c1874adaa3b54931eee343c5', 'ui/pages/store_catalogue.py': '2b90bcecbd906a921e4bdfd7c97db3111021ca4b411401f0b6968a751d802e96', 'ui/pages/installed_applications.py': '1db383d0b033f30184d3a564ced97c018d9c818bf2088512424a8960aea41fb2', 'ui/pages/version_history_page.py': '0aa11b17817c11c432f3bc5e5a685b4862040a2939e45e30fc4932b0e0d1e26b', 'ui/widgets/inventory.py': 'fe17f8e1473e9cef2b4503958e55d64856f1464381aab0ecf1b1c4ca83403501', 'ui/widgets/prune.py': 'ac5c95c945fc48a49c471a82d1b1427f3f6623cf1040c425341b67fcffd39a5e', 'ui/dialogs/shortcuts_dialog.py': 'e4330c5aeca3593a6b7373088a714c2cc1d8a1ff1b713efcfb8d30905f24a474', 'ui/dialogs/preferences.py': 'e109a8deb9d367607edb34423bf6ac19ad52df16f35b59d2e3b5c58ed7f8c667', 'ui/dialogs/quick_tour.py': 'f4248a55b8adf0edee010a323dc1d4628a1cfd0a68dcfdb419b89c7027acf2a3'}
FROZEN_PRODUCTION_SHA256 = {'self_bootstrap.py': 'a11e65cb4b5c0dd60386f7e6d490d86b6fb73b4945e18e3c759d26d21b7818f6', 'suite_uninstall_worker.py': '11349c8dbefd6c02e3ca25dd09fd8ab791abd669b6a38908cf8f4a5e61a04488', 'editor_watcher.py': '46d12fb7dcb35bf4752653f57d0056d163e8ae0f08aa48188031d3d080460e42', 'perf_trace.py': '617d61d65a4e6626c1803db5a379d158ac552e405e82d5ef383259f69674c355', 'installer.py': 'd3bab55187892e68b65700c5ed5092ebe292afdeb1c222fa68399f02bb586da3', 'root_transition.py': '04088ce4be6c8c1fd087e28ba9f749bf3c94d58e71680d09eacec015efa9b0f5', 'config.py': '2b992d3a18d00837daf2e47b43731da19da075f450d519b83ce20ee303850ceb', 'version_history.py': 'f758e7928bcd6a8aefed610f54d5c7014c1eff8eab0bf24a2af51039db39850b', 'install_inspection.py': '5e02028c4f93ef8d810e81efec68d3b5f441b9f3360f6ac527dcd59ae22a4f06', 'appimage_inspection.py': 'b014f9a366ed6f9c2890a66f79bd3a7e4f2184c03df2b5902755503e3e01d448', 'asset_removal.py': 'c09283c8c6171057e0b2cdcda963829fae848784745748c0bd995e17dc107329', 'appimage_wizard.py': '30cc1d93cecd03815d86de742797476e339314f94903b0fb634d7419d8cad0c8', 'storage_layout.py': '5310804ae5cc817ae0df358168e1cebd93df4b67a081e74c97dcf5299fd169e4', 'suite_uninstall.py': '555d0bdcf97489503368c45291b37a16153ee4ea0f6cca644cfc027b9aaafb02', 'gui_errors.py': 'bb0640c8f8bce19722055177fbf7188b6fcfcfb416269535f9cbc1026018abca', 'self_update.py': 'd8d3a19c0ceee21e3d59496aa4f38cea1d5fc0d5ee8866b565349af4c5069f4f', 'migration_wizard.py': 'ac0e798f07f39c0ea1cc08f91be5cb9fc79227494347ec8723c7154d9d234b5e', 'storage_migration.py': '3648d0f4941cc7262b9661008e4a6a64d767f2ce831a177928e19d3a8a57c2a6', 'suite_self_restore_worker.py': 'f70892f10457706b6ecb4870875a88cb41c0e4c333b68b918167cfa4cfc56e96', 'versioning.py': '3f8b48a2957556b618bafdcb939a8210a15574ecdb6e4d72defad7da49b1a915', 'ui_titles.py': '23fbf126cdec44ac5ddf08c897c4a25ff0b54871e98c52a28fa12ae40281b705', 'operation_ui.py': 'de924e66ed6b487d1737dc6efd092a351c00d39bdf2b4e666e62887d5e00fb19', 'self_restore.py': '9600066432423b6bedc8ec240c68e5356646c72c35cf807a4b355a021e7ae466', 'registry.py': 'ab1517d47f2f6f35c955de04307705844bd0d1a4ba789c6b973217e3c6605f73', 'recovery_restore_wizard.py': '8a9b10d13130283d4c09a8542ca1e7835c7d1502e1c0277ca93354121e60eed2', 'install_wizard.py': '95a59a54678706a69f6b1762a79e1fe26ad5983fadc36846563c5dea8e66722b', 'recovery.py': 'ef6022441d845a8c489f1c798fedb2cca1787e17514bf59ce12a9da2f9cb7c5b', 'registry_retirement.py': '08f5d66eb7ab05f186939d1f18959a5de930736da183f7f21557e05c1d490a6f', 'installation_state.py': 'f014818e0706dfdefe129f4eda54592c5fe2772dc18be5ebff84d1672f85ea19', 'version_management.py': 'a1aca2487a0f1762db02c00c11d278d1abf6f50da9c38058b20eb1f8a6f3e5ce', 'purge_assets.py': '1d2f19b2c43bf2510f892851e76b8e2ca0f23c14883bf01ec88c0c016e1370ad', 'prune_policy.py': '91b0c15cbc9f456923aac99aa19bdca08457b7bc9088204d34ba0bd05597e8d2', 'purge_wizard.py': '2d18d849fdce23f704069904130aca1f615ade2f1f4f1050a2fdaa598d3f843a', 'appimage_build_wizard.py': '33cec36c89ccd90ff6dff0a1c5d75a4d828a30539e429ab22a662b82a65f7bcb', 'developer/developer_intake.py': '65e2a752347532af48c84326cc2e3da1da8e22807f02b18a325d4448ffe8d947', 'developer/developer_archive.py': 'ab11629a9e68cadda8b8c16963c48c270aa5c175a07c439e80b0b234b9b017d2', 'developer/developer_intake_vault.py': '9b3af996dd900485e3ac890be461986c89fdeb5a2362aeeba86ae408b780e75c', 'developer/developer_policy.py': '316f74a639d0d0300201338d028bd12251152b928280f64e617215b29e30283e', 'routing/routing_chooser.py': '3053015d481af01aefd93fd41bda4960cc84f6cb5a3c708c766f129d1d1444a9', 'routing/routing_index.py': 'b3eece1e3ebb64624a945500963dc774244b42e19c86e9d666eb3c0dc58327fe', 'routing/silent_dispatch.py': 'ed12b589d96f637086532fda8df7f416826fe4a1d1b1d7317e65f750c07518ca', 'store/store_bridge.py': 'ebda2a34fa34be937684c04cf0181059bf6b1cac1f3ce662fb7a90450b79d1a2', 'store/store_content.py': '1680417a6bd7427b0615660328027823bfc35fbef075826546542328839cef3b', 'ui/helpers.py': '8c319f7195d7ab7cb00af6435f60534261f0f2febf209d24efa9fdb13ed6a1b7', 'catalogue/component_policy.py': '91aeb7d848beeea4af4ab9f370dd303cfbfd7fac9a5920ffbb7b423c030ab8d1', 'catalogue/component_catalog.py': '00108bef483d3ae7218f284a9a3973c71b0db7aefaccef24ee51744580dac93f', 'runtime/runtime_paths.py': 'c3356768429619fdf527f84eada961803496fe881c5c89b4404bd521e8c993f6', 'runtime/runtime_launcher.py': '1d360644dd088f138ce2ebbeabc2735c22e026991d9e8a089f3a8464f36b2ffd', 'ui/shell/dashboard_model.py': '6671f6a2116727da5e4b5bd76ef9fecfd938e63ecb63fce4d373ecec3bea4d48', 'ui/shell/sidebar_launcher.py': '19efdd2fde4073ac1646571455b8ac966b52bc8416aa6a0c426169e08b230d25', 'ui/shell/sidebar_search.py': '291d3301c95c0815f310650e240e7fd0f5a5d72eed50b5b382e3e3408759e295', 'ui/shell/dashboard.py': '6d5c47556566f7bd655b0851c7f40ec1779d3459efa71632f009677ee20d80fa', 'ui/pages/application.py': '72a7ed7a366a2b0cbb08682b15fbdd19e0ed4874c1874adaa3b54931eee343c5', 'ui/pages/store_catalogue.py': '2b90bcecbd906a921e4bdfd7c97db3111021ca4b411401f0b6968a751d802e96', 'ui/pages/installed_applications.py': '1db383d0b033f30184d3a564ced97c018d9c818bf2088512424a8960aea41fb2', 'ui/pages/version_history_page.py': '0aa11b17817c11c432f3bc5e5a685b4862040a2939e45e30fc4932b0e0d1e26b', 'ui/widgets/inventory.py': 'fe17f8e1473e9cef2b4503958e55d64856f1464381aab0ecf1b1c4ca83403501', 'ui/widgets/prune.py': 'ac5c95c945fc48a49c471a82d1b1427f3f6623cf1040c425341b67fcffd39a5e', 'ui/dialogs/shortcuts_dialog.py': 'e4330c5aeca3593a6b7373088a714c2cc1d8a1ff1b713efcfb8d30905f24a474', 'ui/dialogs/preferences.py': 'e109a8deb9d367607edb34423bf6ac19ad52df16f35b59d2e3b5c58ed7f8c667', 'ui/dialogs/quick_tour.py': 'f4248a55b8adf0edee010a323dc1d4628a1cfd0a68dcfdb419b89c7027acf2a3'}
X27_WINDOW_AST = {'__init__': 'f703ebd87eca4fce995f67fd6468106c35e4b45347277ead3402c521abca308d', '_make_menu': '2f0c26b1e5253af0239c02c9a39590f82243392dfc25028a5a0b060d985829cb', '_build_sidebar': '27bb21a9b3cc38e1e8d02707d747177643e9661f9a86b547decc587c1172c671', '_legacy_portable_root': 'a5586ce125b41a8ec408ec532c67bdf71e5fb0af716b3c5323b2f2319e1b6cdd', '_legacy_installed_root': '576b948669af3d87848147b59946b8576b30e79ebdf2c0b352d079d4bb50af83', '_merge_legacy_entries': '8adcd7b9f21ec2264a2f81ec1dd9bbdf1e2e46fe550276b045d3fac6293c23c6', 'maybe_offer_storage_migration': '8a78d5c0b0eff30b410933de305508a438302c75b29fe557b1d6fa32807cbd60', '_after_storage_migration': '0ba8204e392da80eaf02d9b43cb6d9bb842a1d2e1531a096d5ece2386a2f147e', '_status': '43ddcd94da319dfa02881650eee7d707acab03158cb846f65e5195131e6218d5', '_sync_developer_mode_ui': '5e77eb4e937d2bb0e51c943e7a3317e3b88b6958f84f25d49cce7395ceb5ea2b', '_watcher_refresh_requested': '4ff9c81d59dc307165dca05653d298af3dc00bcbd455f92896c9d6960e977d5e', '_begin_managed_mutation': '90c9024b4125f806ab23b907fbdc476bcde966bd524209853ef22f17518dc22f', '_end_managed_mutation': 'f129a2cd37928650946fd22074d703e9ee1681ae5abd5ec9bcbfc78340e2ba34', '_installed_dir': '1f0068176253657bdd54490ea0aacbdd68ecfeff02a386d79767ebcb36217937', '_entry_key': 'afcc7150aede6de334fa663ce878e8d94e79bbe4a11eaab728807aa4303411e0', 'refresh_editors': '7cb690f444b97c96f144df5d4fe15d18b1b4e6a0f9c13d85671b9d590667b46a', '_resolve_desktop_questions': '224605581947facaa2f710f895f8c4c06c66d6ce01a9d8c83fb475e81dc508a0', '_rebuild_editor_pages': '9df6fab2916bdd42969c8f58b4fa9d9fd2208868ccc17447295d322e5d023b0d', '_ensure_editor_page': '6236922a66a039d9186c7269a209c7ac69af6fa473a75fa2cc8f26e83b34d0b7', '_ensure_version_history_page': '91dd10eef54ee77fd9cd7df7ed3629a2d9f5faee8e1aded91fef5dbb143577a0', '_ensure_catalogue_page': 'c8e37a03411e9f0ed0a90654a2a84fdea0c650f2546bceecca2be3cccebe0c46', '_ensure_catalog_component_page': '0e7570ddd567a22ea77438b30f178a24c6b5ba0d5b88d19368537e012284b678', '_ensure_suite_page': 'a99e791557ee7021bd357f47a197e8bc3d3f545400c9b6890fdb1bc32110e50b', '_ensure_installed_applications_page': '4555378d6aee641462f9704ee76a7a5a737478f3dfdf93f826feeee7275db9f7', '_editor_override': '51f9e5e7e7c88a3a96be0f51da9a69907c4ac09c06424150d2dc19dc31a28a39', '_managed_record': '166b66ab27836ed2b6e815bd108ac6012ac154db22377ff4eef160e23dfc505e', '_managed_group': 'addb194181a0544db14baf0752e81b9e0eec97a0be2dd0f3237aad5c7062342a', '_managed_versions': 'eab781121a67220e79af4662eb7129ec541df9771bcc31567edc0c9d98f098d2', '_register_managed_installation': '8ca0f1975e0b3a874aa677935523b5a0fd9fe59a9622154aabcd46ffc0d3bd9b', '_explicit_installed_appimage': 'c0ddb0042b74444aacabd927fd9b6e9d8ff037b7de734f49542afa3d44bff83a', '_managed_appimages_for': '2e77816e7bc201dc72964b87cbb8b19d22d462b11b22c738f605e1157b0c6ed1', '_primary_managed_appimage': '1c0ecd8321301ec742747fc0e01fc28b38179823dc2739d476b31b90970e7cd0', '_portable_root_for': 'eaafe8c0156bd149b8cd47cc0f6226f7eb6834150cf45030d7aaa9fe0df65469', '_suite_runtime_for_version': '00ccb7696af62d9cc25c5459d1ea60d7aabe7dac76858a9cb2200b7c1a28d90c', '_component_runtime_for_version': 'f4adff999d0a5e697a0d7de3c8764a363f363f81b6876af0ae7534962c28dbcd', '_sync_component_appimage_sidecars': 'aa022681bd630ea279ceb8836d1ac7ecc82baf61c605ab77ab3ad808a02cf463', '_synchronize_component_desktop_to_version': 'c2daefe844a2cc864ac4c518c56615b3ffb0b802f9bd9b49529a4752f37d4043', '_desktop_runtime_owns_version': 'f086ed50dd8d55132b6f25dcd59942174b2206756fd9e21538d88fe8b4dfd2ea', '_integration_status_text': '116216146cd331c8914e1499342ee6d939286d44a56cfe68d0b43f02fb51882e', '_version_safety_text': 'dac1aa7859feb71cb34bbf41db141f3ddcfa68030897c0f9cb3fc1a22f66ae4a', '_warn_explicit_installed_mismatch': 'bcd71362ec4bda35a6b4609235127ec9265d84adc794872419c545fa165f4d99', '_refresh_desktop_database': '32f933b42d3b24f7360868d93bccd8dea8d7a74b7f1e086aaa33489285621d4b', '_bootstrap_desktop_repair': '39761ac5d8024b103ca6892629241ba856ab2d99de204a15aea60612bf2f4583', 'repair_component_desktop_integration': '27e516a27e311567dc4cdcf1b7e7bf4fecdfa430303d85a856236c2b52104bed', 'repair_appimage_integration': 'b3aa92b6d657e7f39ac1c72563848f67d4de447a9d0aeb8f080fcbd4e4ccd3af', 'uninstall_editor_appimage': 'f31caa4ee43291f9b405f30072c1b519bd58bf7ca031f475bc1ec418f46c21b5', 'remove_portable_folder': 'a3128bf15be8ffa95f154f54db67c49aa859624dcecd353c3911f767fd357f73', 'purge_editor': 'bc7b868a1e23bc0c53caa05421ae1906e4042d3d43cc9bc653e53bb179e1bd45', '_version_info': '89411dae4906a7b1c361344cc75d2a6bd7a6b5f7a90071fb88a688f30d3d6fda', 'launch_editor_version': 'df02caa14df83db15239870de1bd03309123d26aee566a03d8ebab24dec6473d', '_sync_suite_appimage_sidecars': 'b124e6b8b68ba6743ed4b553fe97fe1ecef56599e0842071f08dddf7f316c7c1', '_synchronize_suite_desktop_to_version': 'bb27ef501d706b95fe738fd3aace125fe1b545290708cd549bb94f32c6e01004', '_make_suite_version_active': 'b8192cb084fda6073cea5b74f776f2ec9a28e785b2e3674e1fe70c753548976f', 'repair_suite_desktop_integration': '62ee559fdad3420ee064d56c29daa924c48cfcc5789a4b42c2c3ff5c25293395', 'make_version_active': 'cb1eca5465c2df675224b13383ea5c157d5a30d542fd8bd5a081fa8386a5351d', '_active_runtime_for_desktop_handoff': '38b0fc750cf3658e35498978212bdda53741cd483e53d32f501f3415e6649321', '_handoff_desktop_before_version_removal': 'd5ce88ce9f17afb7e4797d42653898481c22b8f0cdaa19921df1784a48611221', '_confirm_uninstall_version': '9cdb24a87ec46030efb78801ff097b9864817b5ef297252d0bd3c724138da076', 'remove_editor_version': '78155e2ce73c3699161f6dfd904def4e7fe5ae05e4c3b342dbf7e2c87c043ae4', '_component_config_folder': 'ccf7cea99c58f55d86b5c150e979c8058c031316f621ea0fceb976d19794970c', 'open_component_config_folder': '2ad5617770a60356042238751d2c2f4ed22532dbf3497a20d6d0e004f55974c6', '_editor_information_text': '3abc8e45c650c42d4b04b89779058d75e575827a4aa676273a07d1b5d8595077', '_editor_summary_text': '5e8d890144d5af4be288b61f747fb086a58a6978138a9abb17d88b6059d435b4', '_application_overview_text': '9ae3d87a817b0ba2df9481301d182c39cb6d3dd1bfbc28da0cf400156aaed182', '_desktop_integration_summary': '470b446f6bff58f270c2afa6e375f7b8903005ba68fb4730f7b6385249282f5f', '_current_version_runtime_text': '4cec823e7fabae6a38b48f3bdf58c88b952e976169f9450cdc9634913d489319', '_current_version_frame': '06f0ee996e08315b6bbdebed9155c7c8d304cf3a6a59bd4b3cb2b2a9c1e99581', '_open_development_root': 'b99158429acfb71367927944314352e8cb5e127a729e7d77948813335cfb18f9', '_open_development_folder': '5a2452fd061b2ac333c3738bddeab3e3a0c7f62ebf50e6f8ee477948618ad464', '_show_editor_technical_details': 'd5a182744c1c47473bd15379cde324d527554f206506471556e4d8d6a94b6d8d', '_version_management_frame': 'bca0879b4044552d89f96807f4008b4b682b397763ea2d440de81ec167f64bf6', '_add_details_identity_header': 'f261c2914b31eaa6d61a396f0cceff1f2601cef705395b43322ea079ec674d20', '_populate_editor_details': 'f2de95ef465a822c6f94953b991ee5ddd6ef203e2ea8ffcb1d93349257033198', '_store_is_installed': '92fd947739da55151844a78f4465c3f6a02b07466224a5199ae5a6211a0381b9', '_store_component_entry': '7371e14d9abe0a8c91620cd8dc98c6bcb83ec2f842a4eb245f094ab78dc71026', '_reload_store_content': 'aee269de5a9d52970140bb398f7239e3cabe1defdaa0252884f66d74670fc121', '_sync_store_navigation': 'a7289d85244bbd2af4482ab465f44ca298a39c5acc27b8ff2ea86fb6b918e77a', '_store_catalog_profiles': 'b7a4cb7d6debe04c538f3436c820b3e66a3d2d123e445afacecf197deb5b00be', '_store_enrichment': '67577119125a5c5854bba712b85022c23c0c9de4341a5ea23ddf4aa7f3a4af08', '_store_entry_has_content': '58961313864cf0ea519b395a5049697fd7a595d2380d952cca4939a320e9cbf8', '_store_installed_version': 'cf8d608acdff259a90b0313cd887d6077cfeb40065758dded17a56183eff1a59', '_store_highest_installed_version': '452efdba18b6101d5521f1abeda4c52040c6a377247ffabecfc16393b205f126', '_store_update_available': 'c0ec086a3ec5fd8a7740bbaf55a4f7a07b3a315fd7fe0e44ca47388989f61a39', '_add_store_enrichment': '1ed9ffc6cc2b295e8b037f1cccf0a7317775b41b3fcdfd2245c49e673dd5323e', '_publish_installed_store_content': 'de5f25004d6c40a8a7e60ccca5ee57a96d769c946c9e241a877ec440011f6be0', '_start_store_backend_operation': 'd6c8d9d97d85f33e376fddfc8f0b8449bd555fb92c2cfb905a6a6826c49eec6f', '_refresh_store_online': 'eb556defbdb6197ba36c21b3bbf4ca11f3a7325b5a66301a2e527a9a8477e054', '_acquire_store_component': 'a7ee0d5a6182e6e00523aed429e589de46057780e83ea85e205a854b5122b52d', '_install_acquired_store_package': '1177630d660ffc235250d582dcb99d2fce719570d9da9c03211d9bb8218947b7', '_uninstalled_catalog_profiles': 'fc01182a0dfc16587275e94481b5e56322824509249921c52377fa4300d631a9', '_catalogue_page': '9536676b502d23a48f2727d68516e053dd1733a89c55f7854b999364d294bd99', '_catalog_component_page': '555bfb5d3e2334e822b9fd9cf8c26e98a2e89cd1f456f3a481fc9562e82c9274', 'install_catalog_component': '01fced25bc3f6cda0128a1329b3c0c45fb938f85a43e283041f7a28cd1cf9bf7', '_editor_page': '51349ecb95d45201146233f77463bc0cc8ddded185725a20c764125c6f0c4675', '_version_history_page': 'd70ba194f2890e20ca3af79f2f7522080b0f131dcea60ad3db74ed2859ffae44', '_version_runtime_is_active': '067416daa72dcec0a566ffd6948256b59766ab4e5e6412e2528333c721ba7d8e', '_inventory_records': '8b5ef0fd88ae0cc93a9e7f48125c41fd3fef6fd50f99918b9bd81279b43a00c1', '_asset_inventory_records': 'fdc5d214a5037264a85cb9b4485128ac849ea5c9e7bb78e6ca74465d480d78d2', '_commit_asset_removal_preferences': 'df17399ca488368c7fef68dc98f803c0214c315cab78c2b31e8d03225a6d2fb5', '_remove_asset_records': '429d8233be9af260790f8f0910241ce1a9cae27f6e13746a2d2f53d878d2d75d', '_prune_editor': '6aa5aea70b8a57853abe36d03727ac4321b405bfb473cdc5baaf0574e9e9b819', '_inventory_launch_runtime': '04083fd22d747f329c69ed7b7affef48d2b18b3fe216b26507e065014a082135', '_inventory_open_component': '71167689975ef0638d6971a4291f39f6e1e92e172b13f619f8b85634189b2f24', '_inventory_remove_runtime': '80c33a2b62c97e8ae0b4dc03104be4d95f9abd9d13ab4cd42c2df1bb478834cf', '_reconcile_direct_built_appimage_desktop': '0800a3b6f4ff8f343efd7b1d1d294dee3192431d5b8ff14b602404befded20fb', '_finalize_direct_built_appimage_desktop': 'ea108526d87147b0efc74c2329b6f27821677737880fce4372adeee3be8f28e2', 'build_appimage_from_portable': 'ff854fae1b39337ba67d990aeff7730bb8773a83cf393b9cbadbf22f9f703aa1', 'restore_portable_from_recovery_action': '723e2affee1db31912680f9c9132dfa50003bd22568282caf7a7b6668c289671', 'remove_portable_runtime': '53a14d861b55a6dda298d12489aaf3f1af9df9d273d32107000fe08202ec778b', 'uninstall_appimage_runtime': '67de79297e1fc08dc238557724d6e8699f7ea607c567e970062e8b613b9ff33f', '_inventory_column_labels': '61e80270796705bc01156cc80aff437ade29c55c3d6da496891c8d50929fdb95', '_inventory_layout_state': '8247c7e8a261eb7a87d83460e25049338d91ea88e14c0eb95eb6d9cbd2355e30', '_save_inventory_table_layout': 'e47a8c51204a1aa56fc6d76231db94d17ea98fcc44626dccd71070338b1d4b51', '_schedule_inventory_table_layout_save': '48638ec109fa04b3d115d24204716e5a833a40aae459b1803296162c7ea88a75', '_set_inventory_column_visible': '945c1757407f15a12a08a32b115a51bfb3d64d5f9b853587d1848b09838dc012', '_inventory_header_context_menu': '9b2d671b99352d466344dac96c0dd9cc5a036acbebd379cb8a3f0236c7d77aa6', '_restore_inventory_table_layout': '5ee1f116db3dc966e32b0a72f11a217fbc44fd0f757fca160458fde4a1d5324f', '_suite_details_page': 'e30e2dc82292eb4be6f6f0905070526fcef290212eb34fdfd0bbb6aae7ae7636', '_show_installed_applications_guidance': '48a87370771ee55c2a7f110e320cbe2e94669a7f1d1809df99f3b163ccd074c1', '_installed_applications_page': 'c9a210112eb4f565ad49fdd42b9cb2b17056442fc50a474243c97e273f36a23d', '_record_navigation': '4622b70426d07bd3453e64568f9e443e614c5e2c6bd64d828146eb9c971a5862', '_navigate_back': 'a7660ae4197da471082d5f3e167fc8f014ad4c77b25b6f88dcd59c566333f240', 'show_suite_details': 'a17c0a70ecb1ba325b6be4774a860553e6263f26726092b815bf3591c901b447', 'show_installed_applications': 'e39f1704c16f0219877db9402454ac9946d91027f182e3071cf8df12a50a8d5c', '_navigate_sidebar_application': '899a1dc94ca7b070f8a1883f1cc145501eec675a885714513b74eff867f54428', '_sidebar_clicked': 'f704de142db3e90fe9d86c10a742af78b8a17702d752075e724384060393775b', '_sidebar_current_changed': '7f430f9be7918a1de3ea52578f77259a9abd7b7a6f968d999854ebc5c6b33a7d', '_sidebar_activated': '8c88758e391141e43bfd407533fb323e4327501c863a1d53d24251fae1390de1', '_sidebar_double_clicked': '41651e9ea2a2ab835b70bd6aacca1a0579c7de59d8f983008ca3df686e47b47d', 'show_dashboard': '8a05cad6b7daefd1c489dce2ad18384e3792ea48f9e4de532f3b510a4e838a3d', 'show_store': 'e7408d486e190803f61d86c3dfe971ef153a9fee10162d01931c93b6425980f2', 'show_catalog_component': '8127187d9bf9f4f7de26c303e0df887fbd12f94978f8abf4919fe34660855185', 'show_version_history': 'dd1d4333c4e8da7e95e212f8502832e99e4942de54bc13f09eaf5fd3dabaf01e', 'show_editor_details': '4b89a47d35d7fa1c33f44ea1eb688d25de7c7a88b063947ea2f9b204914b41db', 'launch_editor': '9379a69f619f29177aa4972173adabb64233ca1928f7db6fe38d164689aed36a', 'launch_prompt': '0c10346967190d487b34a470e8f902c54f856345078ad243fd793030fdcba54a', 'new_file_prompt': '44ebbe59c8feae32500b5852b3d40fd3b6a6bc4c09d388ba25649b38b12a49ef', 'open_file_prompt': '629fd2a334f6a732ad9f310003d1382605dadee28cce367ef548e041e8c64da8', '_choose_routing_editor': '9d93aaf432e7ae4b2b0c16fc8d99f8c817240092a16a8277833f471a5bf1b7f6', '_inspector_fallback_candidates': '05ddfbd8a5b26ef0cbcaed8261dff0c4d42894ffc75602dded0ee9e0f26ea91d', '_choose_inspector_fallback': 'b1814580c44309f5f91f74d13b4a87d2a727643847c87c4cb1cdb854436532de', '_try_inspector_fallback': '430c1b811c331bd63cb319ea601d601a06a1c8043ece2a146e7a151c0699c60a', 'route_file': '05d04b62570cf7b3d84a123166fe6bd0b3596a5de8525cef2794c1e2dcfe35a7', '_filter_for_editor': '08482dbdcf101d24aad2ce4f9c73c7b55e01ce7577ff04224084c54cae98f1ed', 'create_file_for_editor': '4110d3ec7dd45a58cc69ed2e6bc51e42bfa0b14157893dd5fb696e14d4a76b35', 'open_with_editor_prompt': '37b79f214d02e44a4959c1efe8ff5850b77731970a8bb2b50be337f0e677cc78', 'editor_preferences': 'd1fbe7e6f731abe9d3c924cf5dc36cbb8062ff1aa903a222a83878ec6c2ae05a', '_apply_runtime_preference': '3b61e58eac37e1232562a7970e1ad2db172701643394f4773927a913360a2f6c', 'general_preferences': '0e47a8299ffb4fc382d4b23fb432ca49749fc916a4db201d4bf39129ab13efdf', 'install_editor_prompt': 'bddecb56c23139610a6960099a4b6049a540822c1717afc9554fced4c75bb276', 'install_extension_prompt': '1722f2017a1366dce8f376e62a866c0110a4c1c8c437c3bb10c1b4626078c4d4', 'install_zip_prompt': '283dfa5c66c8b29dcc8d1ab51e90e7627ac644ddfd2e33d464bc640f111a65ce', 'install_editor_appimage': '28cf93279201042d40414055450584eaf6aff299e04d4160fc4c51ac9b3d2d6a', 'retain_developer_source_zip_prompt': '31d5aed76e6a08c68267af5b6c1ec230685a9676347e13d821f86244d6dca55d', '_show_component_after_install': 'a0e7c7b546ca9704ab5e5a7542b2a06b836fa9afe6b928f10814f1783cc5cb14', 'install_editor_zip': 'd52a0cea4c5fd6a077822b1dee98a30aedb46e34ee3c22a93684fa5a142e16eb', '_run_developer_intake': '2b82dc1576b9da33227abe79717b96bf311bd348428dfcc417989a1c3baebbe4', 'developer_intake_prompt': '25562e0a793c7eff61be8f11604c3009c331ecc6f269bd521ef98bf728ba7ddb', '_open_developer_intake_zip': '1b290d727221ca16d03ce543a217c56ee715505683f3f427c8179ee356aa76ca', '_arm_drop_override': '36c5376377239ff7b416a67ca0f8157b71833f34ba31289255d420442742de60', '_drop_override_from_modifiers': 'dd524da60350cefc9e7205c7ea4ae9c43770f18d815bcf0253f5854dabb8d818', '_launch_component_argument': '69ce50601c63e45028208b1925078867be901d4ee901edd55566a8ca10c6168e', '_url_candidates': 'a5e1d2f36a3bf8042eac4e039adeaf8a38504af33f70ca3c5e03534fa1e3af7d', '_route_url': 'dee4c6fd9ded3ed00c1ed0a8c5ce031c4a1fc5275549bf011e5c70f36ff2d20c', '_handle_drop_payloads': 'aa119db354f02be5973010b8e878d7d457df93fa793278364f317af93cd17a68', 'eventFilter': 'e035c1432cae38ca0d81136f3982dbfd744f9d7a57224f250fb93e86de81fb06', 'keyPressEvent': '19a5f14173e5df21bcb1ce7c7160c83a7aa6e7f80da917e7f0619823cf9d737b', 'keyReleaseEvent': '1eea592ffd645aceef01bfe92a03a228c4654a2b0b6a28906a08dd79d72e9150', 'dragEnterEvent': 'b68f7917293c03fa69066754b5e74ef2ba488fd7e93a5dadc9d4931a44b5420f', 'dragMoveEvent': 'c0085fa49ae99db3a5c81a5cd6ebdb5e82c86751713a410682e4a37cd2467985', 'dropEvent': '51ede72a89ae86a57d2c025b471efcf67aef6c31b517e16168c95ec8975f147d', 'handle_startup_paths': '86a72e562a54703ceae6432f97daaaddb769a42a43d6878dadb8f7c4a78c70dc', '_set_dashboard_view': '7cc65492db50723d368bd6d1d21e43dfb4a1bc7db68ae34db21f55b58344dd95', '_toggle_dashboard_view': '52765610994c41dcb7902f229e91e3863828772dcdefad58c50af2c3f1ab82f2', '_focus_contextual_search': '80235418a0047648565329a306a92a097a822474cdfc80758f280ef4d70e97e2', '_sync_view_actions': '66b63f201e12d2adc055c7aa0ab221784ef719c5f4b1a6fb7528cb080f235c2b', '_toggle_developer_mode': '4e3569dfad3f6f7471a4746363bb645269247c9f962ea18c3a2ead4217705843', '_toggle_dashboard_icons': '6b08e652b8340f72d157182a711dad756df677a54a27239e51ff44fcc3a92763', '_toggle_drop_bar': 'e407f3fca51c887da589ca5ebffc69dff8418c9f28864dae0ae0a7f9399011b8', '_normalize_sidebar_mode': '98b5dfd6afa2a8df5ee7d0625651dd4a57ff13f43041e13ed47ba36ed1407240', '_logical_splitter_sizes': '63e96dd6ec9b7dfbad7d0a798db4d50e15178ede04dbd3d855a6f2ccf0d19358', '_remember_sidebar_width': 'a1d02fa73639268265e00f541f70dee98e941aab81db4176c869ad30b08f839f', '_apply_sidebar_width': '3169184b4dd5a524b2019ef34e9b637866553f48d640ae9c20fd21f6be7c4813', '_sync_sidebar_position_actions': '76f4b26cd5a3cfedb6b5b3cddfd9984c1683271d2f19bf1cc26531a6564d06ae', '_set_sidebar_mode': '6e6c937ef60454184f7262d1ab895c62971441cf9f6198d8adfc2142b4704d01', '_show_dashboard_launcher': 'e9c1053d908a660f2ca80854a5cb000564e62a6da9d6381ce36469b254612680', '_toggle_sidebar_position': '16e4a48efbafe02148a26c2d6acf11e7a211ef91915e25a85a1b400bfbeb542d', '_ensure_sidebar_launcher': '5b0c6177295ec8971e22422b668ce54e8c8dae00d5189e9e39f69c495eb2e6c0', '_sync_launcher_inventory': 'db7eb9a8aab31e2885f7ad83de1741ce6361ea0b5ebd5e1559c5c29d7ea56750', '_launcher_entry': 'ca1e9880e09f1156d087f9957444473f26198b11f05f659c56ba5163bb2531ea', '_launcher_open_page': '28621e3c94d2e7dc1a3b214fe0175c695d04f6a110721f5b43c47a4fc2a0d0fb', '_launcher_launch': 'e086af6f086ea9985b588fc8a0b97a908403ad62646399c2b7d1d7d16396cc5f', '_launcher_visibility_changed': 'ae009d1157c8fbe19aa32a85ac4fa6403cfb57071d160faf0cfc7f19dc74e917', '_set_sidebar_visible': '8bfd7e04bce1e2a406c8c6599a7afd5dae9dde4be6af138e27453c8040ff27bd', '_toggle_sidebar': '3a9835c88b6707dc1b89ada57ad6087c71f46bbcb255da21f6ef08058a8491aa', '_show_initial_floating_launcher': 'b3f231604554a7175a1edd3b9e89e02ba5ce4d01c82fa48c1468e9be1aa804f8', 'showEvent': 'e42cb6eb7c05ab8b7f6058e738992b7c9d67ded7aab03aef379fb1b85c603d71', '_set_theme': 'cb01f6f01016921a8ce9ac6ac41dc968c4125fdaf1baf28268359e3286832394', '_toggle_fullscreen': '585cf8a66379741fd57e2867bc351b4c0ca23f1721430006a7942ad7b2391ac0', '_restore_window_state': 'd859ad450e5a0614a451eac06cda1dc20e455f30170c0e3aae8359c43bd8178b', '_documentation_path': '89dd994746c969ba5d50723e580ccef70e8f4959a5dc6c1e3b2f5300b506b516', 'open_documentation': 'b3d89c5760d15458ed0760a24af47548fef1c97da64befafed18193e6758adab', 'open_github_repository': '953c69d7307b7dc29b2f17ef35c776017001b7cedb39398407eee5e77a44d33f', 'report_an_issue': '452572adb86b6992e41e08050b0cb51cbf6f1b18efae2dd20d10a98322a72daa', '_shortcut_catalog': '786f0514b9d2eb49b842913f17ac551775205d7961f47cda1be424441125e8cf', 'show_quick_tour': '92f02393793ebf156a893e3ffcf115ba78f6dd5f52f7054548adfc41b799a0df', '_begin_post_exit_shutdown': '15e08252dba6543b0f32a0569c898d77ed9df55ea30556ff2042c7a77fd596cc', 'show_uninstall_suite': 'ab4ddec6fd643b28c6e9e3a6225b64a9e1906988e66b9b67a85f4977a941293f', 'show_shortcuts': '345e03808edb83bfeb43e7dbcbdfc4ec9bd6a60c9992bd16f769dfac79af5330', '_close_about_dialog': '54939af007c22b861ee08e11e1c0afc4b548725bf01cf1d60a75edc35eb0228a', 'about': '7eba4334bf721fc3b2548e52f45c0bd5ad253f2f5f7bd247843a333ad9474a6b', 'closeEvent': '0f0a0d1e78a916adaca01b5dc8ca0f04ca81706fb6ef1b52690a9be758463abe'}


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _module_function(path: Path, name: str):
    tree = ast.parse(path.read_text(encoding='utf8'))
    node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
    module = ast.Module(body=[node], type_ignores=[])
    ast.fix_missing_locations(module)
    return module


def _check_theme_runtime(check) -> None:
    # Exercise real theme functions and guarded event class without importing PyQt.
    class Roles:
        pass
    for role in ('Window','WindowText','Base','AlternateBase','ToolTipBase',
                 'ToolTipText','Text','Button','ButtonText','Light','Midlight',
                 'Mid','Dark','Shadow','Highlight','HighlightedText','PlaceholderText',
                 'Link','LinkVisited'):
        setattr(Roles, role, role)
    class Groups:
        Disabled = 'disabled'

    class QColor:
        def __init__(self, *values):
            self.value = (values[0].upper() if len(values)==1
                          else '#%02X%02X%02X' % values)
        def __eq__(self, other): return isinstance(other,QColor) and self.value==other.value
        def __hash__(self): return hash(self.value)
        def name(self): return self.value.lower()
        def red(self): return int(self.value[1:3], 16)
        def green(self): return int(self.value[3:5], 16)
        def blue(self): return int(self.value[5:7], 16)

    class QPalette:
        ColorRole = Roles
        ColorGroup = Groups
        def __init__(self, original=None):
            self.colours = dict(original.colours) if original else {}
        def setColor(self, *args):
            if len(args)==2:
                role,color=args
                self.colours[role]=color
                self.colours[(Groups.Disabled,role)]=color
            else:
                group,role,color=args
                self.colours[(group,role)]=color
        def color(self, *args):
            return self.colours.get(args[0] if len(args)==1 else (args[0],args[1]))
    class FakeApp:
        single=None
        def __init__(self):
            FakeApp.single=self
            self.native=QPalette()
            self.native.setColor(Roles.Window,QColor('#F0F0F0'))
            self.current=QPalette(self.native)
            self.sheet='legacy'
            self.palette_updates=0
            self.filters=[]
            self.guard_window=None
            self.hints=SimpleNamespace(colorSchemeChanged=FakeSignal())
            self.aboutToQuit=FakeSignal()
        @classmethod
        def instance(cls): return cls.single
        @classmethod
        def styleHints(cls): return cls.single.hints
        def style(self): return SimpleNamespace(standardPalette=lambda:QPalette(self.native))
        def setStyleSheet(self, text): self.sheet=text
        def setPalette(self, palette):
            self.current=QPalette(palette)
            self.palette_updates+=1
            if self.guard_window is not None:
                for filt in self.filters:
                    filt.eventFilter(self.guard_window, FakeEvent('PaletteChange'))
        def palette(self): return self.current
        def installEventFilter(self, obj): self.filters.append(obj)
        def removeEventFilter(self, obj):
            if obj in self.filters: self.filters.remove(obj)

    class FakeSignal:
        def __init__(self): self.targets=[]
        def connect(self, callback): self.targets.append(callback)
        def disconnect(self, callback):
            self.targets.remove(callback)
        def emit(self):
            for callback in tuple(self.targets): callback()

    class FakeEvent:
        def __init__(self, kind): self.kind=kind
        def type(self): return self.kind
    class QEvent:
        Type=SimpleNamespace(PaletteChange='PaletteChange',
             ApplicationPaletteChange='ApplicationPaletteChange',StyleChange='StyleChange')
    class QObject:
        def __init__(self,parent): self.parent=parent
    class QPushButton:
        pass
    queue=[]
    class QTimer:
        def __init__(self,parent):
            self.parent=parent
            self.timeout=FakeSignal()
        def setSingleShot(self, enabled): assert enabled
        def setInterval(self, interval): assert interval==0
        def start(self):
            if self._fire not in queue: queue.append(self._fire)
        def _fire(self): self.timeout.emit()
        def stop(self):
            if self._fire in queue: queue.remove(self._fire)

    theme_file=PKG/'ui/shell/suite_theme.py'
    source=theme_file.read_text()
    tree=ast.parse(source)
    selected=[n for n in tree.body if isinstance(n,ast.FunctionDef)
              and n.name in ('normalize_theme','apply_theme','theme_palette_matches')]
    ns={'QColor':QColor,'QPalette':QPalette,'QApplication':FakeApp,
        'THEMES': {'system','dark','light'},'LIGHT_ACCENT':QColor('#C05800'),
        'DARK_ACCENT':QColor('#F08A24')}
    exec(compile(ast.fix_missing_locations(ast.Module(body=selected,type_ignores=[])),str(theme_file),'exec'),ns)
    apply_theme=ns['apply_theme']
    matches=ns['theme_palette_matches']
    app=FakeApp()
    for mode,orange,disabled in [('dark','#F08A24','#41474D'),
                                 ('light','#C05800','#C6C6C6')]:
        apply_theme(app,mode)
        palette=app.palette()
        check(palette.color(Roles.Highlight)==QColor(orange),mode+' active highlight changed')
        check(palette.color(Groups.Disabled,Roles.Highlight)==QColor(disabled),
              mode+' disabled selection is not grey')
        check(palette.color(Groups.Disabled,Roles.Link)!=palette.color(Roles.Link),
              mode+' disabled links retain orange')
        check(palette.color(Groups.Disabled,Roles.ButtonText)!=palette.color(Roles.ButtonText),
              mode+' disabled button text is still active')
        check(matches(app,mode),mode+' freshly applied palette not recognized')
        app.current.setColor(Roles.Button,QColor('#000000'))
        check(not matches(app,mode),mode+' partial palette loss not detected')
    # Run the actual destructive-button helper against the same disabled group.
    apply_theme(app,'light')
    shared_file=PKG/'ui/diagnostic_helpers.py'
    style_ns={'QColor':QColor,'QPalette':QPalette,'QApplication':FakeApp}
    exec(compile(_module_function(shared_file,'_style_destructive_button'),str(shared_file),'exec'),style_ns)
    class TestButton:
        def __init__(self): self.sheet='';self.properties={}
        def palette(self): return QPalette(app.palette())
        def setPalette(self,value): self.applied=value
        def setProperty(self,key,value): self.properties[key]=value
        def setStyleSheet(self,value): self.sheet=value
    danger=TestButton()
    style_ns['_style_destructive_button'](danger)
    check('QPushButton:disabled { color: #777777; }' in danger.sheet,
          'disabled danger button is still red or overrides native shape')
    check('QPushButton { color: #dc6262; }' in danger.sheet,
          'enabled destructive colour lost')
    check(danger.properties.get('suite_destructive') is True,
          'destructive button identifier lost')
    apply_theme(app,'system')
    check(app.palette().color(Roles.Window)==QColor('#F0F0F0'),
          'System does not return to native palette')

    guard_file=PKG/'ui/shell/theme_guard.py'
    guard_node=next(n for n in ast.parse(guard_file.read_text()).body
                    if isinstance(n,ast.ClassDef) and n.name=='AppearanceThemeGuard')
    import weakref
    guard_env={'QObject':QObject,'QEvent':QEvent,'QApplication':FakeApp,'weakref':weakref,
               'QPushButton':QPushButton,'QTimer':QTimer,
               'apply_theme':apply_theme,'normalize_theme':ns['normalize_theme'],
               'theme_palette_matches':matches,
               '_style_destructive_button':lambda btn:None}
    exec(compile(ast.fix_missing_locations(ast.Module(body=[guard_node],type_ignores=[])),str(guard_file),'exec'),guard_env)

    class Canvas:
        def __init__(self): self.refresh_count=0
        def refresh_theme(self): self.refresh_count+=1
    class FakeWidget:
        def __init__(self): self.updated=0
        def style(self): return self
        def unpolish(self,obj): pass
        def polish(self,obj): pass
        def update(self): self.updated+=1
    class FakeConfig:
        def __init__(self,mode): self.mode=mode;self.saves=0
        def get(self,key,default=None): return self.mode
        def set(self,*args,**kwargs): self.saves+=1; raise AssertionError('wrote preference')
    class FakeWindow:
        def __init__(self):
            self.config=FakeConfig('dark');self._closing=False
            self.dashboard=Canvas();self._sidebar_launcher=Canvas()
            self.dev_status_badge=FakeWidget();self.dev_sidebar_badge=FakeWidget()
        def findChildren(self,klass): return []
    window=FakeWindow()
    guard=guard_env['AppearanceThemeGuard'](window)
    app.guard_window=window
    apply_theme(app,'dark')
    while queue:
        queue.pop(0)()
    check(matches(app,'dark'),'test dark baseline failed')
    # Simulate KDE resetting the palette, without changing the saved choice.
    app.current=QPalette(app.native)
    check(guard.eventFilter(window,FakeEvent('PaletteChange')) is False,
          'guard intercepted a Qt event')
    check(len(queue)==1,'palette reset did not queue exactly one recovery')
    queue.pop(0)()
    check(matches(app,'dark'),'explicit Dark palette was not restored')
    check(window.dashboard.refresh_count==1 and window._sidebar_launcher.refresh_count==1,
          'visible theme surfaces not refreshed')
    check(window.config.saves==0,'appearance reapply saved preferences')
    check(len(queue)==0,'palette reapply scheduled itself recursively')
    guard.eventFilter(window,FakeEvent('PaletteChange'))
    check(not queue,'matching palette triggered unbounded recovery')
    # A KDE scheme event is allowed to repaint native-dependent surfaces.
    app.hints.colorSchemeChanged.emit()
    check(len(queue)==1,'colour-scheme signal not observed')
    queue.pop(0)()
    check(matches(app,'dark') and not queue,'forced recovery did not stabilize')
    # Switching to an explicit Light choice must have the same restoration.
    window.config.mode='light'
    apply_theme(app,'light')
    while queue:
        queue.pop(0)()
    app.current=QPalette(app.native)
    guard.eventFilter(window,FakeEvent('ApplicationPaletteChange'))
    guard.eventFilter(app,FakeEvent('PaletteChange'))
    check(len(queue)==1,'repeated Light palette events were not coalesced')
    queue.pop(0)()
    check(matches(app,'light') and not queue,'explicit Light palette did not recover')
    check(window.config.saves==0,'Light palette reapply saved preferences')
    # System must follow new native colours and not restore fixed orange.
    window.config.mode='system'
    app.native.setColor(Roles.Window,QColor('#DDEEFF'))
    app.current=QPalette(app.native)
    app.hints.colorSchemeChanged.emit()
    check(len(queue)==1,'System change did not schedule redraw')
    previous_updates=app.palette_updates
    queue.pop(0)()
    check(app.palette_updates==previous_updates,'System mode incorrectly forced a custom palette')
    check(app.palette().color(Roles.Window)==QColor('#DDEEFF'),'System native colour overwritten')
    check(window.config.saves==0,'system appearance change modified configuration')
    window._closing=True
    app.hints.colorSchemeChanged.emit()
    check(not queue,'closed window still scheduled appearance updates')
    # Ported MaqaronyPad lifecycle: shutdown detaches signals, filter, timer.
    window._closing=False
    guard._system_scheme_changed()  # forced restoration pending
    check(len(queue)==1,'pre-shutdown restore did not queue')
    guard.shutdown()
    check(not queue,'shutdown left a queued timer callback')
    check(guard not in app.filters,'shutdown retained application event filter')
    check(not app.hints.colorSchemeChanged.targets,
          'shutdown retained the colour-scheme connection')
    check(not app.aboutToQuit.targets,'shutdown retained aboutToQuit connection')
    check(guard._window() is None,'shutdown retained window reference')
    guard.shutdown()  # idempotence
    app.hints.colorSchemeChanged.emit()
    guard.eventFilter(window,FakeEvent('PaletteChange'))
    check(not queue,'post-shutdown event scheduled another callback')


def run_regressions(errors: list[str]) -> None:
    prefix='x2.8 theme correction: '
    def check(ok, why):
        if not ok: errors.append(prefix+why)
    # Old code is available through exact, fail-closed reverse transforms.
    for relative, old_sha in X27_PRODUCTION_SHA256.items():
        file=PKG/relative
        if relative == 'appimage_build_wizard.py':
            file=PKG/'appimage_build/appimage_build_wizard.py'
        check(file.is_file(),'missing previously present production file: '+relative)
        if not file.is_file(): continue
        current=file.read_text(encoding='utf8')
        if relative == 'appimage_build_wizard.py':
            from .appimage_build_104_compat import wizard_103_source
            current = wizard_103_source(current)
        if relative == 'install_wizard.py':
            from .developer_ui_103_compat import install_wizard_102_source
            current = install_wizard_102_source(current)
        if relative == 'store/store_bridge.py':
            from .catalogue_108_compat import store_107_source
            current = store_107_source(current)
        if relative == 'ui/pages/application.py':
            from .app_page_x29_compat import x28_application_source
            current = x28_application_source(current)
        if relative in ('app.py','ui/shell/suite_theme.py','ui/diagnostic_helpers.py'):
            check(_digest(x27_source(relative,current).encode())==old_sha,
                  'unapproved change to '+relative)
        elif relative!='__init__.py':
            check(_digest(current.encode())==old_sha,
                  'unrelated production change to '+relative)
    new_module=PKG/'ui/shell/theme_guard.py'
    check(new_module.is_file(),'appearance guard missing')
    app=(PKG/'app.py').read_text()
    check(app.count('self._appearance_theme_guard = AppearanceThemeGuard(self)')==1,
          'guard must be constructed once by SuiteWindow')
    check('from .ui.shell.theme_guard import AppearanceThemeGuard' in app,
          'appearance guard import missing')
    tree=ast.parse(app)
    suite=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='SuiteWindow')
    from .theme_x210_compat import x29_app_source
    earlier=ast.parse(x29_app_source(app))
    old_suite=next(n for n in earlier.body if isinstance(n,ast.ClassDef) and n.name=='SuiteWindow')
    methods={n.name:hashlib.sha256(ast.dump(n,include_attributes=False).encode()).hexdigest()
             for n in old_suite.body if isinstance(n,ast.FunctionDef)}
    check(methods.keys()==X27_WINDOW_AST.keys(),'SuiteWindow method inventory changed')
    for name,sha in X27_WINDOW_AST.items():
        if name=='__init__':continue
        check(methods.get(name)==sha,'unrelated SuiteWindow method changed: '+name)
    check('QPushButton:disabled' in (PKG/'ui/diagnostic_helpers.py').read_text(),
          'destructive buttons retain the enabled red while disabled')
    try:
        _check_theme_runtime(check)
    except Exception as exc:
        check(False,'simulated theme runtime raised '+type(exc).__name__+': '+str(exc))
    if not any(item.startswith(prefix) for item in errors):
        print('PASS: x2.8 disabled light/dark palettes, KDE reset recovery, no event loop/preference writes')
