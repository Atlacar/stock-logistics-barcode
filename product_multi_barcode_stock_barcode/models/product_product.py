# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo import api, fields, models


class ProductProduct(models.Model):
    _inherit = "product.product"

    # The Barcode app caches products by their `barcode` value only: it needs the
    # other barcodes of the product to recognise them when scanned.
    alternative_barcodes = fields.Json(compute="_compute_alternative_barcodes")

    @api.depends("barcode_ids.name", "barcode_ids.sequence")
    def _compute_alternative_barcodes(self):
        for product in self:
            product.alternative_barcodes = product.barcode_ids[1:].mapped("name")

    @api.model
    def _get_fields_stock_barcode(self):
        return super()._get_fields_stock_barcode() + ["alternative_barcodes"]
