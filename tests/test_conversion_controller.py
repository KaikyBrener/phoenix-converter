from app.controllers.conversion_controller import ConversionController


def test_get_queue_status_does_not_raise_and_returns_summary(qapp):
    controller = ConversionController()

    status = controller.get_queue_status()

    assert isinstance(status, dict)
    for key in ("total", "pending", "queued", "processing", "completed", "failed"):
        assert key in status
