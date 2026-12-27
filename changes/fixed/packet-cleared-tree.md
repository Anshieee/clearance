- An evidence packet names the tree that was cleared. When a waiting change was registered again with another tree, the packet kept
  the first one, and `clearance verify` could then fail a good attestation of the cleared tree. The evidence chain was right. A packet
  made before this fix keeps the wrong tree until it is made again from the chain. The fix holds for records that the core wrote in
  0.27.0 or later: that is the first release whose records name the core as their provider. A change that still waits after it
  took another tree shows the earlier one until the gate writes its next record about it, such as its clear or its denial.
