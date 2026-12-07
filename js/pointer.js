// Hover and click on the map: the nearest person to the pointer (within a radius) is the one picked.
import { PICK_RADIUS_SCREEN_PIXELS } from "./settings.js";
import { state, viewer, viewport } from "./state.js";
import { draw } from "./draw.js";
import { selectPerson } from "./selection.js";

function personNear(screenPosition) {
  const people = state.people;
  const point = viewport().viewerElementToImageCoordinates(screenPosition);
  const radius = PICK_RADIUS_SCREEN_PIXELS / viewport().viewportToImageZoom(viewport().getZoom());
  let nearestPerson = -1;
  let nearestDistanceSquared = radius * radius;
  for (let personIndex = 0; personIndex < people.px.length; personIndex++) {
    const deltaX = people.px[personIndex] - point.x;
    const deltaY = people.py[personIndex] - point.y;
    const distanceSquared = deltaX * deltaX + deltaY * deltaY;
    if (distanceSquared < nearestDistanceSquared) {
      nearestDistanceSquared = distanceSquared;
      nearestPerson = personIndex;
    }
  }
  return nearestPerson;
}

export function updateHover(screenPosition) {
  const personIndex = state.people && screenPosition ? personNear(screenPosition) : -1;
  if (personIndex === state.hoveredPerson) return;
  state.hoveredPerson = personIndex;
  viewer.canvas.style.cursor = personIndex >= 0 ? "pointer" : "";
  draw();
}

export function pickClickedPerson(event) {
  if (!event.quick || !state.people) return;           // ignore drags
  const personIndex = personNear(event.position);
  if (personIndex >= 0) selectPerson(personIndex);
}