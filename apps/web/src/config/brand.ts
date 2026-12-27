interface Brand {
  name: string;
  tagline: string;
  description: string;
  themeColor: string;
  backgroundColor: string;
  /** Public source code. Shown in the footer. Leave empty to hide the link. */
  repositoryUrl: string;
  /** Where copyright and abuse reports go. Leave empty to point people to the repository. */
  contactEmail: string;
  /**
   * Optional iCloud link to a ready-made iPhone Shortcut that sends a shared
   * link to the video downloader. When empty, the app shows the manual steps.
   */
  iosShortcutUrl: string;
}

/**
 * Everything that names the product lives here.
 *
 * To rebrand, change this file and re-run `npm run icons` if the colors
 * change. The page title, the install manifest, and every screen read from it.
 */
export const brand: Brand = {
  name: 'Easebox',
  tagline: 'Everyday tools. No ads.',
  description:
    'Free everyday tools with no ads, no sign-up, and no tracking. Save videos, make passwords, create QR codes, and more.',
  themeColor: '#FFD23F',
  backgroundColor: '#F5F6F8',
  repositoryUrl: 'https://github.com/Hussam-AlHalabi/easebox',
  contactEmail: '',
  iosShortcutUrl: '',
};
