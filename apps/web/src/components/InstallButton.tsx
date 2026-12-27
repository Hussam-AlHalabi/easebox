import { useEffect, useRef, useState } from 'react';

import { brand } from '../config/brand.ts';
import { isIos, isStandalone } from '../lib/device.ts';

/** The event Chromium browsers fire when the app can be installed. */
interface BeforeInstallPromptEvent extends Event {
  prompt: () => Promise<void>;
  userChoice: Promise<{ outcome: 'accepted' | 'dismissed' }>;
}

/**
 * Shows "Install" when the app can be added to the home screen.
 * Android and desktop browsers offer a native prompt. iOS has no prompt, so
 * the button opens short instructions instead.
 */
export function InstallButton() {
  const [installEvent, setInstallEvent] = useState<BeforeInstallPromptEvent | null>(null);
  const [installed, setInstalled] = useState(() => isStandalone());
  const dialog = useRef<HTMLDialogElement>(null);
  const showIosSteps = isIos() && !installed;

  useEffect(() => {
    const onPrompt = (event: Event) => {
      event.preventDefault(); // Keep the event so the button can trigger it later.
      setInstallEvent(event as BeforeInstallPromptEvent);
    };
    const onInstalled = () => {
      setInstalled(true);
      setInstallEvent(null);
    };
    window.addEventListener('beforeinstallprompt', onPrompt);
    window.addEventListener('appinstalled', onInstalled);
    return () => {
      window.removeEventListener('beforeinstallprompt', onPrompt);
      window.removeEventListener('appinstalled', onInstalled);
    };
  }, []);

  if (installed || (!installEvent && !showIosSteps)) {
    return null;
  }

  const install = async () => {
    if (installEvent) {
      await installEvent.prompt();
      await installEvent.userChoice;
      setInstallEvent(null);
    } else {
      dialog.current?.showModal();
    }
  };

  return (
    <>
      <button type="button" className="button button--small" onClick={() => void install()}>
        Install
      </button>
      <dialog ref={dialog} className="dialog" aria-labelledby="install-title">
        <h2 id="install-title">Add {brand.name} to your Home Screen</h2>
        <ol>
          <li>Open this page in Safari.</li>
          <li>Tap the Share button.</li>
          <li>Scroll down and tap &quot;Add to Home Screen&quot;.</li>
        </ol>
        <form method="dialog">
          <button type="submit" className="button button--primary">
            Got it
          </button>
        </form>
      </dialog>
    </>
  );
}
