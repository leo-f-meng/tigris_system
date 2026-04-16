from enum import Enum


class ShipmentStatus(str, Enum):
    CREATED = "CREATED"
    SHIPPED = "SHIPPED"
    IN_TRANSIT = "IN_TRANSIT"
    OUT_FOR_DELIVERY = "OUT_FOR_DELIVERY"
    DELIVERED = "DELIVERED"


VALID_TRANSITIONS: dict[ShipmentStatus, list[ShipmentStatus]] = {
    ShipmentStatus.CREATED: [ShipmentStatus.SHIPPED],
    ShipmentStatus.SHIPPED: [ShipmentStatus.IN_TRANSIT],
    ShipmentStatus.IN_TRANSIT: [ShipmentStatus.OUT_FOR_DELIVERY],
    ShipmentStatus.OUT_FOR_DELIVERY: [ShipmentStatus.DELIVERED],
    ShipmentStatus.DELIVERED: [],
}


def is_valid_transition(current: ShipmentStatus, incoming: ShipmentStatus) -> bool:
    return incoming in VALID_TRANSITIONS.get(current, [])


def is_backward_transition(current: ShipmentStatus, incoming: ShipmentStatus) -> bool:
    if current == incoming:
        return False
    return not is_valid_transition(current, incoming)
