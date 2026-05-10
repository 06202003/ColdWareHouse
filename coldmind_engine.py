"""Lapisan ColdMind untuk demo operasional gudang.

Module ini membungkus model lama dari artifacts/ dan menambahkan logika
operasional yang lebih cocok untuk demo non-teknis.
"""

from __future__ import annotations

import json
import math
import os
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import pandas as pd
import torch
from sklearn.preprocessing import StandardScaler

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Optional import: training module may be absent in runtime-only demo
try:
    from train_hybrid_cold_chain import CATEGORICAL_FEATURES, NUMERIC_FEATURES, HybridLSTMTransformer  # noqa: E402
except Exception:  # pragma: no cover - demo fallback
    # Reasonable defaults for numeric/categorical features used in _build_default_scaler
    NUMERIC_FEATURES = [
        "temperature",
        "humidity",
        "temp_delta",
        "temperature_trend",
        "temp_volatility",
        "cumulative_heat_exposure",
        "time_above_threshold",
        "cooling_efficiency",
        "heat_exposure_increment",
    ]
    CATEGORICAL_FEATURES = ["event_type", "location_stage"]

    class HybridLSTMTransformer(torch.nn.Module):  # minimal stub to keep runtime healthy
        def __init__(
            self,
            num_numeric: int = 9,
            categorical_cardinalities: Optional[dict] = None,
            seq_len: int = 16,
            hidden_size: int = 64,
            transformer_layers: int = 2,
            transformer_heads: int = 2,
            transformer_ff_dim: int = 128,
            dropout: float = 0.1,
        ) -> None:
            super().__init__()
            self._proj = torch.nn.Linear(max(1, num_numeric), 1)

        def forward(self, numeric, categorical, return_attention: bool = False):
            # Produce safe zeros; real model is optional in demo
            if numeric is None:
                logits = torch.tensor([[0.0]])
                safe_pred = torch.tensor([24.0])
                risk_pred = torch.tensor([0.0])
            else:
                pooled = numeric.mean(dim=1)  # [B, F]
                logits = self._proj(pooled)
                safe_pred = torch.relu(24.0 - pooled.sum(dim=1, keepdim=True))
                risk_pred = torch.sigmoid(logits)
            return {"logits": logits.squeeze(-1), "safe_pred": safe_pred.squeeze(-1), "risk_pred": risk_pred.squeeze(-1)}


def _sigmoid(value: float) -> float:
    value = max(-60.0, min(60.0, float(value)))
    return float(1.0 / (1.0 + math.exp(-value)))


def _safe_float(value, default: float = 0.0) -> float:
    try:
        if value is None:
            return float(default)
        if isinstance(value, (int, float, np.number)):
            return float(value)
        return float(value)
    except Exception:
        return float(default)


def _build_default_scaler(num_cols: List[str]) -> StandardScaler:
    """Fallback scaler ringan jika preprocessor.pkl belum tersedia."""

    reference_rows = []
    templates = [
        {
            "temperature": 2.0,
            "humidity": 55.0,
            "temp_delta": 0.2,
            "temperature_trend": 0.1,
            "temp_volatility": 0.3,
            "cumulative_heat_exposure": 0.0,
            "time_above_threshold": 0.0,
            "cooling_efficiency": 0.92,
            "heat_exposure_increment": 0.0,
        },
        {
            "temperature": -19.5,
            "humidity": 58.0,
            "temp_delta": -0.4,
            "temperature_trend": -0.2,
            "temp_volatility": 0.2,
            "cumulative_heat_exposure": 0.4,
            "time_above_threshold": 0.2,
            "cooling_efficiency": 0.98,
            "heat_exposure_increment": 0.1,
        },
        {
            "temperature": 28.0,
            "humidity": 42.0,
            "temp_delta": 0.8,
            "temperature_trend": 0.5,
            "temp_volatility": 0.6,
            "cumulative_heat_exposure": 1.5,
            "time_above_threshold": 0.8,
            "cooling_efficiency": 0.55,
            "heat_exposure_increment": 0.8,
        },
        {
            "temperature": 15.0,
            "humidity": 68.0,
            "temp_delta": 0.3,
            "temperature_trend": 0.2,
            "temp_volatility": 0.4,
            "cumulative_heat_exposure": 0.9,
            "time_above_threshold": 0.4,
            "cooling_efficiency": 0.72,
            "heat_exposure_increment": 0.3,
        },
    ]

    for template in templates:
        row = {column: 0.0 for column in num_cols}
        for column, value in template.items():
            if column in row:
                row[column] = value
        reference_rows.append(row)

    scaler = StandardScaler()
    scaler.fit(pd.DataFrame(reference_rows, columns=num_cols).astype(float))
    return scaler


@lru_cache(maxsize=1)
def _load_model_bundle(artifacts_dir: str):
    """Load artefak model lama jika tersedia."""

    art_dir = Path(artifacts_dir)
    pt_path = art_dir / "hybrid_cold_chain_model.pt"
    prep_path = art_dir / "preprocessor.pkl"

    if not pt_path.exists():
        raise FileNotFoundError(f"Model file not found: {pt_path}")

    pt = torch.load(pt_path, map_location="cpu")
    prep = None
    if prep_path.exists():
        import pickle

        with open(prep_path, "rb") as handle:
            prep = pickle.load(handle)

    state = pt["model_state_dict"]
    cfg = pt["config"]
    prep_num_cols = prep.get("num_cols", NUMERIC_FEATURES) if prep is not None else NUMERIC_FEATURES
    prep_cat_cols = prep.get("cat_cols", CATEGORICAL_FEATURES) if prep is not None else CATEGORICAL_FEATURES
    prep_cat_maps = prep.get("cat_maps", {}) if prep is not None else {}
    num_cols = pt.get("num_cols", prep_num_cols)
    cat_cols = pt.get("cat_cols", prep_cat_cols)
    cat_maps = pt.get("cat_maps", prep_cat_maps)
    scaler = prep["scaler"] if prep is not None and "scaler" in prep else _build_default_scaler(list(num_cols))

    cat_card = {col: max(2, len(cat_maps.get(col, {}))) for col in cat_cols}
    model = HybridLSTMTransformer(
        num_numeric=len(num_cols),
        categorical_cardinalities=cat_card,
        seq_len=cfg["seq_len"],
        hidden_size=cfg["hidden_size"],
        transformer_layers=cfg["transformer_layers"],
        transformer_heads=cfg.get("transformer_heads", 2),
        transformer_ff_dim=cfg.get("transformer_ff_dim", 128),
        dropout=cfg["dropout"],
    )
    model.load_state_dict(state)
    model.eval()
    return model, cfg, list(num_cols), list(cat_cols), cat_maps, scaler


class ColdMindEngine:
    """Wrap model existing dari artifacts/ dan tambah logika operasional gudang."""

    def __init__(self, warehouse_state=None, artifacts_dir: Optional[str] = None):
        self.warehouse_state = warehouse_state
        self.artifacts_dir = artifacts_dir or str(PROJECT_ROOT / "artifacts")
        self._cached_bundle = None

    def _zone_reference(self, zone_id: str) -> Dict[str, float]:
        if self.warehouse_state is not None and hasattr(self.warehouse_state, "zones"):
            zone = self.warehouse_state.zones.get(zone_id, {})
            return {
                "target_temp": _safe_float(zone.get("target_temp", 8.0), 8.0),
                "tolerance": max(0.5, _safe_float(zone.get("tolerance", 3.0), 3.0)),
            }
        defaults = {
            "A_dingin": (-10.0, 2.0),
            "B_beku": (-15.0, 2.0),
            "C_farmasi": (-25.0, 3.0),
            "D_kering": (24.0, 5.0),
            "staging": (15.0, 10.0),
        }
        target_temp, tolerance = defaults.get(zone_id, (8.0, 3.0))
        return {"target_temp": target_temp, "tolerance": tolerance}

    def _build_model_window(self, zone_id: str, temp: float, humidity: float, trend: float, cumulative_heat: float):
        model, cfg, num_cols, cat_cols, cat_maps, scaler = self._get_bundle()
        seq_len = int(cfg["seq_len"])
        ref = self._zone_reference(zone_id)

        base_frame = pd.DataFrame(index=range(seq_len))
        for column in num_cols:
            base_frame[column] = 0.0

        profile = np.linspace(-0.8, 0.0, seq_len)
        temp_series = np.clip(temp + profile, -40.0, 35.0)
        humidity_series = np.clip(humidity + np.linspace(2.0, 0.0, seq_len), 0.0, 100.0)

        def _set_if_present(column: str, values):
            if column in base_frame.columns:
                base_frame[column] = values

        _set_if_present("temperature", temp_series)
        _set_if_present("humidity", humidity_series)
        _set_if_present("temperature_trend", np.full(seq_len, trend))
        _set_if_present("cumulative_heat_exposure", np.linspace(max(0.0, cumulative_heat * 0.6), cumulative_heat, seq_len))
        _set_if_present("time_above_threshold", np.linspace(max(0.0, cumulative_heat * 0.2), max(0.0, cumulative_heat * 0.2) + 0.4, seq_len))
        _set_if_present("cooling_efficiency", np.full(seq_len, 0.8 if zone_id != "staging" else 0.5))
        _set_if_present("temp_delta", np.linspace(-0.2, temp - trend, seq_len))
        _set_if_present("temp_volatility", np.full(seq_len, max(0.1, abs(temp - trend) / 2.5)))
        _set_if_present("heat_exposure_increment", np.full(seq_len, max(0.0, temp - ref["target_temp"])) )

        if "event_type" in cat_cols:
            base_frame["event_type"] = "stable"
        if "location_stage" in cat_cols:
            base_frame["location_stage"] = "warehouse" if zone_id != "staging" else "staging"

        try:
            transformed = scaler.transform(base_frame[num_cols].astype(float))
            model_input = base_frame.copy()
            model_input[num_cols] = transformed
            for column in cat_cols:
                mapping = cat_maps.get(column, {})
                model_input[column] = model_input[column].astype(str).map(mapping).fillna(0).astype(int)
            numeric = torch.tensor(model_input[num_cols].to_numpy(dtype=np.float32))[None, ...]
            categorical = {
                column: torch.tensor(model_input[column].to_numpy(dtype=np.int64))[None, ...]
                for column in cat_cols
            }
            return model, cfg, numeric, categorical
        except Exception:
            return None, cfg, None, None

    def _get_bundle(self):
        if self._cached_bundle is None:
            self._cached_bundle = _load_model_bundle(self.artifacts_dir)
        return self._cached_bundle

    def predict_risk(self, zone_id: str, temp: float, humidity: float, trend: float, cumulative_heat: float):
        """Prediksi risiko dengan fallback rule-based bila model gagal dimuat."""

        ref = self._zone_reference(zone_id)
        try:
            model, cfg, numeric, categorical = self._build_model_window(zone_id, temp, humidity, trend, cumulative_heat)
            if model is None or numeric is None or categorical is None:
                raise RuntimeError("Window model tidak valid")

            with torch.no_grad():
                output = model(numeric, categorical, return_attention=False)
            spoilage_prob = _safe_float(torch.sigmoid(output["logits"]).item())
            safe_hours = _safe_float(output["safe_pred"].item())
            risk_score = _safe_float(output["risk_pred"].item(), spoilage_prob)
            return {
                "spoilage_prob": float(np.clip(spoilage_prob, 0.0, 1.0)),
                "safe_hours": float(max(0.0, safe_hours)),
                "risk_score": float(np.clip(risk_score, 0.0, 1.0)),
                "source": "model",
            }
        except Exception:
            normalized_risk = (float(temp) - float(ref["target_temp"])) / float(ref["tolerance"])
            normalized_risk = max(0.0, normalized_risk)
            safe_hours = max(0.0, 72.0 - float(cumulative_heat) * 2.0)
            spoilage_prob = _sigmoid(normalized_risk)
            return {
                "spoilage_prob": float(spoilage_prob),
                "safe_hours": float(safe_hours),
                "risk_score": float(min(1.0, normalized_risk / 3.0)),
                "source": "rules",
            }

    def generate_alert(self, zone_id: str, zone_status: Dict[str, object], product_list: List[Dict[str, object]]):
        """Buat alert operasional berdasarkan status zona dan produk."""

        status = str(zone_status.get("status", "OK"))
        temp = _safe_float(zone_status.get("temperature", 0.0))
        target_temp = _safe_float(zone_status.get("target_temp", 0.0))
        tolerance = max(0.5, _safe_float(zone_status.get("tolerance", 3.0), 3.0))

        max_expiry = max([_safe_float(item.get("expired_hours", 0.0)) for item in product_list] or [0.0])
        if status == "OK" and max_expiry > 24:
            return None

        level_map = {"OK": "LOW", "WARNING": "MED", "CRITICAL": "HIGH"}
        level = level_map.get(status, "LOW")
        if max_expiry <= 6:
            level = "CRITICAL"
        elif max_expiry <= 12 and level != "CRITICAL":
            level = "HIGH"

        total_loss = 0
        for item in product_list:
            weight = _safe_float(item.get("weight_kg", 0.0))
            price = int(_safe_float(item.get("price_per_kg", 0.0), 0.0))
            total_loss += int(weight * price * 0.12)

        if level == "CRITICAL":
            message = f"{zone_status.get('label', zone_id)} dalam kondisi kritis. Suhu {temp:.1f}°C, target {target_temp:.1f}°C."
            auto_actions = ["Kunci pintu zona", "Aktifkan pendingin cadangan", "Pindahkan batch paling sensitif"]
            human_actions = ["Periksa unit pendingin utama", "Hubungi supervisor shift", "Catat kejadian ke log audit"]
        elif level == "HIGH":
            message = f"{zone_status.get('label', zone_id)} butuh intervensi cepat."
            auto_actions = ["Naikkan daya pendingin", "Prioritaskan batch prioritas", "Perpendek jalur distribusi"]
            human_actions = ["Cek pintu dan seal zona", "Validasi sensor suhu", "Siapkan rute cadangan"]
        elif level == "MED":
            message = f"{zone_status.get('label', zone_id)} menunjukkan drift suhu ringan."
            auto_actions = ["Perketat monitoring 15 menit", "Naikkan frekuensi tick", "Pantau tren kelembapan"]
            human_actions = ["Cek visual unit pendingin", "Konfirmasi tidak ada pintu terbuka", "Pantau 1 jam ke depan"]
        else:
            message = f"{zone_status.get('label', zone_id)} aman namun tetap dimonitor."
            auto_actions = ["Lanjutkan pemantauan normal"]
            human_actions = ["Tidak ada tindakan khusus"]

        return {
            "zone_id": zone_id,
            "level": level,
            "message": message,
            "auto_actions": auto_actions,
            "human_actions": human_actions,
            "estimated_loss_rp": int(total_loss),
            "temperature": temp,
            "target_temp": target_temp,
            "tolerance": tolerance,
        }

    def generate_insight(self, history_df: pd.DataFrame):
        """Analisis histori minimal 48 baris untuk insight demo."""

        if history_df is None or len(history_df) < 48:
            return {
                "pattern": "Data historis belum cukup untuk analisis mendalam.",
                "recommendation": "Kumpulkan minimal 48 jam data simulasi untuk melihat pola berulang.",
                "potential_saving_rp": 0,
            }

        df = history_df.copy()
        risk_col = None
        for candidate in ["risk_score", "risk", "predicted_risk", "spoilage_prob"]:
            if candidate in df.columns:
                risk_col = candidate
                break

        if risk_col is None:
            df["risk_score"] = df.get("temperature", 0).astype(float).sub(df.get("target_temp", 8.0)).abs()
            risk_col = "risk_score"

        if "zone_id" in df.columns:
            risky_zone = df.groupby("zone_id")[risk_col].mean().sort_values(ascending=False).index[0]
            zone_text = str(risky_zone)
        else:
            zone_text = "zona yang paling sering overshoot"

        if "temperature" in df.columns and "humidity" in df.columns:
            correlation = float(df[["temperature", "humidity"]].corr().iloc[0, 1])
        else:
            correlation = 0.0

        peak_row = df.loc[df[risk_col].astype(float).idxmax()]
        peak_hour = peak_row.get("hour", peak_row.get("timestamp", "jam tak diketahui"))
        if hasattr(peak_hour, "isoformat"):
            peak_hour = peak_hour.isoformat()

        pattern = (
            f"Risiko tertinggi muncul di {zone_text} pada {peak_hour}. "
            f"Korelasi suhu-kelembapan saat ini {correlation:+.2f}, yang menunjukkan pola intervensi belum cukup cepat."
        )
        recommendation = (
            "Perketat alert untuk zona sensitif, jadwalkan inspeksi pendingin sebelum jam puncak, "
            "dan pindahkan batch bernilai tinggi ke zona aman saat suhu mulai drift."
        )
        potential_saving = int(max(0, df[risk_col].astype(float).mean()) * 2500000)

        return {
            "pattern": pattern,
            "recommendation": recommendation,
            "potential_saving_rp": potential_saving,
        }

    def generate_decision_options(self, situation: str):
        """Buat tiga opsi keputusan operasional untuk situasi tertentu."""

        situation_lower = str(situation or "").lower()
        critical_hint = any(keyword in situation_lower for keyword in ["krit", "expired", "naik", "panas", "delay"])

        options = [
            {
                "option_name": "Tahan dan Stabilkan Zona",
                "pros": "Risiko kerusakan tambahan bisa dikurangi tanpa memindahkan barang.",
                "cons": "Respons lebih lambat jika suhu terus naik.",
                "recommended": not critical_hint,
            },
            {
                "option_name": "Pindahkan Batch Sensitif",
                "pros": "Batch paling mahal/rapuh aman lebih cepat.",
                "cons": "Ada biaya handling dan potensi antrian di zona tujuan.",
                "recommended": critical_hint,
            },
            {
                "option_name": "Aktifkan Protokol Darurat",
                "pros": "Memberi sinyal kuat ke tim untuk tindakan cepat.",
                "cons": "Bisa terasa berlebihan jika situasi masih stabil.",
                "recommended": False,
            },
        ]
        return options
