import LazyBarcodeCache from "@stock_barcode/lazy_barcode_cache";
import { rpc } from "@web/core/network/rpc";
import { patch } from "@web/core/utils/patch";

patch(LazyBarcodeCache.prototype, {
    /**
     * Also index the products under their alternative barcodes: the server finds a
     * product by any of its barcodes but the cache only knows the main one.
     */
    setCache(cacheData) {
        super.setCache(...arguments);
        const cache = this.dbBarcodeCache["product.product"];
        for (const record of cacheData["product.product"] || []) {
            for (const barcode of record.alternative_barcodes || []) {
                cache[barcode] ??= [];
                if (!cache[barcode].includes(record.id)) {
                    cache[barcode].push(record.id);
                    if (this.nomenclature?.is_gs1_nomenclature) {
                        this._setBarcodeInCacheForGS1(barcode, "product.product", record);
                    }
                }
            }
        }
    },

    /**
     * When `forceUnrestrictedSearch` is enabled (non-GS1 nomenclature), core
     * `getMissingRecords` only compares requested barcodes against each returned
     * record's primary barcode field (`product.barcode`). An uncached product
     * matched server-side via an alternative barcode would otherwise be marked
     * missing in `missingBarcodesCache` and trigger a redundant unrestricted RPC.
     */
    async getMissingRecords(params = {}) {
        if (!params.forceUnrestrictedSearch) {
            return super.getMissingRecords(params);
        }
        const firstParams = { ...params, forceUnrestrictedSearch: false };
        await super.getMissingRecords(firstParams);
        params.barcodes_by_model = firstParams.barcodes_by_model;
        if (!firstParams.barcodes_by_model || !Object.keys(firstParams.barcodes_by_model).length) {
            return;
        }
        const missingBarcodes = new Set();
        for (const model of Object.keys(firstParams.barcodes_by_model)) {
            for (const barcode of firstParams.barcodes_by_model[model]) {
                const foundInCache = Object.values(this.dbBarcodeCache).some(
                    (modelCache) => modelCache?.[barcode]?.length
                );
                if (!foundInCache && !this.missingBarcodesCache.has(barcode)) {
                    missingBarcodes.add(barcode);
                    this.missingBarcodesCache.add(barcode);
                }
            }
        }
        if (missingBarcodes.size) {
            const barcodes = [...missingBarcodes];
            for (const bc of barcodes) {
                this.missingBarcodeKeyCache.add(JSON.stringify([bc, false, {}]));
            }
            const updatedParams = { ...params, barcodes };
            delete updatedParams.barcodes_by_model;
            const notRestrictedByModelResult = await rpc(
                "/stock_barcode/get_specific_barcode_data",
                updatedParams
            );
            this.setCache(notRestrictedByModelResult);
        }
    },
});
