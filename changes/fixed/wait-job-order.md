- The Argo CD plugin's wait Job is now in the first sync wave, `-1000000000`, so the application's own PreSync hooks start after it has
  ended. Upgrade the plugin image; the agent chart needs no change. If a PreSync hook of the application creates something that
  the wait Job needs (its CA ConfigMap, a NetworkPolicy, the pull secret of its image), create that before the sync instead.
