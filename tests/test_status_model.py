from src.models.status import ShipmentStatus, is_valid_transition, is_backward_transition


def test_shipped_is_valid_from_created():
    assert is_valid_transition(ShipmentStatus.CREATED, ShipmentStatus.SHIPPED) is True


def test_delivered_is_valid_from_out_for_delivery():
    assert is_valid_transition(ShipmentStatus.OUT_FOR_DELIVERY, ShipmentStatus.DELIVERED) is True


def test_shipped_is_invalid_from_delivered():
    assert is_valid_transition(ShipmentStatus.DELIVERED, ShipmentStatus.SHIPPED) is False


def test_backward_transition_detected():
    assert is_backward_transition(ShipmentStatus.DELIVERED, ShipmentStatus.SHIPPED) is True


def test_same_status_is_not_backward():
    assert is_backward_transition(ShipmentStatus.SHIPPED, ShipmentStatus.SHIPPED) is False


def test_in_transit_to_created_is_backward():
    assert is_backward_transition(ShipmentStatus.IN_TRANSIT, ShipmentStatus.CREATED) is True
