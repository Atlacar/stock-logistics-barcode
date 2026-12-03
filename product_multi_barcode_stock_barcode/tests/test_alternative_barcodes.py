# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo.tests import new_test_user, tagged

from odoo.addons.web.tests.test_js import HOOTCommon, unit_test_error_checker


@tagged("post_install", "-at_install")
class TestAlternativeBarcodes(HOOTCommon):
    def test_barcode_app_receives_alternative_barcodes(self):
        product = self.env["product.product"].create(
            {
                "name": "Two barcodes",
                "barcode_ids": [(0, 0, {"name": "PMBSB-MAIN"}), (0, 0, {"name": "PMBSB-ALT"})],
            }
        )
        found = self.env["product.product"].search([("barcode", "in", ["PMBSB-ALT"])])
        self.assertEqual(found, product)
        data = found.read(found._get_fields_stock_barcode(), load=False)[0]
        self.assertEqual(data["barcode"], "PMBSB-MAIN")
        self.assertEqual(data["alternative_barcodes"], ["PMBSB-ALT"])

    def test_hoot_lazy_barcode_cache(self):
        new_test_user(self.env, login="pmbsb_hoot_user", groups="stock.group_stock_user")
        suite_id = self._generate_hash("@product_multi_barcode_stock_barcode")
        self.browser_js(
            f"/web/tests?headless&loglevel=2&preset=desktop&timeout=15000&id={suite_id}",
            "",
            "",
            login="pmbsb_hoot_user",
            timeout=600,
            success_signal="[HOOT] Test suite succeeded",
            error_checker=unit_test_error_checker,
        )
