// Scroll-driven article: the step in the middle of the screen tells the map what to show.
import { siteDataReady } from "./app.js";
import { clearSelection, selectPerson } from "./selection.js";
import { state, viewport } from "./state.js";

const MIDDLE_OF_SCREEN = "-45% 0px -45% 0px";   // a step counts as "current" when it crosses the middle
const PERSON_VIEW_PADDING = 0.15;               // space around a person and their collaborators

async function showPersonWithCollaborators(personIndex) {
  await selectPerson(personIndex);
  const person = state.selected;
  if (!person || person.nid !== state.people.nid[personIndex]) return;   // another step took over meanwhile
  const everyone = [person, ...person.collaborators];
  const minX = Math.min(...everyone.map(point => point.px)), maxX = Math.max(...everyone.map(point => point.px));
  const minY = Math.min(...everyone.map(point => point.py)), maxY = Math.max(...everyone.map(point => point.py));
  const padding = PERSON_VIEW_PADDING * Math.max(maxX - minX, maxY - minY, 200);
  viewport().fitBounds(viewport().imageToViewportRectangle(
    minX - padding, minY - padding, maxX - minX + 2 * padding, maxY - minY + 2 * padding));
}

function showStep(step) {
  document.querySelectorAll(".step.active").forEach(activeStep => activeStep.classList.remove("active"));
  step.classList.add("active");

  const { person, area } = step.dataset;
  const personIndex = person ? state.people.nid.indexOf(Number(person)) : -1;
  if (personIndex >= 0) return showPersonWithCollaborators(personIndex);
  clearSelection();
  if (area) {
    const [x, y, width, height] = area.split(",").map(Number);
    viewport().fitBounds(new OpenSeadragon.Rect(x, y, width, height));
  } else {
    viewport().goHome();
  }
}

await siteDataReady;
const stepObserver = new IntersectionObserver(
  entries => entries.filter(entry => entry.isIntersecting).forEach(entry => showStep(entry.target)),
  { rootMargin: MIDDLE_OF_SCREEN });
document.querySelectorAll(".step").forEach(step => stepObserver.observe(step));

showStep(document.querySelector(".step"));          // the opening step is active before any scrolling