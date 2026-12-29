- Argo CD agent: the outcome of a sync that waited for an approval names the approved change. Argo CD keeps a render (24 hours by default)
  and applies the one from the hold, whose objects carry no change id. The outcome then named no change, the change showed no outcome, an
  evidence packet did not say that it was applied, and its clearance ended at its horizon although the version still ran. The agent now
  takes the id from the signed clearance for the same target and tree that lists the applied objects. Records that are already written stay
  as they are. To repair a version that already runs: a hard refresh of its Application, then a sync. `clearance changes show ID`
  says `outcome  none reported` for such a change.
