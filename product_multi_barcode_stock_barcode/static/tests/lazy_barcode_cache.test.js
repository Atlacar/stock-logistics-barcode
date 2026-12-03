import { describe, expect, test } from "@odoo/hoot";
import LazyBarcodeCache from "@stock_barcode/lazy_barcode_cache";

describe.current.tags("headless");

test("a product is found by its alternative barcodes", async () => {
    const cache = new LazyBarcodeCache({
        "barcode.nomenclature": [],
        "product.product": [
            { id: 7, barcode: "MAIN-1", alternative_barcodes: ["ALT-1", "ALT-2"] },
            { id: 8, barcode: "MAIN-2", alternative_barcodes: [] },
        ],
    });
    const options = { onlyInCache: true };
    for (const barcode of ["MAIN-1", "ALT-1", "ALT-2"]) {
        const record = await cache.getRecordByBarcode(barcode, "product.product", options);
        expect(record.id).toBe(7);
    }
    expect(await cache.getRecordByBarcode("ALT-3", "product.product", options)).toBe(null);
});
