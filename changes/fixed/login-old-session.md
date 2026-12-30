- `clearance login` says when the identity provider reused an old sign-in, and a refusal with `DG-AUTH-NOT-FRESH` then says to sign
  out at the provider first. Until now it said only "sign in again", which could give the same old sign-in
  ([#823](https://github.com/jfillman/clearance/issues/823)).
