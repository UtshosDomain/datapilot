// Re-export the official plotly.js type declarations for the pre-bundled
// distribution package, which ships no types of its own.
declare module 'plotly.js-dist-min' {
  export * from 'plotly.js';
}
