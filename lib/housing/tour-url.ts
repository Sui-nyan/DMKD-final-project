/** Older recommendation transcripts contain the retired iStaging origin. */
export function liveTourUrl(url: string): string {
  return url.replace(/^https:\/\/tour\.istaging\.com\//i, "https://livetour.istaging.com/");
}
