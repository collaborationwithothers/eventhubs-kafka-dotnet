# Kubernetes JSON schemas

These files describe the valid fields of each Kubernetes resource kind that our charts render or our tests validate. `kubeconform` checks rendered manifests against them. They are committed so that a chart check never depends on a download.

- Source: [yannh/kubernetes-json-schema](https://github.com/yannh/kubernetes-json-schema/tree/d1c4696e4196b30341bd6831f1eaead0585ce936/v1.35.0-standalone-strict), commit `d1c4696e4196b30341bd6831f1eaead0585ce936`, copied unchanged.
- Licence: Apache 2.0, in [LICENSE](LICENSE).
- SHA-256 of each file: [SHA256SUMS](SHA256SUMS).

Always validate through [kubeconform.sh](../kubeconform.sh), which reads only this directory. `infra/scripts/tests/test_kubeconform_offline.py` fails when a schema differs from its recorded SHA-256, or when other code runs `kubeconform` directly.

## Add a schema

A chart that renders a new kind fails with `could not find schema for <kind>`. To add it:

1. Download the file named `<kind>-<group>-<version>.json` from the source directory above, at a full commit SHA. The kind is in lower case. The group stops at its first dot, so a `networking.k8s.io/v1` NetworkPolicy is `networkpolicy-networking-v1.json`. A core kind has no group, for example `configmap-v1.json`.
2. Add its SHA-256 to `SHA256SUMS` and to `SCHEMAS` in the test.
3. If the commit differs from the one above, record it here.

For a new Kubernetes version, take the same files from that version's directory, remove the old ones and follow steps 2 and 3. Then change the version in `kubeconform.sh` and in that script's entry in `ALLOWED_LINES` in the test.
