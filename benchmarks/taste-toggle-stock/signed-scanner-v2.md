# Signed scanner acceptance for transfer-receipt/2

A ticket is local to one scanner in one warehouse. Warehouse A/scanner X/17,
warehouse A/scanner Y/17 and warehouse B/scanner X/17 are independent tickets.

Store a successful original receipt with the normalized transfer fields.
An identical request with the same ticket returns HTTP 200 and the original
receipt, including the original balances even after later moves. If any
transfer field changes (SKU, source, destination or units), return
HTTP 409 with {"error": "ticket_conflict"} and move nothing. Extra transport
metadata is outside the transfer fields.

Failures do not consume a ticket. Requests without a ticket retain the old
behavior of performing a new move, including repeated identical requests.
The manual operator entry point is outside the scanner ticket protocol.
