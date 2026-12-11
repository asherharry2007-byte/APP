// MV3 Background Service Worker — proxies local API calls from HTTPS content scripts
// to http://127.0.0.1:8000 without Mixed Content, CORS, or Private Network Access blocks.

chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  if (!message || message.type !== "API_FETCH") {
    return false;
  }

  (async () => {
    try {
      const res = await fetch(message.url, message.options || {});
      const text = await res.text();
      sendResponse({
        ok: res.ok,
        status: res.status,
        body: text,
      });
    } catch (err) {
      sendResponse({
        ok: false,
        status: 0,
        error: err instanceof Error ? err.message : String(err),
      });
    }
  })();

  return true; // keep message channel open for async sendResponse
});
