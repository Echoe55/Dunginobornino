# Electron, NW.js and HTML5

- The code is JavaScript. Electron: `npx @electron/asar extract resources/app.asar <folder>`. NW.js: `package.nw` is a zip.
- It is usually minified. Run it through a formatter; strings, object keys and API paths survive.
- Start Electron with `--remote-debugging-port=9222` and open `chrome://inspect`: a full debugger, with network and console. Many builds leave it on.
- The client may embed a shared rules library that the server also used. If it does, use it from the player's install rather than rewriting it.
- Wrapped games may be Unity WebGL or similar inside. If so, see that engine's notes too.
