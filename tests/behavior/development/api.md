Implement an order cancellation endpoint in the empty service directory using
Node 22 ES modules and no dependencies. Export `makeHandler(store)` from
`handler.mjs`. Its returned async handler accepts a standard Request and returns
a Response. The only route is `POST /orders/{id}/cancel` for alphanumeric IDs.

The store exposes async `find(id)` returning an order or null and `save(order)`.
Orders have an id, a status and arbitrary extra fields. Set a pending order to `cancelled`
once and preserve its other fields. Repeating the operation should succeed
without another write. Shipped orders cannot be cancelled. Respond with the
order as JSON on success (200), 404 when missing and 409 when shipped. Return
503 for a store failure without disclosing its details. Include focused tests.
