/** True on iPhone and iPad, including iPads that report themselves as a Mac. */
export function isIos(): boolean {
  const { userAgent, maxTouchPoints } = window.navigator;
  return /iPad|iPhone|iPod/.test(userAgent) || (userAgent.includes('Mac') && maxTouchPoints > 1);
}

/** True when the app runs from the home screen instead of a browser tab. */
export function isStandalone(): boolean {
  const iosStandalone = (window.navigator as Navigator & { standalone?: boolean }).standalone;
  return iosStandalone === true || window.matchMedia('(display-mode: standalone)').matches;
}
