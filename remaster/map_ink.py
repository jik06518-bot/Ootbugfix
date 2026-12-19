"""Recolor only the pause map's current area, preserving its animated opacity."""
import hashlib

INK = bytes.fromhex('5a2c11')
# Exact, decompressed ovl_kaleido_scope hashes for Persian 1.0, 1.2 and 1.2 Plus.
OVERLAYS = {
    # Field additions (USA 1.2) change code relocation targets.
    '6f3cc2cc8250011ae365a37c2a1bb4eafffcf51bdc23ddce61b4e3c532d79c09': 0xB018,
    '08939accfbbe28e04c3b9992139cdbb26c9f220322e7b7877e8e52520ad49ee8': 0xAFB8,
    '0ec1b196637e9ea168119cf101daa111a6ff171916a59e8fed28d5583bd8e52b': 0xAFB8,
    'b72787efcc48ccd5fcfa29308be2f613ee42ef2751da4c5509e271a7c75cbfd4': 0xB018,
}
START, SIZE, COUNT = 0x13C00, 80*32, 22


def recolor(overlay):
    at = OVERLAYS.get(hashlib.sha256(overlay).hexdigest())
    # LUI at,0x96ff and ORI at,at,0xff00 feed gDPSetPrimColor for the 80x32 quad.
    if (at is None or overlay[at-4:at+4].hex() != '3c0efa003c0196ff'
            or overlay[at+20:at+28].hex() != '3421ff0024060050'):
        raise ValueError('Unknown world-map color instructions')
    result = bytearray(overlay)
    result[at+2:at+4] = INK[:2]
    result[at+22] = INK[2]
    return bytes(result)


def labels(data, outlined):
    """Recover glyph coverage from Plus intensity or alpha3 alpha (both IA8)."""
    if len(data) != START + COUNT*SIZE:
        raise ValueError('Unexpected label bank size')
    glyphs = data[START:]
    if outlined:
        if any(v >> 4 > v & 15 for v in glyphs):
            raise ValueError('Inconsistent outline')
        coverage = [v >> 4 for v in glyphs]
    else:
        if any(v >> 4 != 15 for v in glyphs):
            raise ValueError('Unexpected label intensity')
        coverage = [v & 15 for v in glyphs]
    # Dark on light needs no black halo. Give thin strokes more opacity,
    # leaving holes, exterior pixels, dots and fully opaque centers intact.
    curve = [round(a + a*(15-a)/30) for a in range(16)]
    return data[:START] + bytes(0xF0 | curve[a] for a in coverage)


def apply(rom, table, plus, forest_ref=None):
    import crunch64
    from ootfa.rom import extract_dma_file, read_dma_table
    from ootfa.checksum import verify_crc6105

    dma = read_dma_table(rom, table)
    tile, code = dma[16], dma[33]
    if tile.is_compressed or not code.is_compressed:
        raise ValueError('Unexpected map bank compression')
    data = extract_dma_file(rom, tile)
    if forest_ref:
        from plus_assets import forest_labels
        data = forest_labels(16, data, forest_ref)
    updated = labels(data, plus)
    cooked = recolor(extract_dma_file(rom, code))
    packed = crunch64.yaz0.compress(cooked)
    available = code.rom_end - code.rom_start
    if len(packed) > available:
        raise ValueError('Map overlay exceeds its DMA slot')
    out = bytearray(rom)
    out[tile.rom_start:tile.rom_start+tile.size] = updated
    out[code.rom_start:code.rom_end] = packed.ljust(available, b'\0')
    out = bytes(out)
    if (len(rom) != len(out) or extract_dma_file(out, code) != cooked
            or extract_dma_file(out, tile) != updated or not verify_crc6105(out)):
        raise ValueError('Map patch verification failed')
    return out
