// Names, dots and lines over the map, redrawn on every frame while zooming and panning.
import { MAX_VISIBLE_LABELS, STRONGEST_LIGHTNESS, WEAKEST_LIGHTNESS } from "./settings.js";
import { page, state, viewport } from "./state.js";
import { showSharedProjects } from "./panel.js";
import { selectPerson } from "./selection.js";

const SVG_NAMESPACE = "http://www.w3.org/2000/svg";
let placedLabelBoxes = [];      // screen boxes of the names drawn this frame, so names never overlap

function svgElement(tag, attributes, text) {
  const element = document.createElementNS(SVG_NAMESPACE, tag);
  for (const [name, value] of Object.entries(attributes)) element.setAttribute(name, value);
  if (text) element.textContent = text;
  page.overlay.append(element);
  return element;
}

function toScreen(px, py) {
  return viewport().imageToViewerElementCoordinates(new OpenSeadragon.Point(px, py));
}

function strengthColour(together) {
  // log scale: most pairs share 1–2 projects, so a linear scale would make nearly every line the same
  const mostTogether = state.selected.mostTogether;
  const strength = mostTogether > 1 ? Math.log(together) / Math.log(mostTogether) : 1;
  return `hsl(0, 85%, ${WEAKEST_LIGHTNESS - (WEAKEST_LIGHTNESS - STRONGEST_LIGHTNESS) * strength}%)`;
}

function addLabel(x, y, text, attributes = {}, onClick = null) {
  // draw a name unless it would overlap one already drawn this frame
  const label = svgElement("text", { x, y, ...attributes }, text);
  const box = label.getBBox();
  const overlaps = placedLabelBoxes.some(placed =>
    box.x < placed.x + placed.width && placed.x < box.x + box.width &&
    box.y < placed.y + placed.height && placed.y < box.y + box.height);
  if (overlaps) {
    label.remove();
    return false;
  }
  placedLabelBoxes.push(box);
  if (onClick) {
    label.classList.add("clickable");
    label.addEventListener("click", onClick);
  }
  return true;
}

function drawTopLabels() {
  const people = state.people;
  const visibleArea = viewport().viewportToImageRectangle(viewport().getBounds());
  let labelCount = 0;
  for (let personIndex = 0; personIndex < people.name.length && labelCount < MAX_VISIBLE_LABELS; personIndex++) {
    const px = people.px[personIndex], py = people.py[personIndex];
    if (px < visibleArea.x || py < visibleArea.y ||
        px > visibleArea.x + visibleArea.width || py > visibleArea.y + visibleArea.height) continue;
    const point = toScreen(px, py);
    if (!addLabel(point.x + 8, point.y + 4, people.name[personIndex], {}, () => selectPerson(personIndex))) continue;
    svgElement("circle", { cx: point.x, cy: point.y, r: 3.5, class: "person" });
    labelCount++;
  }
}

function drawCollaborations() {
  const selected = state.selected;
  const collaborators = selected.collaborators;
  const from = toScreen(selected.px, selected.py);
  const points = collaborators.map(collaborator => toScreen(collaborator.px, collaborator.py));

  for (let index = collaborators.length - 1; index >= 0; index--) {    // weakest first, strongest on top
    const line = svgElement("line", {
      x1: from.x, y1: from.y, x2: points[index].x, y2: points[index].y,
      stroke: strengthColour(collaborators[index].together),
      "stroke-width": 1.5 + 4 * collaborators[index].together / selected.mostTogether,
    });
    line.classList.toggle("active", index === state.activeCollaborator);
    line.addEventListener("click", () => showSharedProjects(index));
  }
  collaborators.forEach((collaborator, index) =>
    svgElement("circle", { cx: points[index].x, cy: points[index].y, r: 4.5, fill: strengthColour(collaborator.together) }));

  svgElement("circle", { cx: from.x, cy: from.y, r: 7, class: "selected" });
  addLabel(from.x - 12, from.y + 5, selected.name, { class: "selected", "text-anchor": "end" });   // always placed first
  collaborators.forEach((collaborator, index) =>
    addLabel(points[index].x + 8, points[index].y + 4, collaborator.name, {}, () => showSharedProjects(index)));
}

function drawHover() {
  const people = state.people;
  const hoveredPerson = state.hoveredPerson;
  if (hoveredPerson < 0) return;
  const point = toScreen(people.px[hoveredPerson], people.py[hoveredPerson]);
  svgElement("circle", { cx: point.x, cy: point.y, r: 9, class: "hover" });
  if (state.selected?.nid !== people.nid[hoveredPerson]) {
    svgElement("text", { x: point.x + 13, y: point.y + 5, class: "hover" }, people.name[hoveredPerson]);
  }
}

export function draw() {
  page.overlay.replaceChildren();
  placedLabelBoxes = [];
  if (!state.people) return;
  if (state.selected) drawCollaborations();
  else drawTopLabels();
  drawHover();
}