# One Google sign-in per channel (23 Dec 2026)

**Why sign-ins kept ending.** Every channel signs in through one Google app, "ChatClipIt Poster", whose publishing
status is Testing. Google ends every sign-in to a Testing app after 7 days
([Google's rule](https://developers.google.com/identity/protocols/oauth2#expiration)). No code can change that. The fix is
to publish the app once, then sign each channel in one last time, because a sign-in made during Testing keeps its end date.

**Why not Google's new Personal mode?** It has no 7-day limit, but it only works for the one Google account that made the
app, so four channels would need four projects. YouTube's
[developer policies](https://developers.google.com/youtube/terms/developer-policies) allow exactly one project per tool.

**Getting "Publish app" to light up.** It stays grey until the Branding page has a home page, privacy policy, terms link and
authorized domain. Another user [reported](https://discuss.google.dev/t/publish-app-disabled-for-a-personal-use-desktop-oauth-app-which-branding-fields-are-missing/406396)
that filling these in enabled it. `docs/index.html`, `docs/privacy.html` and `docs/terms.html` are those pages, for GitHub Pages:

| Branding field | Value |
|---|---|
| Home page | https://selva461.github.io/Clipper-army/ |
| Privacy policy | https://selva461.github.io/Clipper-army/privacy.html |
| Terms of service | https://selva461.github.io/Clipper-army/terms.html |
| Authorized domain | selva461.github.io |

No logo: a logo would start a brand review. Apps for under 100 people
[don't need verification](https://support.google.com/cloud/answer/13464323); the sign-in page shows an "unverified app" warning once.

**What the code changes** (`one-sign-in.patch`, against the laptop files of 23 Dec 09:25 IST):

- `factory/signin.py`: one Google page for YouTube, Analytics and Drive, instead of two. It saves nothing if a box is left
  unticked or the wrong channel is picked, so a bad try never breaks a working sign-in.
- `youtube.py`, `stages.health`: Google's own answer says when a sign-in ends (`refresh_token_expires_in`). The health row
  `yt:<channel>:signin` turns red 2 days before, and says "no end date" once the app is published. That line is the proof
  that the fix worked.
- `dashboard`: one sign-in button per channel, and the reason is shown when a sign-in fails.

Install: back up, `git apply --check` then `git apply` from the laptop repo root (add `--reject` if the files moved on), run `tests/test_factory.py`.
