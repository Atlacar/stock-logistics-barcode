# © 2016 Pedro M. Baeza
# © 2018 Xavier Jimenez (QubiQ)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo.exceptions import ValidationError
from odoo.fields import Domain
from odoo.tests import TransactionCase, tagged

from ..hooks import post_init_hook


@tagged("post_install", "-at_install")
class TestProductMultiBarcode(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Product 1
        cls.product = cls.env["product.product"]
        cls.product_1 = cls.product.create({"name": "Test product 1"})
        cls.valid_barcode_1 = "1234567890128"
        cls.valid_barcode2_1 = "0123456789012"
        # Product 2
        cls.product_2 = cls.product.create({"name": "Test product 2"})
        cls.valid_barcode_2 = "9780471117094"
        cls.valid_barcode2_2 = "4006381333931"

    def test_set_main_barcode(self):
        self.product_1.barcode = self.valid_barcode_1
        self.assertEqual(len(self.product_1.barcode_ids), 1)
        self.assertEqual(self.product_1.barcode_ids.name, self.product_1.barcode)

    def test_main_barcode_follows_the_order_of_the_list(self):
        """As saved by the form: the new line is dragged above the main one."""
        self.product_1.barcode = self.valid_barcode_1
        line = self.product_1.barcode_ids
        self.product_1.write(
            {
                "barcode_ids": [
                    (0, 0, {"name": self.valid_barcode2_1, "sequence": 0}),
                    (1, line.id, {"sequence": 1}),
                ]
            }
        )
        self.assertEqual(self.product_1.barcode, self.valid_barcode2_1)
        # and back, by the order alone
        self.product_1.barcode_ids.filtered(lambda b: b != line).sequence = 2
        self.assertEqual(self.product_1.barcode, self.valid_barcode_1)
        # the main barcode edited: its own line is the one renamed
        self.product_1.barcode = self.valid_barcode_2
        self.assertEqual(line.name, self.valid_barcode_2)
        self.assertEqual(
            self.product_1.barcode_ids.mapped("name"),
            [self.valid_barcode_2, self.valid_barcode2_1],
        )

    def test_set_incorrect_barcode(self):
        self.product_1.barcode = self.valid_barcode_1
        # Insert duplicated EAN13
        with self.assertRaisesRegex(
            ValidationError,
            (
                f'The Barcode "{self.valid_barcode_1}" already exists '
                f'for product "{self.product_1.name}"'
            ),
        ):
            self.product_1.barcode_ids = [(0, 0, {"name": self.valid_barcode_1})]

    def test_post_init_hook(self):
        self.env.cr.execute(
            """
            UPDATE product_product
            SET barcode = %s
            WHERE id = %s""",
            (self.valid_barcode_1, self.product_1.id),
        )
        post_init_hook(self.env)
        self.product_1.invalidate_recordset()
        self.assertEqual(len(self.product_1.barcode_ids), 1)
        self.assertEqual(self.product_1.barcode_ids.name, self.valid_barcode_1)

    def test_search(self):
        self.product_1.barcode_ids = [
            (0, 0, {"name": self.valid_barcode_1}),
            (0, 0, {"name": self.valid_barcode2_1}),
        ]
        self.product_2.barcode_ids = [
            (0, 0, {"name": self.valid_barcode_2}),
            (0, 0, {"name": self.valid_barcode2_2}),
        ]
        products = self.product.search([("barcode", "=", self.valid_barcode_1)])
        self.assertEqual(len(products), 1)
        self.assertEqual(products, self.product_1)
        products = self.product.search([("barcode", "=", self.valid_barcode2_1)])
        self.assertEqual(len(products), 1)
        self.assertEqual(products, self.product_1)
        products = self.product.search(
            [
                "|",
                ("barcode", "=", self.valid_barcode2_1),
                ("barcode", "=", self.valid_barcode2_2),
            ]
        )
        self.assertEqual(len(products), 2)
        products = self.product.search(
            [("product_tmpl_id", "any", [("name", "=", self.product_1.name)])]
        )
        self.assertIn(self.product_1, products)

    def test_search_with_internal_domain_operator(self):
        self.product_1.barcode_ids = [(0, 0, {"name": self.valid_barcode_1})]
        domain = Domain(
            "product_tmpl_id", "any!", [("name", "=", "no-such-product-name")]
        ) | Domain("barcode", "=", self.valid_barcode_1)
        self.assertEqual(self.product.search(domain), self.product_1)

    def test_search_empty_barcode(self):
        """Empty-value conditions keep targeting the main barcode."""
        self.product_1.barcode_ids = [(0, 0, {"name": self.valid_barcode_1})]
        products = self.product.search(
            [
                ("id", "in", (self.product_1 | self.product_2).ids),
                ("barcode", "=", False),
            ]
        )
        self.assertEqual(products, self.product_2)
        products = self.product.search(
            [
                ("id", "in", (self.product_1 | self.product_2).ids),
                ("barcode", "!=", False),
            ]
        )
        self.assertEqual(products, self.product_1)

    def test_search_domain_object(self):
        self.product_1.barcode_ids = [
            (0, 0, {"name": self.valid_barcode_1}),
            (0, 0, {"name": self.valid_barcode2_1}),
        ]
        domain = Domain("barcode", "=", self.valid_barcode2_1) | Domain(
            "id", "=", self.product_2.id
        )
        self.assertEqual(
            self.product.search(domain), self.product_1 | self.product_2
        )

    def test_native_barcode_check_with_secondary_barcode(self):
        """A main barcode cannot reuse a secondary barcode of another product."""
        self.product_1.barcode_ids = [
            (0, 0, {"name": self.valid_barcode_1}),
            (0, 0, {"name": self.valid_barcode2_1}),
        ]
        with self.assertRaises(ValidationError), self.cr.savepoint():
            self.product_2.barcode = self.valid_barcode2_1
        with self.assertRaises(ValidationError), self.cr.savepoint():
            self.product_2.barcode = self.valid_barcode_1

    def test_clear_main_barcode(self):
        self.product_1.barcode = self.valid_barcode_1
        self.product_1.barcode_ids = [(0, 0, {"name": self.valid_barcode2_1})]
        self.product_1.barcode = False
        self.assertFalse(self.product_1.barcode)
        self.assertFalse(self.product_1.barcode_ids)
