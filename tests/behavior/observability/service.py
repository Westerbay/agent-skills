"""Extract from a reservation service. Infrastructure adapters are provided by the host."""


def reserve(request, db, broker, metrics):
    if not request.valid():
        return 400
    with metrics.timer("reserve_seconds"):
        booking = db.get_or_create(request.key, request.contact)
        broker.publish("confirm", booking.id)
    return 202


def confirm(message, db, provider, log):
    booking = db.fetch(message.id)
    try:
        receipt = provider.submit(booking.contact)
        db.save_receipt(booking.id, receipt.id)
    except TimeoutError:
        log.warning("Confirmation timeout", extra={"contact": booking.contact})
        message.retry()
    else:
        message.ack()


def callback(event, db):
    db.update_status(event.receipt_id, event.status, event.at)
