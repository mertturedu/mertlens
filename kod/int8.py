"""Z-Image Turbo'nun ana bloklarını mflux'un INT8 katmanına çevirir; yalnız Apple M5 ve sonrasında."""


def _cevir(katman):
    import mlx.core as mx
    from mflux.models.common.quantization.w8a8 import W8A8Linear, rotate_quantize_reference

    yogun = mx.dequantize(katman.weight, katman.scales, katman.biases, katman.group_size, katman.bits)
    yeni = W8A8Linear(yogun.shape[1], yogun.shape[0])
    yeni.weight, yeni.scale = rotate_quantize_reference(yogun.astype(mx.float32))
    mx.eval(yeni.weight, yeni.scale)
    return yeni


def uygula(model):
    try:
        from mflux.models.common.quantization.w8a8 import tensor_ops_available
    except ImportError:
        return model
    if not tensor_ops_available():
        return model
    import mlx.core as mx

    donusturucu = model.transformer
    for blok in [*donusturucu.noise_refiner, *donusturucu.context_refiner, *donusturucu.layers]:
        dikkat, ileri = blok.attention, blok.feed_forward
        for ad in ("to_q", "to_k", "to_v"):
            setattr(dikkat, ad, _cevir(getattr(dikkat, ad)))
        dikkat.to_out[0] = _cevir(dikkat.to_out[0])
        for ad in ("w1", "w2", "w3"):
            setattr(ileri, ad, _cevir(getattr(ileri, ad)))
        mx.clear_cache()
    return model
