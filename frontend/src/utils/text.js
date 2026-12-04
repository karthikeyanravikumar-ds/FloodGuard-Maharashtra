export function cleanText(str) {
  return String(str || '')
    .replace(/^[^\w\u0900-\u097F]+/, '')
    .trim();
}
