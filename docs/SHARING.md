# Share links straight from other apps

The video downloader can receive a link directly from another app's Share
menu, so nobody has to copy and paste.

## How it works

Any visit to this address starts the downloader on its own:

```
https://YOUR-SITE/tools/video-downloader?url=LINK
```

`text=` works too, and may contain a sentence with a link inside it (many apps
share "Check this out https://..."). The app finds the link, looks the video
up, and shows the quality choices. The address is cleaned afterwards so that a
reload does not start again.

## Android

Nothing to set up beyond installing the app:

1. Open the site in Chrome and tap **Install** (or "Add to Home screen" in the
   browser menu).
2. In Instagram, TikTok, YouTube, or any other app, tap **Share**.
3. Pick **Easebox**. The video is found automatically.

This uses the Web Share Target feature of installed web apps. It is declared
in `apps/web/vite.config.ts` under `share_target`. Android only shows the app
in the Share menu after it has been installed from an HTTPS address.

## iPhone and iPad

Apple does not let web apps appear in the Share menu. The built-in Shortcuts
app fills the gap. Each person sets it up once:

1. Open **Shortcuts** and tap **+** to create a shortcut.
2. Name it **Save with Easebox**.
3. Tap the info button, turn on **Show in Share Sheet**, and set it to receive
   **URLs** and **Text**.
4. Add the action **URL Encode** and give it the **Shortcut Input**.
5. Add the action **Open URLs** with this address, followed by the
   **URL Encoded Text** variable:
   `https://YOUR-SITE/tools/video-downloader?url=`
6. Done. In any app, tap **Share**, then **Save with Easebox**.

The shortcut opens the tool in Safari with the link filled in and the lookup
already running.

### Make it one tap for your visitors

As the site owner you can build the shortcut once and share it:

1. Build it on your own iPhone with the steps above, using your real address.
2. In Shortcuts, long-press it and choose **Share**, then **Copy iCloud Link**.
3. Paste that link into `iosShortcutUrl` in `apps/web/src/config/brand.ts` and
   rebuild.

The tool's help section then shows an "Add the ready-made shortcut" link
instead of the manual steps.

## Desktop

A bookmarklet does the same job in a desktop browser. Create a bookmark with
this as its address, then click it while watching a video:

```
javascript:location.href='https://YOUR-SITE/tools/video-downloader?url='+encodeURIComponent(location.href)
```
