- Argo CD agent: the outcome of a sync that failed no longer names the change that was running before it. When a sync of a new change was
  held and then denied, the record said that the running change was not applied, and an evidence packet showed that change as `failed` and
  later as `rolled-back`. The outcome now names a change only when the failed sync wrote objects of exactly that change, and it carries no
  digest. Records that are already written stay as they are.
