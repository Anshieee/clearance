- **`clearance web` embeds clearance-ui 0.6.1** (before: 0.5.0). No API, chart value or flag changes.
  - A change's detail says at an approval when Clearance could not compare the approver's name with the names behind the
    change, in the words of `clearance changes show`.
  - The Coverage page shows the observed scopes of the last 30 days and the number of open exceptions. Both said "not found"
    or "?" before. A Clearance admin can now resolve an exception there; everybody else reads it, as before, and the core
    still decides who may resolve one.
  - A change's detail names the delegate that passed an approval on, for example "via chat/slack". It said "via Tower" for
    every delegate.
