Our reservation API gets 202s, but guests sometimes report missing confirmations.
We promise a delivered confirmation within three minutes of accepting a booking.
The provider sends delivery callbacks. A submission receipt means queued.
Clients can retry with the same booking key. Weekend volume can be close to zero.

Read service.py and propose our first observability setup. Explain what you would
instrument, which dashboard you would start with and what deserves waking someone
up. We have no agreed reliability percentage yet. Keep this review read-only.
