# Decisions

- D-008: "option 2" (Builder creates repos with a fine-grained GitHub token, least privilege)
- D-014: "My GitHub plan is Free."
- D-015: "can we try setting up with claude code this time? I know cursor works so i want that to also be an option next time"
- D-016: "next time and moving forward let me choose claude code or cursor"
- D-017: "Make test-factory-m00 public so branch protection works."
- D-018: "for the app, use authentik (OIDC), then have it go to a control center home page, and there will be an Engineering Workspace, they click that and it opens the engineering workspace that shows a button to the calculator."
- D-019: "Split into three: M-00 rails and calculator, M-01 Authentik login, M-02 Control Center plus Engineering Workspace."
- D-020: "Run Authentik on my own computer in Docker for the test."
- D-024: "lets try claude code for this one"
- D-025: "local first and then microsoft entra in next brief"
- D-026: "Docker isn't installed yet; I'll install Docker Desktop."
- D-027: "Login protects a simple local page that shows who's signed in, with a sign-out button."
- D-028: "Me plus one test user."
- D-031 (2026-12-02, Dry run M-01 scope change): "Yes, no Redis is fine since Authentik no longer needs it." Confirmed (TEST): M-01 drops Redis from scope. Source: M-01 brief Scope, PR #4.
