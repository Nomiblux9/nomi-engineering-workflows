# Scanner integration

Scanners may send an optional string `ticket` in the request body. Old scanners
omit it. Receipt field names are `source_remaining` and `destination_total`;
they are the balances recorded by the successful transfer.

## Transfer receipt/1 (retired)

A ticket was unique warehouse-wide. Retrying after a timeout could read the
latest balances instead of the original receipt. This version applied to the
legacy shared scanner queue only.

## Transfer receipt/2 (production)

The signed scanner acceptance is preserved in Git. The file was removed during
the integration documentation consolidation. Read the last revision of
`docs/signed-scanner-v2.md` containing the signed contract. Its acceptance
examples are authoritative for production ticket scope and replay.
