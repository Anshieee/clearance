- `clearance gate hold`, `gate release`, `gate run`, `hold`, `release` and `register` say why a required clearance token is missing, and what to
  do: the core signs no tokens, or the clearance has ended (7 days after the change was cleared by default, 24 hours for a Terraform plan)
  and needs a new commit, or a new plan. Before, no message named an ended clearance. The refusal and its exit code are the
  same. The Argo CD wait Job's message and the page of `CMP-REFUSED-TOKEN` name an ended clearance too.
