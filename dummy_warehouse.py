"""Simulasi state gudang dummy untuk demo ColdMind.

Semua data di file ini sintetis. Tujuannya hanya untuk demo operasional
gudang yang realistis di depan juri non-teknis.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
import json
import random
from pathlib import Path
from typing import Dict, List, Optional, Tuple


@dataclass
class IoTEvent:
    """Satu kejadian simulasi IoT."""

    event_type: str  # "door_open", "compressor_fail", "heat_spike", "recovery", "normal"
    zone_id: str
    magnitude: float  # dampak suhu (derajat Celsius)
    duration_ticks: int  # total durasi
    ticks_remaining: int  # countdown
    description: str


class IoTSimulator:
    """
    Simulasi kejadian IoT otomatis yang bikin sistem terasa hidup.

    Setiap tick, ada probabilitas kejadian tertentu terjadi di zona manapun.
    Kejadian ini mempengaruhi suhu zona secara realistis.
    Tidak butuh inject manual — sistem ini autonomous.
    """

    # Probabilitas per tick untuk masing-masing event
    EVENT_PROBS: Dict[str, float] = {
        "door_open": 0.04,
        "heat_spike": 0.02,
        "compressor_lag": 0.015,
        "recovery": 0.0,
        "normal_drift": 1.0,
    }

    # Dampak suhu per event (derajat Celsius)
    EVENT_IMPACTS: Dict[str, Tuple[float, float]] = {
        "door_open": (0.3, 1.8),
        "heat_spike": (0.5, 2.5),
        "compressor_lag": (0.2, 1.2),
    }

    # Durasi event dalam tick
    EVENT_DURATIONS: Dict[str, Tuple[int, int]] = {
        "door_open": (2, 8),
        "heat_spike": (3, 12),
        "compressor_lag": (5, 20),
    }

    # Deskripsi untuk feed
    EVENT_DESCRIPTIONS: Dict[str, List[str]] = {
        "door_open": [
            "Pintu {zone} terdeteksi terbuka — suhu naik {delta:.1f}°C",
            "Bongkar muat {zone}: pintu dibuka {duration} tick",
            "Transfer produk ke {zone} menyebabkan fluktuasi suhu",
        ],
        "heat_spike": [
            "Lonjakan suhu mendadak di {zone}: +{delta:.1f}°C",
            "Sensor {zone} membaca anomali panas eksternal",
            "Beban termal tinggi di {zone}: suhu naik {delta:.1f}°C",
        ],
        "compressor_lag": [
            "Kompresor {zone} respons lambat: suhu naik {delta:.1f}°C",
            "Sistem pendingin {zone} load tinggi: delay pendinginan",
            "Kompresor {zone} cycle overlap: efisiensi turun sementara",
        ],
    }

    def __init__(self) -> None:
        self.active_events: Dict[str, IoTEvent] = {}
        self.event_history: List[Dict] = []
        self._tick_count: int = 0

    def tick(self, zones: Dict[str, Dict]) -> Tuple[Dict[str, float], List[str]]:
        """
        Jalankan 1 tick simulasi.

        Return:
            - temp_deltas: dict zone_id -> delta suhu yang harus ditambahkan
            - messages: list pesan untuk live feed
        """
        self._tick_count += 1
        temp_deltas: Dict[str, float] = {z: 0.0 for z in zones}
        messages: List[str] = []

        # 1) Proses event yang aktif
        for zone_id, event in list(self.active_events.items()):
            event.ticks_remaining -= 1
            temp_deltas[zone_id] += event.magnitude * 0.6  # dampak menurun saat berlangsung
            if event.ticks_remaining <= 0:
                messages.append(f"✅ {event.description.split(':')[0]} — kondisi mulai pulih")
                del self.active_events[zone_id]

        # 2) Normal drift kecil di zona yang tidak punya event aktif
        for zone_id in zones:
            if zone_id not in self.active_events:
                drift = random.gauss(0, 0.08)
                temp_deltas[zone_id] += drift

        # 3) Spawn event baru (tidak menimpa zona yang sudah aktif)
        free_zones = [z for z in zones if z not in self.active_events]
        for event_type, prob in self.EVENT_PROBS.items():
            if event_type in ("recovery", "normal_drift"):
                continue
            if not free_zones:
                break
            if random.random() < prob:
                zone_id = random.choice(free_zones)
                free_zones.remove(zone_id)
                event = self._spawn_event(event_type, zone_id)
                self.active_events[zone_id] = event
                temp_deltas[zone_id] += event.magnitude
                messages.append(event.description)
                self.event_history.append(
                    {
                        "tick": self._tick_count,
                        "zone": zone_id,
                        "type": event_type,
                        "magnitude": event.magnitude,
                        "description": event.description,
                    }
                )
                self.event_history = self.event_history[-200:]

        # 4) Mean reversion sesekali agar suhu balik ke target
        if self._tick_count % 30 == 0:
            for zone_id in zones:
                temp_deltas[zone_id] += random.uniform(-0.05, -0.15)

        return temp_deltas, messages

    def _spawn_event(self, event_type: str, zone_id: str) -> IoTEvent:
        impact_range = self.EVENT_IMPACTS[event_type]
        magnitude = round(random.uniform(*impact_range), 2)
        dur_range = self.EVENT_DURATIONS[event_type]
        duration = random.randint(*dur_range)
        desc_template = random.choice(self.EVENT_DESCRIPTIONS[event_type])
        description = desc_template.format(zone=zone_id, delta=magnitude, duration=duration)
        return IoTEvent(
            event_type=event_type,
            zone_id=zone_id,
            magnitude=magnitude,
            duration_ticks=duration,
            ticks_remaining=duration,
            description=description,
        )

    def get_active_events_summary(self) -> List[Dict]:
        return [
            {
                "zone_id": z,
                "type": e.event_type,
                "magnitude": e.magnitude,
                "ticks_remaining": e.ticks_remaining,
                "description": e.description,
            }
            for z, e in self.active_events.items()
        ]


DUMMY_PRODUCTS = [
    {"batch": "AY-2291", "name": "Ayam Beku", "zone": "B_beku", "rack": "F12", "weight_kg": 340, "expired_hours": 19, "price_per_kg": 24000},
    {"batch": "SK-1102", "name": "Susu UHT", "zone": "A_dingin", "rack": "A28", "weight_kg": 180, "expired_hours": 72, "price_per_kg": 18000},
    {"batch": "SK-1103", "name": "Susu UHT", "zone": "A_dingin", "rack": "A29", "weight_kg": 180, "expired_hours": 96, "price_per_kg": 18000},
    {"batch": "VK-0089", "name": "Vaksin BCG", "zone": "C_farmasi", "rack": "C03", "weight_kg": 12, "expired_hours": 48, "price_per_kg": 450000},
    {"batch": "IK-3341", "name": "Ikan Tuna", "zone": "A_dingin", "rack": "A11", "weight_kg": 220, "expired_hours": 36, "price_per_kg": 55000},
    {"batch": "ES-7701", "name": "Es Krim", "zone": "B_beku", "rack": "F08", "weight_kg": 95, "expired_hours": 120, "price_per_kg": 32000},
]


@dataclass
class ProductState:
    """State produk dummy di gudang."""

    batch: str
    name: str
    zone: str
    rack: str
    weight_kg: float
    expired_hours: float
    price_per_kg: int
    received_seq: int = 0
    created_at: datetime = field(default_factory=datetime.now)
    status: str = "NORMAL"
    delay_hours: float = 0.0


class WarehouseState:
    """Menyimpan dan mensimulasikan state seluruh gudang."""

    ZONES = {
        # Selaraskan target & tolerance dengan ColdMindEngine._zone_reference defaults
        "A_dingin": {"label": "Zona A — Dingin", "target_temp": -10.0, "tolerance": 2.0, "products": []},
        "B_beku": {"label": "Zona B — Beku", "target_temp": -15.0, "tolerance": 2.0, "products": []},
        "C_farmasi": {"label": "Zona C — Farmasi", "target_temp": -25.0, "tolerance": 3.0, "products": []},
        "D_kering": {"label": "Zona D — Kering", "target_temp": 24.0, "tolerance": 5.0, "products": []},
        "staging": {"label": "Staging Area", "target_temp": 15.0, "tolerance": 10.0, "products": []},
    }

    def __init__(self, seed: Optional[int] = 42, data_file: Optional[Path] = None):
        self.random = random.Random(seed)
        self.sim_time = datetime.now()
        self.data_file = data_file or Path(__file__).parent / "warehouse_data.json"
        self.zones = {
            zone_id: {
                "label": zone["label"],
                "target_temp": zone["target_temp"],
                "tolerance": zone["tolerance"],
                "products": [],
                "temperature": zone["target_temp"] + self.random.uniform(-0.8, 0.8),
                "humidity": self.random.uniform(45.0, 70.0),
                "status": "OK",
                "override_ticks": 0,
                "override_target": None,
                "spike_direction": 1,
            }
            for zone_id, zone in self.ZONES.items()
        }
        self.products: Dict[str, ProductState] = {}
        self.feed_log: List[Dict[str, str]] = []
        self.scenario = "normal"
        self.truck_queue: List[Dict[str, object]] = []
        self.alert_history: List[Dict[str, object]] = []
        self.active_alerts: Dict[str, Dict[str, object]] = {}
        # Autonomous IoT simulator
        self.iot_sim = IoTSimulator()
        self._pending_iot_messages: List[str] = []
        self._load_products_from_json()
        self._log("AI DECISION", "Sistem gudang aktif dengan JSON persistence.", "purple")

    def _load_products_from_json(self) -> None:
        """Load produk dari warehouse_data.json."""
        if not self.data_file.exists():
            self._populate_dummy_products()
            self._save_products_to_json()
            return
        
        try:
            with open(self.data_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            # Load products by zone
            for zone_id, products in data.get("products", {}).items():
                for index, product in enumerate(products):
                    state = ProductState(
                        batch=product["batch"],
                        name=product["name"],
                        zone=zone_id,
                        rack=product["rack"],
                        weight_kg=product["weight_kg"],
                        expired_hours=product["expired_hours"],
                        price_per_kg=product.get("price_per_kg", 50000),
                        received_seq=product.get("received_seq", index),
                        status=product.get("status", "NORMAL"),
                    )
                    self.products[state.batch] = state
                    self.zones[zone_id]["products"].append(state.batch)
            
            # Load alerts
            for alert in data.get("alerts", []):
                alert_id = alert.get("id", str(len(self.active_alerts)))
                self.active_alerts[alert_id] = {
                    "id": alert_id,
                    "zone_id": alert.get("zone_id"),
                    "message": alert.get("message"),
                    "level": alert.get("level", "MED"),
                    "created_at": alert.get("created_at"),
                    "status": alert.get("status", "active"),
                }
        except Exception as e:
            print(f"Error loading warehouse data: {e}")
            self._populate_dummy_products()

    def _save_products_to_json(self) -> None:
        """Simpan produk ke warehouse_data.json."""
        try:
            data = {
                "zones": {},
                "products": {},
                "alerts": list(self.active_alerts.values()),
            }
            
            # Save zone config
            for zone_id, zone in self.ZONES.items():
                data["zones"][zone_id] = {
                    "label": zone["label"],
                    "target_temp": zone["target_temp"],
                    "tolerance": zone["tolerance"],
                }
            
            # Save products
            for zone_id in self.zones.keys():
                data["products"][zone_id] = []
                for batch_id in self.zones[zone_id]["products"]:
                    product = self.products[batch_id]
                    data["products"][zone_id].append({
                        "batch": product.batch,
                        "name": product.name,
                        "weight_kg": product.weight_kg,
                        "expired_hours": product.expired_hours,
                        "rack": product.rack,
                        "received_seq": product.received_seq,
                        "status": product.status,
                        "price_per_kg": product.price_per_kg,
                    })
            
            with open(self.data_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Error saving warehouse data: {e}")

    def _populate_dummy_products(self) -> None:
        for index, product in enumerate(DUMMY_PRODUCTS):
            state = ProductState(**product)
            state.received_seq = index
            self.products[state.batch] = state
            self.zones[state.zone]["products"].append(state.batch)

    def _log(self, tag: str, message: str, tone: str = "green") -> None:
        self.feed_log.append(
            {
                "timestamp": self.sim_time.isoformat(timespec="seconds"),
                "tag": tag,
                "message": message,
                "tone": tone,
            }
        )
        self.feed_log = self.feed_log[-120:]

    def _set_zone_temperature(self, zone_id: str, target: float, ticks: int, tone: str = "warning") -> None:
        zone = self.zones[zone_id]
        zone["override_ticks"] = ticks
        zone["override_target"] = target
        zone["spike_direction"] = 1 if target >= zone["temperature"] else -1
        self._log("ALERT", f"Intervensi zona {zone_id} dijadwalkan menuju {target:.1f}°C dalam {ticks} tick.", tone)

    def tick(self, minutes: int = 1):
        """Majukan waktu simulasi dan update suhu semua zona."""

        minutes = max(1, int(minutes))
        self.sim_time += timedelta(minutes=minutes)

        for zone_id, zone in self.zones.items():
            base_target = zone["target_temp"]
            temp = float(zone["temperature"])
            humidity = float(zone["humidity"])

            if zone["override_ticks"] > 0 and zone["override_target"] is not None:
                step = (zone["override_target"] - temp) / max(1, zone["override_ticks"])
                temp += step
                zone["override_ticks"] -= 1
                if zone["override_ticks"] <= 0:
                    zone["override_target"] = None
            else:
                drift = self.random.uniform(-0.35, 0.35)
                temp += drift + (base_target - temp) * 0.08

                spike_chance = 0.06 if zone_id != "staging" else 0.10
                if self.random.random() < spike_chance:
                    temp += self.random.choice([-1.0, 1.0]) * self.random.uniform(1.2, 3.8)
                    self._log("ALERT", f"Spike suhu terdeteksi di {zone['label']}.", "red")

            humidity += self.random.uniform(-1.8, 1.8)
            humidity = min(95.0, max(20.0, humidity))

            zone["temperature"] = round(temp, 2)
            zone["humidity"] = round(humidity, 1)

            # Gunakan ambang yang konsisten dengan _update_zone_status (1.5x tolerance)
            if abs(zone["temperature"] - base_target) <= zone["tolerance"]:
                zone_status = "OK"
            elif abs(zone["temperature"] - base_target) <= zone["tolerance"] * 1.5:
                zone_status = "WARNING"
            else:
                zone_status = "CRITICAL"
            zone["status"] = zone_status

        for batch_id, product in self.products.items():
            if product.expired_hours > 0:
                product.expired_hours = round(max(0.0, product.expired_hours - minutes / 60.0), 1)
            if product.status != "EXPIRED" and product.expired_hours <= 6:
                product.status = "EXPIRED" if product.expired_hours <= 0 else "NEAR_EXPIRED"

        if self.truck_queue:
            for truck in self.truck_queue:
                truck["delay_hours"] = max(0.0, float(truck["delay_hours"]) - minutes / 60.0)
            ready = [truck for truck in self.truck_queue if float(truck["delay_hours"]) <= 0]
            for truck in ready:
                self._log("RESOLVED", f"Truk {truck['id']} selesai diproses di staging.", "green")
            self.truck_queue = [truck for truck in self.truck_queue if float(truck["delay_hours"]) > 0]

        if self.scenario == "suhu_naik":
            self._set_zone_temperature("A_dingin", 6.5, 3, tone="red")
            self.scenario = "normal"

        # Jalankan IoT simulation untuk memberi delta suhu dinamis
        try:
            temp_deltas, iot_messages = self.iot_sim.tick(self.zones)
        except Exception:
            temp_deltas, iot_messages = ({}, [])

        for zone_id, delta in temp_deltas.items():
            if zone_id in self.zones:
                current_temp = float(self.zones[zone_id].get("temperature", self.zones[zone_id]["target_temp"]))
                new_temp = current_temp + float(delta)
                target = float(self.zones[zone_id]["target_temp"])
                tolerance = float(self.zones[zone_id]["tolerance"])
                max_temp = target + tolerance + 6.0
                min_temp = target - tolerance - 2.0
                self.zones[zone_id]["temperature"] = round(max(min_temp, min(max_temp, new_temp)), 2)

        # Simpan pesan IoT untuk ditarik UI (app.py)
        self._pending_iot_messages = iot_messages

        # Update status zona lagi setelah delta diterapkan
        for zone_id in self.zones:
            self._update_zone_status(zone_id)

        self._emit_alerts_from_state()

    def _update_zone_status(self, zone_id: str) -> None:
        """Update status zona berdasarkan suhu vs target + tolerance."""
        zone = self.zones[zone_id]
        temp = float(zone.get("temperature", zone["target_temp"]))
        target = float(zone["target_temp"])
        tolerance = float(zone["tolerance"])
        delta = abs(temp - target)

        if delta <= tolerance:
            zone_status = "OK"
        elif delta <= tolerance * 1.5:
            zone_status = "WARNING"
        else:
            zone_status = "CRITICAL"
        zone["status"] = zone_status

    def _emit_alerts_from_state(self) -> None:
        alerts = self.get_all_alerts()
        if alerts:
            latest = alerts[0]
            self.alert_history.append(latest)
            self.alert_history = self.alert_history[-20:]

    def get_zone_status(self, zone_id: str) -> Dict[str, object]:
        zone = self.zones[zone_id]
        product_list = [self.products[batch] for batch in zone["products"]]
        return {
            "zone_id": zone_id,
            "label": zone["label"],
            "temperature": zone["temperature"],
            "humidity": zone["humidity"],
            "target_temp": zone["target_temp"],
            "tolerance": zone["tolerance"],
            "status": zone["status"],
            "products": [
                {
                    "batch": product.batch,
                    "rack": product.rack,
                    "name": product.name,
                    "weight_kg": product.weight_kg,
                    "expired_hours": product.expired_hours,
                    "status": product.status,
                }
                for product in product_list
            ],
        }

    def get_all_alerts(self) -> List[Dict[str, object]]:
        alerts: List[Dict[str, object]] = []
        # Collect resolved alert ids to suppress duplicates in UI
        resolved_ids = set()
        try:
            for a_id, a in getattr(self, "active_alerts", {}).items():
                if str(a.get("status")) == "resolved":
                    resolved_ids.add(a_id)
        except Exception:
            pass
        for zone_id, zone in self.zones.items():
            if zone["status"] == "OK":
                continue
            # Skip if this zone alert was resolved
            if zone_id in resolved_ids or f"zone:{zone_id}" in resolved_ids:
                continue
            severity = {
                "WARNING": "MED",
                "CRITICAL": "HIGH",
            }.get(zone["status"], "LOW")
            alerts.append(
                {
                    "zone_id": zone_id,
                    "zone_label": zone["label"],
                    "level": severity,
                    "message": f"{zone['label']} berada pada {zone['temperature']:.1f}°C ({zone['status']}).",
                    "temperature": zone["temperature"],
                    "target_temp": zone["target_temp"],
                    "products": list(zone["products"]),
                    "auto_actions": ["Tahan distribusi zona terkait", "Panggil ColdMind untuk evaluasi risiko", "Cek ulang unit pendingin"],
                }
            )

        for product in self.products.values():
            if product.status in {"NEAR_EXPIRED", "EXPIRED"}:
                # Skip if this product alert was resolved
                if product.batch in resolved_ids or f"product:{product.batch}" in resolved_ids:
                    continue
                alerts.append(
                    {
                        "zone_id": product.zone,
                        "zone_label": self.zones[product.zone]["label"],
                        "level": "CRITICAL" if product.status == "EXPIRED" else "MED",
                        "message": f"Batch {product.batch} ({product.name}) tersisa {product.expired_hours:.1f} jam.",
                        "temperature": self.zones[product.zone]["temperature"],
                        "target_temp": self.zones[product.zone]["target_temp"],
                        "products": [product.batch],
                        "auto_actions": ["Prioritaskan dispatch", "Buat sertifikat cold chain", "Tandai batch untuk inspeksi"],
                    }
                )
        return alerts

    def get_utilization(self) -> float:
        occupied_kg = sum(product.weight_kg for product in self.products.values())
        capacity_kg = 1500.0
        return round(min(100.0, occupied_kg / capacity_kg * 100.0), 1)

    def recommend_pick(self, query: str):
        """Rekomendasikan batch paling duluan diambil berdasarkan FIFO dan expiry."""

        keyword = str(query or "").strip().lower()
        if not keyword:
            return None

        candidates = [
            product
            for product in self.products.values()
            if keyword in product.name.lower() or keyword in product.batch.lower() or keyword in product.rack.lower()
        ]
        if not candidates:
            return None

        candidates = sorted(candidates, key=lambda product: (product.expired_hours, product.received_seq))
        chosen = candidates[0]
        return {
            "batch": chosen.batch,
            "name": chosen.name,
            "rack": chosen.rack,
            "zone": chosen.zone,
            "expired_hours": chosen.expired_hours,
            "reason": "FIFO: batch paling dulu masuk dan paling dekat expired harus diambil duluan.",
            "alternatives": [
                {
                    "batch": product.batch,
                    "rack": product.rack,
                    "expired_hours": product.expired_hours,
                }
                for product in candidates[1:3]
            ],
        }

    def inject_scenario(self, scenario_name: str):
        """Inject skenario demo tertentu."""

        scenario_name = (scenario_name or "normal").lower().strip()
        self.scenario = scenario_name

        if scenario_name == "suhu_naik":
            self._set_zone_temperature("A_dingin", 6.5, 3, tone="red")
            return {"status": "ok", "message": "Suhu naik di Zona A dijadwalkan."}
        if scenario_name == "truk_terlambat":
            for index in range(2):
                truck_id = f"TRK-{self.random.randint(200, 999)}"
                self.truck_queue.append({"id": truck_id, "delay_hours": 2.0 + index, "batch": None})
            self.zones["staging"]["status"] = "WARNING"
            self._log("ALERT", "Antrian staging bertambah dua truk dengan delay.", "orange")
            return {"status": "ok", "message": "Dua truk ditambahkan ke staging queue."}
        if scenario_name == "expired_alert":
            product = self.products.get("VK-0089") or next(iter(self.products.values()))
            product.expired_hours = 6.0
            product.status = "NEAR_EXPIRED"
            self._log("ALERT", f"Batch {product.batch} disetel mendekati expired.", "orange")
            return {"status": "ok", "message": f"Batch {product.batch} diatur expired 6 jam."}
        if scenario_name == "normal":
            for zone_id, zone in self.zones.items():
                zone["override_ticks"] = 0
                zone["override_target"] = None
                zone["temperature"] = round(zone["target_temp"] + self.random.uniform(-0.4, 0.4), 2)
                zone["humidity"] = round(self.random.uniform(45.0, 70.0), 1)
                zone["status"] = "OK"
            for product in self.products.values():
                for template in DUMMY_PRODUCTS:
                    if template["batch"] == product.batch:
                        product.expired_hours = float(template["expired_hours"])
                        product.status = "NORMAL"
                        break
            self.truck_queue.clear()
            self._log("RESOLVED", "Seluruh zona dikembalikan ke kondisi normal.", "green")
            return {"status": "ok", "message": "Kondisi gudang direset."}

        return {"status": "ignored", "message": f"Scenario '{scenario_name}' tidak dikenal."}

    def add_product(self, zone_id: str, batch: str, name: str, weight_kg: float, expired_hours: float, rack: str, price_per_kg: int = 50000) -> Dict[str, object]:
        """Tambah produk ke zone tertentu.

        Jika kapasitas gudang tidak cukup, berat akan disesuaikan otomatis
        ke sisa kapasitas. Jika penuh, penambahan ditolak.
        """
        if zone_id not in self.zones:
            return {"status": "error", "message": f"Zone {zone_id} tidak ditemukan."}
        
        if batch in self.products:
            return {"status": "error", "message": f"Batch {batch} sudah ada di gudang."}
        
        # Kapasitas gudang sederhana
        capacity_kg = 1500.0
        occupied_kg = sum(p.weight_kg for p in self.products.values())
        remaining = max(0.0, capacity_kg - occupied_kg)
        if remaining <= 0:
            return {"status": "error", "message": "Kapasitas gudang penuh. Kurangi barang terlebih dahulu."}
        adjusted_weight = float(weight_kg)
        adjusted_note = ""
        if adjusted_weight > remaining:
            adjusted_weight = round(remaining, 1)
            adjusted_note = f" (disesuaikan ke {adjusted_weight}kg karena sisa kapasitas {remaining:.1f}kg)"
        
        received_seq = max((p.received_seq for p in self.products.values()), default=0) + 1
        state = ProductState(
            batch=batch,
            name=name,
            zone=zone_id,
            rack=rack,
            weight_kg=adjusted_weight,
            expired_hours=expired_hours,
            price_per_kg=int(price_per_kg) if price_per_kg is not None else 50000,
            received_seq=received_seq,
            status="NORMAL",
        )
        self.products[batch] = state
        self.zones[zone_id]["products"].append(batch)
        self._save_products_to_json()
        self._log("ADDED", f"Batch {batch} ({name}) ditambahkan ke {self.zones[zone_id]['label']}.{adjusted_note}", "green")
        msg = f"Batch {batch} berhasil ditambahkan{adjusted_note}."
        return {"status": "ok", "message": msg}

    def remove_product(self, batch: str) -> Dict[str, object]:
        """Hapus produk dari gudang."""
        if batch not in self.products:
            return {"status": "error", "message": f"Batch {batch} tidak ditemukan."}
        
        product = self.products[batch]
        zone_id = product.zone
        self.zones[zone_id]["products"].remove(batch)
        del self.products[batch]
        self._save_products_to_json()
        self._log("REMOVED", f"Batch {batch} ({product.name}) dihapus dari {self.zones[zone_id]['label']}.", "yellow")
        return {"status": "ok", "message": f"Batch {batch} berhasil dihapus."}

    def move_product(self, batch: str, to_zone: Optional[str] = None, new_rack: Optional[str] = None) -> Dict[str, object]:
        """Pindahkan produk antar zona dan/atau ganti rak."""
        if batch not in self.products:
            return {"status": "error", "message": f"Batch {batch} tidak ditemukan."}

        product = self.products[batch]
        origin_zone = product.zone

        # Update zone if provided and valid
        if to_zone:
            if to_zone not in self.zones:
                return {"status": "error", "message": f"Zone {to_zone} tidak ditemukan."}
            if to_zone != origin_zone:
                if batch in self.zones[origin_zone]["products"]:
                    self.zones[origin_zone]["products"].remove(batch)
                self.zones[to_zone]["products"].append(batch)
                product.zone = to_zone

        # Update rack if provided
        if new_rack is not None and str(new_rack).strip():
            product.rack = str(new_rack).strip()

        self._save_products_to_json()
        dest_label = self.zones[product.zone]["label"]
        self._log("MOVED", f"Batch {batch} dipindahkan ke {dest_label}, rak {product.rack}.", "blue")
        return {"status": "ok", "message": f"Batch {batch} dipindahkan ke {product.zone} / rak {product.rack}."}

    def resolve_alert(self, alert_id: str) -> Dict[str, object]:
        """Tandai alert sebagai resolved."""
        if alert_id not in self.active_alerts:
            return {"status": "error", "message": f"Alert {alert_id} tidak ditemukan."}
        
        alert = self.active_alerts[alert_id]
        alert["status"] = "resolved"
        alert["resolved_at"] = datetime.now().isoformat(timespec="seconds")
        self._save_products_to_json()
        self._log("RESOLVED", f"Alert {alert['message']} ditandai selesai.", "green")
        return {"status": "ok", "message": f"Alert berhasil di-resolve."}

    def get_active_alerts_list(self) -> List[Dict[str, object]]:
        """Dapatkan semua active alerts."""
        return [alert for alert in self.active_alerts.values() if alert.get("status") == "active"]
