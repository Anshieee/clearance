- An evidence packet names the tree that was cleared. When a waiting change was registered again with another tree, the packet kept
  the first one, and `clearance verify` could then fail a good attestation of the cleared tree. The evidence chain was right. A packet
  made before this fix keeps the wrong tree until it is made again from the chain.
