# CYBER AI AUTO — Instagram Reels starter

This project creates an original, beginner-friendly defensive cybersecurity Reel, uploads the MP4 to Cloudflare R2, and publishes it through Meta's official Instagram Content Publishing API.

## Important
- Use only an Instagram **Professional** account (Creator or Business).
- This starter uses Meta's **Facebook Login** route, which requires the Instagram Professional account to be linked to a Facebook Page and requires the appropriate Meta app permissions.
- A parent/guardian should supervise account creation, developer setup, and any paid API/cloud account because the user may be under 18. Never paste passwords, OTPs, or access tokens into chat or source code.
- Only post original, licensed content. This starter uses defensive topics and does not teach unauthorized access or attacks.
- The AI model API, cloud usage, and any paid services may cost money. Set spending limits and review the provider's current terms/pricing first.
- GitHub scheduled jobs can be delayed. The schedule is not an exact-time guarantee.

## Setup overview
1. Create an Instagram Creator/Business profile and link it to a Facebook Page with adult/guardian assistance.
2. Create/configure a Meta developer app. Complete required permissions and access review as Meta requires. Obtain the Instagram Professional Account ID and a Page access token with content-publishing permission.
3. Create a Cloudflare R2 bucket and a public URL/custom domain for the bucket. Keep the bucket write credentials private.
4. Create a GitHub repository and upload this project.
5. In GitHub repository Settings → Secrets and variables → Actions, add the secrets listed below.
6. Run Actions → Cyber AI Reel Publisher → Run workflow once for testing. Check the generated Reel and Instagram account before enabling the schedule.

## GitHub Actions secrets
- `OPENAI_API_KEY`
- `OPENAI_MODEL` (a model available to the API account)
- `R2_ACCOUNT_ID`
- `R2_BUCKET`
- `R2_ACCESS_KEY_ID`
- `R2_SECRET_ACCESS_KEY`
- `R2_PUBLIC_BASE_URL` (public base URL, no trailing slash)
- `META_GRAPH_VERSION` (current supported version, e.g. `vXX.X`; check Meta's docs)
- `IG_USER_ID`
- `META_PAGE_ACCESS_TOKEN`

Never commit secrets to Git. Never send them in chat. Use GitHub's Actions secrets store.

## Schedule
The workflow is set for 09:00, 14:00 and 20:00 India time (UTC). GitHub Actions may delay scheduled runs. The workflow currently runs once per trigger; verify schedule values in `.github/workflows/publish.yml` after copying.

## Video format
The generated MP4 is vertical 1080×1920, H.264, 30 FPS, 12 seconds, and silent. Instagram's current API documentation should be checked for any updated media requirements before production.

## Limitations of this starter
- Topic rotation is from a curated defensive list, not a live Instagram scraping system.
- The initial renderer uses a branded text card and silent video. Add only original or properly licensed narration/music.
- Test with manual dispatch and inspect output before relying on automatic publishing.
- Add logging, retry limits, token renewal, duplicate-post protection, content fact-checking, and monitoring before scaling.
