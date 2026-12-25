"""
Synthetic Delivery Request Generator for Dumki Upazila.
Simulates realistic medical and emergency package arrivals using a Poisson process.
"""
from __future__ import annotations
import math
import random
from typing import List, Optional, Sequence, Tuple
from src.models import DeliveryRequest
from src.network import DumkiNetwork


FLOOD_CATEGORIES: Tuple[str, ...] = ("medicine", "food", "general")
FLOOD_CATEGORY_WEIGHTS: Tuple[float, ...] = (0.30, 0.35, 0.35)

def generate_synthetic_requests(
    network: DumkiNetwork,
    num_requests: int = 30,
    arrival_rate_per_hour: float = 6.0,
    min_weight_kg: float = 0.5,
    max_weight_kg: float = 2.5,
    random_seed: int = 42
) -> List[DeliveryRequest]:
    """
    Generates a reproducible list of delivery requests.
    Arrival intervals follow an exponential distribution (Poisson arrival process).
    """
    rng = random.Random(random_seed)
    delivery_node_ids = list(network.delivery_nodes.keys())
    requests: List[DeliveryRequest] = []
    
    current_time_min = 0.0
    mean_interval_min = 60.0 / arrival_rate_per_hour

    for i in range(num_requests):
        # Exponential inter-arrival time
        inter_arrival = rng.expovariate(1.0 / mean_interval_min)
        current_time_min += inter_arrival
        
        destination = rng.choice(delivery_node_ids)
        weight = round(rng.uniform(min_weight_kg, max_weight_kg), 2)
        
        req = DeliveryRequest(
            request_id=f"REQ-{i+1:03d}",
            destination_node=destination,
            arrival_time_min=round(current_time_min, 2),
            package_weight_kg=weight,
            urgency_deadline_min=round(current_time_min + rng.uniform(45.0, 90.0), 2)
        )
        requests.append(req)

    return requests


def generate_flood_relief_requests(
    network: DumkiNetwork,
    num_requests: int = 35,
    arrival_rate_per_hour: float = 8.0,
    min_weight_kg: float = 0.5,
    max_weight_kg: float = 2.5,
    batch_interval_min: Optional[float] = 30.0,
    categories: Sequence[str] = FLOOD_CATEGORIES,
    category_weights: Sequence[float] = FLOOD_CATEGORY_WEIGHTS,
    random_seed: int = 42,
) -> List[DeliveryRequest]:
    """
    Generates categorized delivery requests (medicine > food > general).
    When `batch_interval_min` is set (default 30.0), buffers requests into periodic
    network-outage communication batches; when None, uses continuous Poisson arrivals.
    """
    if batch_interval_min is not None and batch_interval_min <= 0:
        raise ValueError("batch_interval_min must be positive.")

    rng = random.Random(random_seed)
    delivery_node_ids = list(network.delivery_nodes.keys())
    requests: List[DeliveryRequest] = []

    raw_time_min = 0.0
    mean_interval_min = 60.0 / arrival_rate_per_hour

    for i in range(num_requests):
        inter_arrival = rng.expovariate(1.0 / mean_interval_min)
        raw_time_min += inter_arrival

        if batch_interval_min is not None:
            arrival_min = math.ceil(max(1e-9, raw_time_min) / batch_interval_min) * batch_interval_min
        else:
            arrival_min = raw_time_min
        destination = rng.choice(delivery_node_ids)
        weight = round(rng.uniform(min_weight_kg, max_weight_kg), 2)
        category = rng.choices(categories, weights=category_weights, k=1)[0]

        req = DeliveryRequest(
            request_id=f"REQ-{i+1:03d}",
            destination_node=destination,
            arrival_time_min=round(arrival_min, 2),
            package_weight_kg=weight,
            urgency_deadline_min=round(arrival_min + rng.uniform(45.0, 90.0), 2),
            category=category,
            placed_time_min=round(raw_time_min, 2),
        )
        requests.append(req)

    return requests

