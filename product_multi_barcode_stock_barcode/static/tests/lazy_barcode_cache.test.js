import { describe, expect, test } from "@odoo/hoot";
import { makeMockServer, onRpc } from "@web/../tests/web_test_helpers";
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

test("uncached alternative barcode under forceUnrestrictedSearch does not fire a second RPC or pollute missingBarcodesCache", async () => {
    const rpcCalls = [];
    onRpc("/stock_barcode/get_specific_barcode_data", async (request) => {
        const { params } = await request.json();
        rpcCalls.push(params);
        if (params.barcodes_by_model?.["product.product"]?.includes("ALT-UNCACHED")) {
            return {
                "product.product": [
                    { id: 42, barcode: "MAIN-42", alternative_barcodes: ["ALT-UNCACHED"] },
                ],
            };
        }
        return {};
    });
    await makeMockServer();

    const cache = new LazyBarcodeCache({
        "barcode.nomenclature": [{ id: 1, is_gs1_nomenclature: false }],
        "product.product": [],
        "product.uom": [],
    });
    // First lookup with fetchLater queues waitingFetch (for product.product + product.uom)
    expect(
        await cache.getRecordByBarcode("ALT-UNCACHED", "product.product", { fetchLater: true })
    ).toBe(null);
    await cache.getMissingRecords({ forceUnrestrictedSearch: true });

    expect(rpcCalls).toHaveLength(1);
    expect(cache.missingBarcodesCache.has("ALT-UNCACHED")).toBe(false);
    const record = await cache.getRecordByBarcode("ALT-UNCACHED", "product.product", {
        onlyInCache: true,
    });
    expect(record?.id).toBe(42);

    // Genuinely unknown barcode still falls back to the unrestricted second RPC
    expect(
        await cache.getRecordByBarcode("UNKNOWN-BC", "product.product", { fetchLater: true })
    ).toBe(null);
    await cache.getMissingRecords({ forceUnrestrictedSearch: true });
    expect(rpcCalls).toHaveLength(3);
    expect(cache.missingBarcodesCache.has("UNKNOWN-BC")).toBe(true);
});
