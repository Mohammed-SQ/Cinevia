# Development guide

## Set up

Install JDK 21. For Android builds, also install Android SDK platform 37 and build tools 36.0.0 or
newer. Android Studio is optional; the Gradle wrapper is the standard entry point. Desktop builds
need JDK 21 but not the Android SDK.

The project builds without Telegram credentials. For local sign-in, keep any credentials in the
root `local.properties` file. It is git-ignored and must never be committed. See
[Building](BUILDING.md) for toolchain details and optional configuration.

## Project layout

- `core/` contains shared Kotlin models and rules.
- `ui/` contains the shared Compose screens for Android and desktop.
- `app/` is the Android app for phones and TVs.
- `desktop/` is the Compose Desktop app.
- `webapp/` contains the web player, and `site/` contains the website.

Read [Architecture](ARCHITECTURE.md) for module boundaries and data flow.

## Build and test

Run focused tests for the code you change, then run broader checks when appropriate:

```bash
./gradlew :core:jvmTest :ui:jvmTest
./gradlew :app:testDebugUnitTest
./gradlew :desktop:test
./gradlew assembleDebug
```

The JVM tests for `core` and `ui` do not require an Android device. The Android app's unit tests
run on the JVM too. See [Building](BUILDING.md) for desktop run commands and platform-specific
checks.

## Making changes

Keep changes focused, follow [Contributing](../CONTRIBUTING.md), and check
[`AGENTS.md`](../AGENTS.md) for repository-wide requirements. Consult the architecture guide
before changing shared code or module boundaries. Do not casually update dependency or toolchain
versions; their constraints are documented in [Building](BUILDING.md).
