// Keywords to hide from the word cloud (display only — the JSON data keeps every term).
// One quoted term per line, case-insensitive; matched against the keyword's display name.
// Often we get terms that come from secondary papers, or, when OpenAlex mistakenly assigns terms
// to a paper because it is "proximate" or has an alternate meaning.
window.EXCLUDE_KEYWORDS = [
  "zebrafish",
  "rats",
  "bird song",
  "pigs",
];
