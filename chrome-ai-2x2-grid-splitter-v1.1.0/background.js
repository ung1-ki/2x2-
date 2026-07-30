const MENU_ID = "split-grid-2x2";

chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.create({
    id: MENU_ID,
    title: "Split 2x2 grid image",
    contexts: ["image"]
  });
});

chrome.contextMenus.onClicked.addListener(async (info) => {
  if (info.menuItemId !== MENU_ID || !info.srcUrl) return;

  await chrome.storage.session.set({ pendingImageUrl: info.srcUrl });
  try {
    await chrome.action.openPopup();
  } catch (err) {
    // action.openPopup is supported in Chrome 114+ when called from user gesture.
    // Fallback: open popup through side panel-like behavior by opening options page.
    await chrome.tabs.create({
      url: chrome.runtime.getURL("popup.html"),
      active: true
    });
  }
});

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  if (msg?.type === "get-pending-image") {
    chrome.storage.session.get("pendingImageUrl").then((item) => {
      sendResponse({ url: item?.pendingImageUrl || "" });
    });
    return true;
  }
});
