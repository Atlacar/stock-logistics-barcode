import LazyBarcodeCache from "@stock_barcode/lazy_barcode_cache";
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
});
