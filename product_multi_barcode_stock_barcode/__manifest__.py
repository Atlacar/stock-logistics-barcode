# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

{
    "name": "Multiple barcodes on products - Barcode app",
    "summary": "Scan any barcode of a product in the Enterprise Barcode app",
    "version": "19.0.1.0.0",
    "license": "AGPL-3",
    "author": "hentai",
    "website": "https://hentai.ml",
    "category": "Product Management",
    "depends": ["product_multi_barcode", "stock_barcode"],
    "assets": {
        "web.assets_backend": [
            "product_multi_barcode_stock_barcode/static/src/**/*.js",
        ],
        "web.assets_unit_tests": [
            "product_multi_barcode_stock_barcode/static/tests/*.test.js",
        ],
    },
    "installable": True,
    "auto_install": True,
}
