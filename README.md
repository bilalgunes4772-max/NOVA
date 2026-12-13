# NOVA 2 — Independent Android client

This is a new Kotlin / Jetpack Compose project, not a Flow fork or import. The previous build is retained in the legacy-flow-1.1 branch and Git history.

## Real capabilities
- Native UI, local subscription list and public channel RSS updates, direct video URL entry.
- Google Identity Services read-only authorization, YouTube Data API search, subscriptions, playlists and liked videos.
- Official embedded YouTube player with external official YouTube fallback. No Premium bypass, cookie capture or Google password collection.
- Original YouTube recommendations and watch history are not available through the official API. The official YouTube home is available via a separate external link, not presented as native sync.

## Google setup
A Google Cloud project with YouTube Data API v3 enabled, OAuth consent configuration and an Android OAuth client registered for com.nova.nativevideo and the exact APK certificate SHA-1 is required. The APK artifact includes certificate fingerprints. For persistent signing, set Actions secrets NOVA_KEYSTORE_BASE64, NOVA_STORE_PASSWORD, NOVA_KEY_ALIAS and NOVA_KEY_PASSWORD. Do not commit a signing key. Debug-signed previews have changing fingerprints and should not be authorized with a primary account. OAuth can return an error until the registration is complete. No account access is claimed before testing.

## Build
GitHub Actions produces a release APK and certificate report. Real-device performance, account authorization and embedded playback require device validation.
