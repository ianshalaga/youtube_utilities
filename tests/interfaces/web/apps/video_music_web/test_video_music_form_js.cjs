const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const scriptPath = path.resolve(
  __dirname,
  "../../../../../interfaces/web/static/video_music_web/js/video_music_form.js",
);
const script = fs.readFileSync(scriptPath, "utf8");
const pathBadgesScriptPath = path.resolve(
  __dirname,
  "../../../../../interfaces/web/static/shared/js/path_badges.js",
);
const pathBadgesScript = fs.readFileSync(pathBadgesScriptPath, "utf8");

class FakeElement {
  constructor(value = "") {
    this.value = value;
    this.dataset = {};
    this.children = [];
    this.listeners = new Map();
    this.style = {};
    this.className = "";
    this.textContent = "";
  }

  addEventListener(name, callback) {
    this.listeners.set(name, callback);
  }

  append(child) {
    this.children.push(child);
  }

  replaceChildren(...children) {
    this.children = children;
  }

  setAttribute() {}

  dispatchEvent(event) {
    this.dispatchedEvents ??= [];
    this.dispatchedEvents.push(event.type);
  }

  stepUp() {
    this.value = String(Number(this.value || 0) + 1);
  }

  stepDown() {
    this.value = String(Math.max(Number(this.min || 0), Number(this.value || 0) - 1));
  }
}

function initializeForm() {
  const elements = new Map([
    ["id_audios_dir", new FakeElement("C:\\Music\\Album")],
    ["path-preview-audios_dir", new FakeElement()],
    ["id_video_path", new FakeElement("D:\\Video\\base.mkv")],
    ["path-preview-video_path", new FakeElement()],
    ["id_max_items_per_dir", new FakeElement("15")],
  ]);
  elements.get("id_max_items_per_dir").min = "1";
  const buttons = [
    new FakeElement(),
    new FakeElement(),
  ];
  buttons[0].dataset = {
    numberStep: "up",
    numberField: "id_max_items_per_dir",
  };
  buttons[1].dataset = {
    numberStep: "down",
    numberField: "id_max_items_per_dir",
  };
  let onReady;
  const document = {
    addEventListener(name, callback) {
      onReady = callback;
    },
    getElementById(id) {
      return elements.get(id) || null;
    },
    querySelectorAll() {
      return buttons;
    },
    createElement() {
      return new FakeElement();
    },
  };

  const context = {
    document,
    Event: class {
      constructor(type) {
        this.type = type;
      }
    },
    Math,
    window: {},
  };
  vm.runInNewContext(pathBadgesScript, context);
  vm.runInNewContext(script, context);
  onReady();

  return { elements, buttons };
}

function badges(preview) {
  return preview.children.filter((child) => child.className === "path-segment");
}

test("renders matching, wrapping path segments and updates edited routes", () => {
  const { elements } = initializeForm();
  const audioPreview = elements.get("path-preview-audios_dir");
  const videoPreview = elements.get("path-preview-video_path");
  const audioBadges = badges(audioPreview);
  const videoBadges = badges(videoPreview);

  assert.deepEqual(audioBadges.map((badge) => badge.textContent), [
    "C:", "Music", "Album",
  ]);
  assert.deepEqual(videoBadges.map((badge) => badge.textContent), [
    "D:", "Video", "base.mkv",
  ]);
  assert.deepEqual(
    audioBadges.map((badge) => badge.style.backgroundColor),
    videoBadges.map((badge) => badge.style.backgroundColor),
  );
  assert.equal(audioPreview.children[1].textContent, "›");

  const audioField = elements.get("id_audios_dir");
  audioField.value = "E:/New/Folder";
  audioField.listeners.get("input")();
  assert.deepEqual(
    badges(audioPreview).map((badge) => badge.textContent),
    ["E:", "New", "Folder"],
  );
});

test("custom number controls increment and decrement without a maximum", () => {
  const { elements, buttons } = initializeForm();
  const field = elements.get("id_max_items_per_dir");

  buttons[0].listeners.get("click")();
  assert.equal(field.value, "16");
  buttons[1].listeners.get("click")();
  assert.equal(field.value, "15");
  assert.deepEqual(field.dispatchedEvents, ["input", "change", "input", "change"]);
});
