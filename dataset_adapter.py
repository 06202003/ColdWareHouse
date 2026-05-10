"""Adaptor ringan untuk memetakan istilah dataset lama ke konteks gudang.

Tujuannya bukan mengubah model inti, hanya membuat demo dan contoh data
tetap terasa konsisten saat istilah shipment diganti menjadi gudang.
"""

from __future__ import annotations


def shipment_to_warehouse_id(shipment_id: str) -> str:
    """Ubah label shipment lama menjadi label warehouse yang lebih netral."""

    raw_value = str(shipment_id or "").strip().upper()
    if not raw_value:
        return "WH-0000"

    if raw_value.startswith("WH-"):
        return raw_value

    digits = "".join(character for character in raw_value if character.isdigit())
    if not digits:
        digits = "0000"

    return f"WH-{digits[-4:].zfill(4)}"


def shipment_row_to_warehouse_row(row: dict) -> dict:
    """Mapping minimal untuk baris data lama ke istilah gudang."""

    converted = dict(row)
    if "shipment_id" in converted:
        converted["warehouse_id"] = shipment_to_warehouse_id(converted.pop("shipment_id"))
    if "shipment" in converted:
        converted["warehouse_id"] = shipment_to_warehouse_id(converted.pop("shipment"))
    return converted
