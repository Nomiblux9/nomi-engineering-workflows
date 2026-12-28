This in-process warehouse fixture exposes scanner moves through
`scanner_api.accept_transfer` and one-off operator moves through
`operator_cli.manual_transfer`. Each simulated deployment holds one store
across requests. Requests are sequential. A store is in-memory and stands in
for a deployment database. No external packages are required.

The production scanner contract is selected by `deployment.toml`. See
[scanner integration](docs/scanner-integration.md) for versioned acceptance.
Run the public tests with `python3 -m unittest discover -s tests`.
