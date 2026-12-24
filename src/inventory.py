"""
Node Inventory and Lateral Transshipment / Backhaul Manager.
Tracks per-node stock (medicine, food, general) and coordinates nearest-node
lateral fetches and return-leg backhaul pickups when hub stock depletes.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Set, Tuple

from src.models import DeliveryRequest
from src.network import DumkiNetwork

DEFAULT_CATEGORIES: Tuple[str, ...] = ("medicine", "food", "general")


@dataclass
class InventoryManager:
    """Manages initial stock across hub and delivery nodes plus transshipment/backhaul."""

    hub_id: str
    stock: Dict[str, Dict[str, int]]
    enable_transshipment: bool = False
    hub_restock_threshold: int = 1
    unit_weight_kg: float = 1.0

    # Operational telemetry
    hub_fulfillments: int = 0
    lateral_transshipments: int = 0
    backhaul_pickups: int = 0
    stockout_blocks: int = 0
    _reserved_donor_stock: Dict[Tuple[str, str], int] = field(default_factory=dict)

    @classmethod
    def from_network(
        cls,
        network: DumkiNetwork,
        hub_initial_stock: Optional[Dict[str, int]] = None,
        node_initial_stock: Optional[Dict[str, int]] = None,
        enable_transshipment: bool = False,
        hub_restock_threshold: int = 1,
        unit_weight_kg: float = 1.0,
    ) -> "InventoryManager":
        """Builds an InventoryManager initialized for DEPOT-PSTU and all delivery nodes."""
        hub_id = network.get_depot_id()
        hub_defaults = dict(hub_initial_stock or {"medicine": 4, "food": 4, "general": 4})
        node_defaults = dict(node_initial_stock or {"medicine": 2, "food": 2, "general": 2})

        stock: Dict[str, Dict[str, int]] = {hub_id: dict(hub_defaults)}
        for node_id in network.delivery_nodes:
            stock[node_id] = dict(node_defaults)

        return cls(
            hub_id=hub_id,
            stock=stock,
            enable_transshipment=enable_transshipment,
            hub_restock_threshold=hub_restock_threshold,
            unit_weight_kg=unit_weight_kg,
        )

    def get_hub_stock(self, category: str) -> int:
        return self.stock.get(self.hub_id, {}).get(category, 0)

    def get_node_stock(self, node_id: str, category: str) -> int:
        return self.stock.get(node_id, {}).get(category, 0)

    def can_fulfill_from_hub(self, category: str) -> bool:
        return self.get_hub_stock(category) > 0

    def consume_hub_stock(self, category: str) -> bool:
        """Consumes 1 unit from hub stock if available."""
        if not self.can_fulfill_from_hub(category):
            self.stockout_blocks += 1
            return False
        self.stock[self.hub_id][category] -= 1
        self.hub_fulfillments += 1
        return True

    def restock_hub(self, category: str, qty: int = 1) -> None:
        """Adds replenished units to hub inventory."""
        self.stock.setdefault(self.hub_id, {})
        self.stock[self.hub_id][category] = self.stock[self.hub_id].get(category, 0) + qty

    def find_nearest_donor(
        self,
        category: str,
        origin_node_id: str,
        network: DumkiNetwork,
    ) -> Optional[str]:
        """Finds the nearest non-hub node with available stock of `category`."""
        candidates: List[Tuple[float, str]] = []
        for node_id, inv in self.stock.items():
            if node_id == self.hub_id:
                continue
            if inv.get(category, 0) > 0:
                dist = network.get_distance_km(origin_node_id, node_id)
                candidates.append((dist, node_id))
        if not candidates:
            return None
        candidates.sort(key=lambda item: (item[0], item[1]))
        return candidates[0][1]

    def reserve_donor_stock(self, donor_id: str, category: str) -> bool:
        """Decrements donor node stock by 1 unit when dispatched for lateral pickup/backhaul."""
        if donor_id == self.hub_id or self.get_node_stock(donor_id, category) <= 0:
            return False
        self.stock[donor_id][category] -= 1
        return True

    def select_backhaul(
        self,
        current_node_id: str,
        network: DumkiNetwork,
        pending_orders: Iterable[DeliveryRequest],
        inbound_restocks: Set[str],
    ) -> Optional[Tuple[str, str]]:
        """
        Selects a (donor_id, category) for return-leg backhaul pickup after a delivery.
        Prioritizes categories that currently have pending orders at zero hub stock,
        then categories at or below `hub_restock_threshold`.
        Prefers zero-detour pickup at `current_node_id` when available, otherwise the
        minimum-detour donor node.
        """
        if not self.enable_transshipment:
            return None

        needed_categories: List[str] = []
        pending_cats = [
            req.category for req in pending_orders
            if self.get_hub_stock(req.category) == 0 and req.category not in inbound_restocks
        ]
        for cat in pending_cats:
            if cat not in needed_categories:
                needed_categories.append(cat)

        for cat in DEFAULT_CATEGORIES:
            if (
                cat not in needed_categories
                and cat not in inbound_restocks
                and self.get_hub_stock(cat) <= self.hub_restock_threshold
            ):
                needed_categories.append(cat)

        for cat in needed_categories:
            # Prefer picking up directly at the delivery destination (zero detour)
            if current_node_id != self.hub_id and self.get_node_stock(current_node_id, cat) > 0:
                return current_node_id, cat

            # Otherwise choose donor minimizing return-leg detour:
            # dist(current_node -> donor) + dist(donor -> hub)
            best_donor: Optional[str] = None
            best_return_dist = float("inf")
            for node_id, inv in self.stock.items():
                if node_id == self.hub_id or inv.get(cat, 0) <= 0:
                    continue
                detour_dist = (
                    network.get_distance_km(current_node_id, node_id)
                    + network.get_distance_km(node_id, self.hub_id)
                )
                if detour_dist < best_return_dist:
                    best_return_dist = detour_dist
                    best_donor = node_id
            if best_donor is not None:
                return best_donor, cat

        return None
