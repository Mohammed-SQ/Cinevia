# CINEVIA project overview

CINEVIA is a modified version of TMPlayer, a free, open-source, unofficial player for videos
already in a person's Telegram chats and channels. It focuses on episode streaming and remote
navigation on Samsung Smart TVs, while retaining playback that can start before a video finishes
downloading.

## Platforms

- Android TV and phones share the Android app.
- Desktop builds support Windows, macOS, and Linux.
- iPhone and iPad use a native app with a shared Kotlin framework.
- A separate browser app supports TV-oriented interfaces, with TV packages for Samsung Tizen and
  LG webOS.
- The project website is built with Astro.

## Code layout

- `core/` contains shared Kotlin logic, including Telegram and streaming components.
- `ui/` contains shared Compose UI.
- `app/` is the Android app, and `desktop/` is the desktop app.
- `ios/` and `iosApp/` contain the iOS Kotlin framework and native app.
- `webapp/` contains the browser app, and `site/` contains the project website.
- `workers/` contains supporting Cloudflare Workers.

The native player uses Telegram's TDLib and Media3. The project is licensed under GPL-3.0-or-later.
