# Taking the Meta app "ChatClipIt Poster" Live

Not switched yet: Avles decides. Checked against Meta's docs on 23 Dec 2026.

**Why.** Posts an app makes in Development mode are only seen by people with a role on the app. They become
visible once the app is Live ([App Modes](https://developers.facebook.com/docs/development/build-and-test/app-modes/)).

**Settings (App settings > Basic)**

| Field | Value |
|---|---|
| Display name | ChatClipIt Poster |
| Contact email | keep the owner's current one |
| Privacy Policy URL | https://selva461.github.io/Clipper-army/privacy.html |
| Terms of Service URL | https://selva461.github.io/Clipper-army/terms.html |
| User data deletion | "Data deletion instructions URL": https://selva461.github.io/Clipper-army/data-deletion.html |
| Category | Business and Pages |
| App icon | app-icon-1024.png (project files, meta-app-live-2026-12-23) |
| App purpose, if shown | the option for yourself or your own business, not for clients |

**Facebook Login > Settings > Valid OAuth Redirect URIs**

`https://selva461.github.io/Clipper-army/facebook-signin.html`

`http://localhost:8766/` is not enough: Meta accepts plain http localhost only in Development mode.
`https-sign-in.patch` changes `v2/factory/fblogin.py` to use the https page, which hands Facebook's answer to
port 8766 on the same computer. Apply it only after this page is online and the address above is saved.

**App Review.** Meta's Access Levels and App Review pages say an app used only by people with a role on it needs
Standard Access and no review. Its submission guide warns that a Live app can only request *approved* permissions,
even from people with a role. Those two disagree, so go Live only after the My Channels Facebook sign-in is done,
then test at once. If something breaks, switch back to Development.

**Test after going Live.** Refresh one Page token's `debug_token`, read one Reel's numbers, then open an existing
Reel and a new one in a private window that is not signed in to Facebook. Re-post any old Reel that stays hidden.
