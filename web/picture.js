// Draws a view as fieldlab.viz.online describes it: lines, triangles, balls and discs with
// three.js, and texts as HTML over them (design D5, D6). Positions are in scene units; the frame is
// 8 of them high, as in Manim.
import katex from "./vendor/katex.js";
import {
  AmbientLight, BufferGeometry, CircleGeometry, Color, DirectionalLight, DoubleSide,
  Float32BufferAttribute, LineMaterial, LineSegments2, LineSegmentsGeometry, Matrix4, Mesh,
  MeshBasicMaterial, MeshLambertMaterial, NotEqualStencilFunc, OrthographicCamera,
  PerspectiveCamera, ReplaceStencilOp, Scene, SphereGeometry, Vector3, WebGLRenderer,
} from "./vendor/three.js";

const FRAME = 8; // scene units from the bottom to the top of the picture
const DISTANCE = 20; // of the camera from the scene's centre, as Manim's
const STROKE = 0.01; // scene units in one Manim stroke width
const EDGE = 0.3; // the title and legend from the picture's edges
const MARGIN = 0.25; // between the drawing, the title and the legend
const NOTCH = 0.9; // what one scroll step does to the visible size, as in view.window()
const ZOOM = [0.1, 40];
// No text is drawn smaller than this (pixels), so that it can be read on a phone.
const SMALLEST = { tick: 9, value: 9, axis: 11, name: 13, force: 13, point: 13, title: 14, legend: 11 };
const DEGREE = Math.PI / 180;

const clamp = (x, lo, hi) => Math.min(Math.max(x, lo), hi);
const overlap = (a, b, pad = 0) =>
  a.left < b.right + pad && b.left < a.right + pad && a.top < b.bottom + pad && b.top < a.bottom + pad;

// -- texts ----------------------------------------------------------------------------------------
function tex(source) {
  const span = document.createElement("span");
  katex.render(source, span, { throwOnError: false, strict: false });
  return span;
}

// Words and formulas in one line of text.
function rich(parts) {
  const span = document.createElement("span");
  for (const [kind, content] of parts) {
    if (kind === "math") {
      span.append(tex(content));
    } else {
      const words = document.createElement("span");
      words.lang = "sr";
      words.textContent = content;
      span.append(words);
    }
  }
  return span;
}

function legendElement(view) {
  const box = document.createElement("div");
  box.className = "legend";
  box.style.color = view.color;
  for (const row of view.legend.rows) {
    const swatch = document.createElement("i");
    swatch.style.opacity = row.opacity;
    if (row.kind === "point") {
      Object.assign(swatch.style, { width: "0.65em", height: "0.65em", borderRadius: "50%",
        background: row.colors[0], justifySelf: "center" });
    } else {
      const last = row.colors.length > 1 ? row.colors : [row.colors[0], row.colors[0]];
      Object.assign(swatch.style, { width: "2.2em", height: `${0.33 * row.width}em`,
        background: `linear-gradient(to right, ${last.join(",")})` });
    }
    const text = rich(row.parts);
    text.style.maxWidth = "17em";
    box.append(swatch, text);
  }
  box.style.gap = "0.45em 0.8em";
  return box;
}

// -- things ---------------------------------------------------------------------------------------
function lines(item) {
  const positions = [];
  const colors = [];
  item.paths.forEach((path, index) => {
    const color = item.colors && new Color(item.colors[index]);
    for (let i = 0; i + 5 < path.length; i += 3) {
      positions.push(...path.slice(i, i + 6));
      if (color) colors.push(color.r, color.g, color.b, color.r, color.g, color.b);
    }
  });
  const geometry = new LineSegmentsGeometry();
  geometry.setPositions(positions);
  if (colors.length) geometry.setColors(colors);
  const material = new LineMaterial({ color: colors.length ? "#ffffff" : item.color,
    vertexColors: colors.length > 0, linewidth: 1 });
  const mesh = new LineSegments2(geometry, material);
  mesh.userData.width = item.width;
  return mesh;
}

function triangles(item) {
  const geometry = new BufferGeometry();
  geometry.setAttribute("position", new Float32BufferAttribute(item.points, 3));
  const material = new MeshBasicMaterial({ side: DoubleSide });
  if (item.colors) {
    const colors = item.colors.flatMap((hex, i) => {
      const { r, g, b } = new Color(hex);
      const corner = [r, g, b, item.opacities[i]];
      return [...corner, ...corner, ...corner];
    });
    geometry.setAttribute("color", new Float32BufferAttribute(colors, 4));
    material.vertexColors = true;
    material.depthWrite = false;
  } else {
    material.color.set(item.color);
  }
  return new Mesh(geometry, material);
}

function round(item, flatPicture) {
  const disc = item.type === "disc";
  const geometry = disc ? new CircleGeometry(item.radius, 48) : new SphereGeometry(item.radius, 40, 24);
  const Material = disc || item.flat ? MeshBasicMaterial : MeshLambertMaterial;
  const mesh = new Mesh(geometry, new Material({ color: item.color }));
  if (disc && !flatPicture) mesh.material.side = DoubleSide;
  if (item.opacity < 1) mesh.material.depthWrite = false;
  mesh.position.set(...item.center);
  return mesh;
}

function build(view) {
  const scene = new Scene();
  scene.background = new Color(view.background);
  const flat = view.mode === "plane";
  const groups = new Map();
  for (const item of view.items) {
    const mesh = item.type === "lines" ? lines(item)
      : item.type === "triangles" ? triangles(item) : round(item, flat);
    const { material } = mesh;
    material.transparent = item.opacity < 1 || Boolean(item.opacities);
    material.opacity = item.opacity;
    material.depthTest = !flat;
    if (item.opacity < 1 && !item.opacities) {
      // Pieces of one line, and a line and its arrowheads, overlap. Painting each pixel once for
      // the whole group keeps a see-through line evenly see-through.
      const key = `${item.order} ${item.color} ${item.opacity}`;
      if (!groups.has(key)) groups.set(key, (groups.size % 255) + 1);
      Object.assign(material, { stencilWrite: true, stencilRef: groups.get(key),
        stencilFunc: NotEqualStencilFunc, stencilZPass: ReplaceStencilOp });
    }
    mesh.renderOrder = item.order;
    mesh.frustumCulled = false;
    mesh.userData.part = item.part;
    scene.add(mesh);
  }
  return scene;
}

// The points that must fit in the picture: in 3D the axes and bodies, as in the Manim scene.
function extent(view) {
  const points = [];
  for (const item of view.items) {
    if (view.mode === "3d" && item.part === "layers") continue;
    if (item.center) {
      for (const dx of [-1, 1]) {
        for (const dy of [-1, 1]) {
          points.push(new Vector3(item.center[0] + dx * item.radius,
            item.center[1] + dy * item.radius, item.center[2]));
        }
      }
      continue;
    }
    for (const path of item.paths ?? [item.points]) {
      for (let i = 0; i < path.length; i += 3) points.push(new Vector3(path[i], path[i + 1], path[i + 2]));
    }
  }
  return points;
}

// -- one picture ----------------------------------------------------------------------------------
class Picture {
  constructor(view) {
    this.view = view;
    this.flat = view.mode === "plane";
    this.shown = { ...view.shown };
    this.scene = build(view);
    this.extent = extent(view);
    this.camera = this.flat ? new OrthographicCamera(-1, 1, 1, -1, 0.1, 2 * DISTANCE)
      : new PerspectiveCamera((2 * Math.atan(FRAME / 2 / DISTANCE)) / DEGREE, 1, 0.5, 4 * DISTANCE);
    // the lamp is on the camera, up and to the left
    this.lamp = new DirectionalLight("#ffffff", 2.2);
    this.scene.add(new AmbientLight("#ffffff", 1.7), this.lamp, this.lamp.target);
    this.labels = view.labels.map((label) => {
      const element = document.createElement("div");
      element.className = `label ${label.role}`;
      element.append(tex(label.tex));
      const b = view.background;
      Object.assign(element.style, { color: label.color, opacity: label.opacity,
        textShadow: `-1px -1px ${b}, 1px -1px ${b}, -1px 1px ${b}, 1px 1px ${b}, 0 0 3px ${b}` });
      return { ...label, element, at: new Vector3(...label.at),
        from: label.from && new Vector3(...label.from) };
    });
    const kinds = { name: 0, force: 0, point: 0, axis: 1, value: 2, tick: 3 };
    // the order in which labels get their place: those that do not fit later are left out
    this.byImportance = [...this.labels].sort(
      (a, b) => kinds[a.role] - kinds[b.role] || (a.level ?? 0) - (b.level ?? 0));
    this.title = document.createElement("div");
    this.title.className = "title";
    this.title.style.color = view.color;
    this.title.append(rich(view.title.parts));
    this.legend = legendElement(view);
    this.home();
  }

  home() {
    [this.phi, this.theta] = this.flat ? [0, -90 * DEGREE] : this.view.camera.map((a) => a * DEGREE);
    this.moved = false; // until then the picture is fitted again when its size changes
  }

  dispose() {
    this.scene.traverse((thing) => {
      thing.geometry?.dispose();
      thing.material?.dispose();
    });
  }
}

// -- the place where pictures are shown -------------------------------------------------------------
export class Stage {
  // `box` holds the canvas and the texts; on a narrow screen the legend goes into `below`.
  constructor(box, below, onSwitch) {
    this.box = box;
    this.below = below;
    this.onSwitch = onSwitch;
    this.pictures = [];
    this.current = null;
    this.renderer = new WebGLRenderer({ antialias: true, stencil: true });
    this.canvas = this.renderer.domElement;
    this.canvas.hidden = true;
    box.prepend(this.canvas);
    this.listen();
    new ResizeObserver(() => this.draw()).observe(box);
    document.fonts?.addEventListener?.("loadingdone", () => this.draw()); // KaTeX's fonts
  }

  clear() {
    this.remove();
    for (const picture of this.pictures) picture.dispose();
    this.pictures = [];
    this.canvas.hidden = true;
    this.box.classList.remove("live");
  }

  add(view) {
    this.pictures.push(new Picture(view));
    this.select(this.pictures.length - 1);
  }

  remove() {
    if (!this.current) return;
    const { labels, title, legend } = this.current;
    for (const element of [...labels.map((l) => l.element), title, legend]) element.remove();
    this.current = null;
  }

  select(index) {
    this.remove();
    const picture = this.pictures[index];
    this.current = picture;
    this.box.append(...picture.labels.map((label) => label.element), picture.title);
    this.canvas.hidden = false;
    this.box.classList.add("live");
    this.box.style.background = picture.view.background;
    this.draw();
    this.onSwitch(picture.shown);
  }

  reset() {
    this.current?.home();
    this.draw();
  }

  toggle(part) {
    if (!this.current) return;
    this.current.shown[part] = !this.current.shown[part];
    this.draw();
    this.onSwitch(this.current.shown);
  }

  // For the tests: where the camera is and which texts can be seen.
  state() {
    const p = this.current;
    return p && { phi: p.phi, theta: p.theta, zoom: p.zoom, pan: [...p.pan], shown: { ...p.shown },
      mode: p.view.mode,
      labels: p.labels.filter((l) => l.element.style.visibility !== "hidden")
        .map((l) => ({ role: l.role, tex: l.tex, ...l.box })) };
  }

  // -- drawing --------------------------------------------------------------------------------------
  draw() {
    if (this.waiting) return;
    this.waiting = true;
    requestAnimationFrame(() => {
      this.waiting = false;
      if (this.current) this.drawNow();
    });
  }

  drawNow() {
    const picture = this.current;
    const { width, height } = this.box.getBoundingClientRect();
    if (!width || !height) return;
    Object.assign(this, { width, height, unit: height / FRAME });
    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    if (this.renderer.getPixelRatio() !== ratio) this.renderer.setPixelRatio(ratio);
    this.renderer.setSize(width, height);

    this.texts(picture);
    if (!picture.moved) this.fit(picture);
    this.place(picture);
    picture.scene.traverse((thing) => {
      const { part, width: stroke } = thing.userData;
      if (part === "axes") thing.visible = picture.shown.axes;
      if (stroke) {
        thing.material.linewidth = Math.max(stroke * STROKE * this.unit, 1);
        thing.material.resolution.set(width, height);
      }
    });
    this.renderer.render(picture.scene, picture.camera);
    this.putLabels(picture);
  }

  // Sizes of all texts, and the places of the title and the legend.
  texts(picture) {
    const { view, shown } = picture;
    const edge = EDGE * this.unit;
    const size = (em, role) => Math.max(em * this.unit, SMALLEST[role]);
    const narrow = this.width < 560;
    Object.assign(picture.title.style, { fontSize: `${size(view.title.size, "title")}px`,
      top: `${edge}px`, padding: `0 ${edge}px` });
    picture.title.hidden = !shown.title || !view.title.parts.length;
    const { legend } = picture;
    const home = narrow ? this.below : this.box;
    if (legend.parentNode !== home) home.append(legend);
    legend.hidden = !shown.legend || !view.legend.rows.length;
    Object.assign(legend.style, narrow
      ? { fontSize: "14px", right: "", bottom: "", background: view.background }
      : { fontSize: `${size(view.legend.size, "legend")}px`, right: `${edge}px`,
        bottom: `${edge}px`, background: "" });
    for (const label of picture.labels) {
      label.pixels = size(label.size, label.role);
      label.element.style.fontSize = `${label.pixels}px`;
    }
    // read every size after writing all of them, so the browser lays the page out once
    for (const label of picture.labels) {
      label.w = label.element.offsetWidth;
      label.h = label.element.offsetHeight;
    }
    const box = this.box.getBoundingClientRect();
    const inside = (element) => {
      const r = element.getBoundingClientRect();
      return { left: r.left - box.left, right: r.right - box.left, top: r.top - box.top,
        bottom: r.bottom - box.top };
    };
    this.titleBox = picture.title.hidden ? null : inside(picture.title.firstChild);
    this.legendBox = legend.hidden || narrow ? null : inside(legend);
  }

  // Put the camera where the picture's angles, zoom and pan say. Zoom and pan are done on the
  // finished projection, so the camera always turns around the middle of the scene.
  place(picture) {
    const { camera, phi, theta, zoom, pan } = picture;
    const aspect = this.width / this.height;
    if (picture.flat) {
      Object.assign(camera, { left: (-FRAME / 2) * aspect, right: (FRAME / 2) * aspect,
        top: FRAME / 2, bottom: -FRAME / 2 });
    } else {
      camera.aspect = aspect;
    }
    camera.updateProjectionMatrix();
    camera.projectionMatrix.premultiply(new Matrix4().set(
      zoom, 0, 0, pan[0] / (this.width / 2),
      0, zoom, 0, -pan[1] / (this.height / 2),
      0, 0, 1, 0,
      0, 0, 0, 1));
    camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
    // the turn Manim's camera makes: about z, then about the screen's horizontal axis
    const turn = new Matrix4().makeRotationX(-phi)
      .multiply(new Matrix4().makeRotationZ(-theta - Math.PI / 2)).invert();
    camera.quaternion.setFromRotationMatrix(turn);
    camera.position.set(0, 0, DISTANCE).applyMatrix4(turn);
    camera.updateMatrixWorld();
    picture.lamp.position.set(-8, 10, DISTANCE).applyMatrix4(turn);
  }

  // A scene point in pixels from the top left corner of the picture.
  pixel(point, camera) {
    const p = point.clone().project(camera);
    return [((p.x + 1) / 2) * this.width, ((1 - p.y) / 2) * this.height];
  }

  // Zoom and pan so that the drawing is clear of the edges, the title and the legend. It is made
  // smaller when it has to be, never larger (design D6 of sizes-and-opacity).
  fit(picture) {
    Object.assign(picture, { zoom: 1, pan: [0, 0] });
    this.place(picture);
    const center = [this.width / 2, this.height / 2];
    const points = picture.extent.map((p) => this.pixel(p, picture.camera))
      .map(([x, y]) => [x - center[0], y - center[1]]);
    const labels = picture.labels.map((label) => {
      const [x, y] = this.pixel(label.at, picture.camera);
      return { x: x - center[0], y: y - center[1], w: label.w / 2, h: label.h / 2 };
    });
    const still = { left: Infinity, right: -Infinity, top: Infinity, bottom: -Infinity };
    for (const [x, y] of points) {
      still.left = Math.min(still.left, x);
      still.right = Math.max(still.right, x);
      still.top = Math.min(still.top, y);
      still.bottom = Math.max(still.bottom, y);
    }
    const box = (zoom, [dx, dy]) => {
      const b = { left: still.left * zoom, right: still.right * zoom, top: still.top * zoom,
        bottom: still.bottom * zoom };
      for (const { x, y, w, h } of labels) {
        b.left = Math.min(b.left, x * zoom - w);
        b.right = Math.max(b.right, x * zoom + w);
        b.top = Math.min(b.top, y * zoom - h);
        b.bottom = Math.max(b.bottom, y * zoom + h);
      }
      return { left: b.left + dx + center[0], right: b.right + dx + center[0],
        top: b.top + dy + center[1], bottom: b.bottom + dy + center[1] };
    };
    const margin = MARGIN * this.unit;
    const room = { left: margin, right: this.width - margin, bottom: this.height - margin,
      top: this.titleBox ? this.titleBox.bottom + margin : margin };
    const into = (target) => {
      for (let step = 0; step < 20; step += 1) { // texts do not shrink, so one step is not enough
        const b = box(picture.zoom, [0, 0]);
        const k = Math.min(1, (target.right - target.left) / (b.right - b.left),
          (target.bottom - target.top) / (b.bottom - b.top));
        if (k > 0.999 || picture.zoom < 0.2) break;
        picture.zoom *= k;
      }
      const b = box(picture.zoom, [0, 0]);
      picture.pan = [
        b.left < target.left ? target.left - b.left : Math.min(0, target.right - b.right),
        b.top < target.top ? target.top - b.top : Math.min(0, target.bottom - b.bottom)];
    };
    into(room);
    if (this.legendBox && overlap(box(picture.zoom, picture.pan), this.legendBox, margin)) {
      const before = { zoom: picture.zoom, pan: picture.pan };
      into({ ...room, right: this.legendBox.left - margin });
      const beside = picture.zoom;
      const pan = picture.pan;
      // above the legend instead of beside it, if the drawing stays larger there
      Object.assign(picture, before);
      into({ ...room, bottom: this.legendBox.top - margin });
      if (picture.zoom < beside) Object.assign(picture, { zoom: beside, pan });
    }
  }

  putLabels(picture) {
    const { camera, shown, view } = picture;
    const taken = [this.titleBox, this.legendBox].filter(Boolean);
    const kept = [];
    const boxAt = (label, [x, y]) => ({ left: x - label.w / 2, right: x + label.w / 2,
      top: y - label.h / 2, bottom: y + label.h / 2 });
    for (const label of picture.byImportance) {
      let on = label.part === "axes" ? shown.axes : label.part === "names" ? shown.names : true;
      let at = this.pixel(label.at, camera);
      if (label.places) at = this.besideArrows(label, camera, boxAt);
      if (label.from) {
        const from = this.pixel(label.from, camera);
        const away = [at[0] - from[0], at[1] - from[1]];
        const length = Math.hypot(...away) || 1;
        // a smaller drawing keeps its names as far from their bodies as before
        let reach = label.role === "force" ? length : length * Math.max(1, 1 / picture.zoom);
        // and text larger than Manim's medium size moves out by as much as it grew
        const growth = label.pixels / ((label.size / view.textScale) * this.unit);
        if (growth > 1) reach += ((1 - 1 / growth) * Math.hypot(label.w, label.h)) / 2;
        at = [from[0] + (away[0] / length) * reach, from[1] + (away[1] / length) * reach];
      }
      label.box = boxAt(label, at);
      if (on && (label.role === "value" || label.role === "tick")) {
        on = !kept.some((box) => overlap(box, label.box, 2)) && !taken.some((box) => overlap(box, label.box));
      }
      if (on) kept.push(label.box);
      label.element.style.visibility = on ? "visible" : "hidden";
      label.element.style.transform =
        `translate(${label.box.left.toFixed(1)}px, ${label.box.top.toFixed(1)}px)`;
    }
  }

  // The first place around a marked point where its label does not cover an arrow from it.
  besideArrows(label, camera, boxAt) {
    const places = label.places.map((place) => this.pixel(new Vector3(...place), camera));
    const covered = (place) => label.arrows.some((ends) => {
      const [a, b] = ends.map((end) => this.pixel(new Vector3(...end), camera));
      const box = boxAt(label, place);
      for (let t = 0; t <= 1; t += 1 / 32) {
        const x = a[0] + (b[0] - a[0]) * t;
        const y = a[1] + (b[1] - a[1]) * t;
        if (overlap(box, { left: x, right: x, top: y, bottom: y }, 2)) return true;
      }
      return false;
    });
    return places.find((place) => !covered(place)) ?? places[0];
  }

  // -- mouse, fingers and keys ------------------------------------------------------------------------
  listen() {
    const pointers = new Map();
    const at = (event) => {
      const box = this.box.getBoundingClientRect();
      return [event.clientX - box.left, event.clientY - box.top];
    };
    this.box.addEventListener("pointerdown", (event) => {
      if (!this.current) return;
      event.preventDefault();
      this.box.focus({ preventScroll: true });
      this.box.setPointerCapture(event.pointerId);
      pointers.set(event.pointerId, at(event));
    });
    this.box.addEventListener("pointermove", (event) => {
      const before = pointers.get(event.pointerId);
      if (!before || !this.current) return;
      const now = at(event);
      const [dx, dy] = [now[0] - before[0], now[1] - before[1]];
      if (pointers.size === 1) {
        // the left button (or one finger) turns a 3D picture; everything else moves it
        if (event.buttons === 1 && !this.current.flat) this.turn(dx, dy);
        else this.move(dx, dy);
      } else if (pointers.size === 2) {
        const [other] = [...pointers].filter(([id]) => id !== event.pointerId).map(([, p]) => p);
        const gap = (p) => Math.hypot(p[0] - other[0], p[1] - other[1]);
        this.move(dx / 2, dy / 2);
        if (gap(before) > 0) {
          this.zoom(gap(now) / gap(before), [(now[0] + other[0]) / 2, (now[1] + other[1]) / 2]);
        }
      }
      pointers.set(event.pointerId, now);
    });
    for (const name of ["pointerup", "pointercancel"]) {
      this.box.addEventListener(name, (event) => pointers.delete(event.pointerId));
    }
    this.box.addEventListener("contextmenu", (event) => this.current && event.preventDefault());
    this.box.addEventListener("wheel", (event) => {
      if (!this.current) return;
      event.preventDefault();
      const pixels = event.deltaY * [1, 33, this.height][event.deltaMode];
      const notches = clamp(pixels / 100, -3, 3); // a touchpad sends many small steps
      // a cross-section zooms about the mouse, a 3D scene about the middle, as in view.window()
      this.zoom(NOTCH ** notches, this.current.flat ? at(event) : [this.width / 2, this.height / 2]);
    }, { passive: false });
    this.box.addEventListener("keydown", (event) => {
      if (event.ctrlKey || event.metaKey || event.altKey) return;
      const part = { a: "axes", l: "legend", n: "names", t: "title" }[event.key.toLowerCase()];
      if (part) this.toggle(part);
      else if (event.key.toLowerCase() === "r") this.reset();
    });
  }

  turn(dx, dy) {
    const p = this.current;
    p.moved = true;
    p.theta -= (dx / this.height) * Math.PI;
    p.phi = clamp(p.phi - (dy / this.height) * Math.PI, 0, Math.PI);
    this.draw();
  }

  move(dx, dy) {
    const p = this.current;
    p.moved = true;
    p.pan = [p.pan[0] + dx, p.pan[1] + dy];
    this.draw();
  }

  zoom(factor, [x, y]) {
    const p = this.current;
    p.moved = true;
    const zoom = clamp(p.zoom * factor, ...ZOOM);
    const [mx, my] = [x - this.width / 2, y - this.height / 2];
    p.pan = [mx - ((mx - p.pan[0]) * zoom) / p.zoom, my - ((my - p.pan[1]) * zoom) / p.zoom];
    p.zoom = zoom;
    this.draw();
  }
}
