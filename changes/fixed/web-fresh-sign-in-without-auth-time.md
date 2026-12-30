- The web UI's new sign-in for an action that needs a recent one works with an identity provider that sends no `auth_time`. Until now
  that sign-in was always refused.
- The core's API contract no longer says that registering or denying a change and resolving an observation can be refused for an old
  sign-in. They never were: only a clear and break-glass have a limit.
