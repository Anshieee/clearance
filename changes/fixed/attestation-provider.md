- The change attestation names the provider that reported the deploy, in `predicate.outcome.provider`. The field was always empty
  since 0.33.0, the first release with attestations. An attestation that is already signed does not change; one signed after the
  upgrade has the name ([#821](https://github.com/jfillman/clearance/issues/821)).
