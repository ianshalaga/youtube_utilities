const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const browserScriptPath = path.resolve(
  __dirname,
  "../../../../../interfaces/web/static/file_browser/js/browser.js",
);
const pathBadgesScriptPath = path.resolve(
  __dirname,
  "../../../../../interfaces/web/static/shared/js/path_badges.js",
);
const browserScript = fs.readFileSync(browserScriptPath, "utf8");
const pathBadgesScript = fs.readFileSync(pathBadgesScriptPath, "utf8");

class FakeElement {
  constructor(textContent = "") {
    this._textContent = textContent;
    this.children = [];
    this.dataset = {};
    this.listeners = new Map();
    this.attributes = {};
    this.style = {};
    this.disabled = false;
    this.className = "";
    this.value = "";
  }

  get textContent() {
    return (
      this._textContent +
      this.children.map((child) => child.textContent).join("")
    );
  }

  set textContent(value) {
    this._textContent = String(value);
    this.children = [];
  }

  addEventListener(name, callback) {
    this.listeners.set(name, callback);
  }

  append(...children) {
    this.children.push(...children);
  }

  appendChild(child) {
    this.children.push(child);
  }

  replaceChildren(...children) {
    this.children = children;
  }

  setAttribute(name, value) {
    this.attributes[name] = value;
  }

  click() {
    this.listeners.get("click")?.();
  }
}

function createHarness() {
  const elements = new Map(
    [
      "file-browser-drives",
      "file-browser-refresh",
      "file-browser-path",
      "file-browser-selected-path",
      "file-browser-status",
      "file-browser-entries",
      "file-browser-confirm",
    ].map((id) => [id, new FakeElement()]),
  );
  const csrf = new FakeElement("csrf-token");
  const requestedUrls = [];
  const dispatchedEvents = [];
  const windowListeners = new Map();
  let onReady;
  const document = {
    addEventListener(name, callback) {
      onReady = callback;
    },
    getElementById(id) {
      return elements.get(id) || null;
    },
    querySelector() {
      return csrf;
    },
    createElement() {
      return new FakeElement();
    },
    createTextNode(text) {
      return new FakeElement(text);
    },
  };
  const window = {
    PathBadges: null,
    addEventListener(name, callback) {
      windowListeners.set(name, callback);
    },
    dispatchEvent(event) {
      dispatchedEvents.push(event);
      windowListeners.get(event.type)?.(event);
    },
  };
  const entries = [
    {
      name: "Album",
      path: "C:\\Media\\Album",
      type: "directory",
    },
    { name: "track.mp3", path: "C:\\Media\\track.mp3", type: "file" },
    { name: "clip.mkv", path: "C:\\Media\\clip.mkv", type: "file" },
    { name: "cover.jpg", path: "C:\\Media\\cover.jpg", type: "file" },
    { name: "notes.txt", path: "C:\\Media\\notes.txt", type: "file" },
  ];
  const fetch = async (url, options = {}) => {
    requestedUrls.push({ url, options });
    const parsedUrl = new URL(url, "http://localhost");
    const action = parsedUrl.searchParams.get("action");
    let responseData;

    if (action === "default") {
      responseData = { path: "C:\\Media", entries };
    } else if (action === "drives") {
      responseData = {
        entries: [
          { name: "Windows (C:)", path: "C:\\", type: "drive" },
        ],
      };
    } else if (action === "list") {
      const selectedPath = parsedUrl.searchParams.get("path");
      responseData = {
        path: selectedPath,
        entries: selectedPath.endsWith("Album") ? [] : entries,
      };
    } else {
      const body = new URLSearchParams(options.body);
      responseData = {
        selection: {
          name: "Album",
          path: body.get("path"),
          type: body.get("type"),
        },
      };
    }

    return {
      ok: true,
      async json() {
        return responseData;
      },
    };
  };
  const context = {
    document,
    window,
    fetch,
    URLSearchParams,
    Event: class {
      constructor(type) {
        this.type = type;
      }
    },
    CustomEvent: class {
      constructor(type, options) {
        this.type = type;
        this.detail = options.detail;
      }
    },
  };

  vm.runInNewContext(pathBadgesScript, context);
  vm.runInNewContext(browserScript, context);
  onReady();

  return { elements, requestedUrls, dispatchedEvents, window };
}

async function flushPromises() {
  for (let index = 0; index < 8; index += 1) {
    await Promise.resolve();
  }
}

function findEntryButton(list, name) {
  return list.children
    .flatMap((item) => item.children)
    .find((button) => button.textContent.includes(name));
}

test("clicking an entry selects it; the folder icon opens directories", async () => {
  const harness = createHarness();
  harness.window.dispatchEvent({
    type: "file-browser-open",
    detail: { target: "audios" },
  });
  await flushPromises();

  const list = harness.elements.get("file-browser-entries");
  const parentButton = list.children[0].children[0];
  const directoryItem = list.children.find((item) =>
    item.children.some((button) => button.textContent.includes("Album")),
  );
  const openButton = directoryItem.children[0];
  const selectDirectoryButton = directoryItem.children[1];
  const requestCount = harness.requestedUrls.length;

  assert.match(parentButton.textContent, /^⬆️/);
  assert.equal(openButton.textContent, "📂");
  assert.equal(selectDirectoryButton.textContent, "Album");
  selectDirectoryButton.click();
  assert.equal(harness.requestedUrls.length, requestCount);
  assert.equal(harness.elements.get("file-browser-confirm").disabled, false);
  assert.deepEqual(
    harness.elements
      .get("file-browser-selected-path")
      .children.filter((child) => child.className === "path-segment")
      .map((badge) => badge.textContent),
    ["Album"],
  );

  openButton.click();
  await flushPromises();

  assert.ok(
    harness.requestedUrls.at(-1).url.includes("action=list"),
  );
  assert.equal(harness.elements.get("file-browser-confirm").disabled, true);
  assert.equal(
    harness.elements.get("file-browser-selected-path").children.length,
    0,
  );
  assert.equal(
    harness.elements.get("file-browser-path").children.at(-1).textContent,
    "Album",
  );
});

test("file names use audio, video, image, and generic icons", async () => {
  const harness = createHarness();
  harness.window.dispatchEvent({
    type: "file-browser-open",
    detail: { target: "video" },
  });
  await flushPromises();

  const list = harness.elements.get("file-browser-entries");
  assert.match(findEntryButton(list, "track.mp3").textContent, /^🎵/);
  assert.match(findEntryButton(list, "clip.mkv").textContent, /^🎬/);
  assert.match(findEntryButton(list, "cover.jpg").textContent, /^🖼️/);
  assert.match(findEntryButton(list, "notes.txt").textContent, /^📄/);
});

test("clicking a current-path badge navigates to that ancestor", async () => {
  const harness = createHarness();
  harness.window.dispatchEvent({
    type: "file-browser-open",
    detail: { target: "audios" },
  });
  await flushPromises();

  const pathBadges = harness.elements
    .get("file-browser-path")
    .children.filter((child) => child.className.includes("path-segment"));
  pathBadges[0].click();
  await flushPromises();

  const lastRequest = new URL(
    harness.requestedUrls.at(-1).url,
    "http://localhost",
  );
  assert.equal(lastRequest.searchParams.get("action"), "list");
  assert.equal(lastRequest.searchParams.get("path"), "C:/");
});
