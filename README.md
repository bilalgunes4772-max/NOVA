# NOVA / VIDEO CULTURE

Native Android video client based on pinned Flow (GPL-3.0): https://github.com/Flow-Tube/Flow/tree/1bc8e05f349f2a1cc73049a225e05d8835fd15b5 . Original license and credits retained. This is a modified fork, not a from-scratch implementation.

## Build

[GitHub Actions](https://github.com/bilalgunes4772-max/NOVA/actions) → NOVA Android Release. The NOVA-Android-APK artifact contains APKs and signing-certificate.txt. Corresponding modified GPL source is in NOVA-GPL-source.

## 1.1

- 17 NOVA launcher palette variants, original prism mark, home/splash/notification badges, refreshed home cards and navigation.
- Google account screen accessible from Home. Official Google Identity Services, youtube.readonly only. No password or browser cookie capture.
- Live subscriptions, playlists and liked video lists; optional additive import of subscriptions into active NOVA profile. No writes to YouTube. Imported subscriptions can be removed in the account screen.
- No official personalized YouTube Home or history synchronization. Local recommendations remain independent.

## Enable real Google authorization

The default debug-signed APK is a UI preview with account authorization disabled. Do not authorize a primary Google account with an ephemeral signing certificate.

1. Generate and securely retain a private Android release keystore; never commit it. Add repository Actions secrets NOVA_KEYSTORE_BASE64, NOVA_STORE_PASSWORD, NOVA_KEY_ALIAS, NOVA_KEY_PASSWORD.
2. Build and obtain the SHA-1 from signing-certificate.txt.
3. In your Google Cloud project, enable YouTube Data API v3, configure the OAuth consent screen (add your own Google account as test user if needed), and create an Android OAuth client for com.nova.video with the exact release certificate SHA-1. See https://developer.android.com/identity/authorization and https://developers.google.com/youtube/data/guides/authentication .
4. Set repository Actions variable NOVA_GOOGLE_READY to true only after the above configuration is complete, then run a new build.
5. Install the release-signed APK and use HESAP on Home. If the prior test build has a different signature, uninstall it first only after backing up local data.

Not end-to-end tested with a Google account. Google authorization needs registered signing and API configuration. Third-party playback and local recommendation engine remain inherited from Flow. This app is not official YouTube or a Premium subscription.
