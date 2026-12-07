// The side panel: who is selected, their collaborators, and the projects shared with one of them.
import { page, state } from "./state.js";
import { draw } from "./draw.js";

export function htmlElement(tag, text, className) {
  const element = document.createElement(tag);
  if (text !== undefined) element.textContent = text;
  if (className) element.className = className;
  return element;
}

function imdbLink(nid, text) {
  const link = htmlElement("a", text);
  link.href = `https://www.imdb.com/name/nm${String(nid).padStart(7, "0")}/`;
  link.target = "_blank";
  return link;
}

export function clearDetails(collaboratorsMessage = "") {
  page.legend.hidden = true;
  page.projects.replaceChildren();
  page.collaborators.textContent = collaboratorsMessage;
}

export function showPersonInfo(personIndex) {
  const people = state.people;
  page.info.replaceChildren(
    htmlElement("b", people.name[personIndex]), htmlElement("br"),
    `${people.titles[personIndex]} titles · `, imdbLink(people.nid[personIndex], "IMDb page"),
    htmlElement("br"), "Esc to clear");
}

export function showCollaboratorTable() {
  const selected = state.selected;
  if (selected.collaborators.length === 0) {
    page.collaborators.textContent = "No collaborators found.";
    return;
  }
  page.legendStrongest.textContent = `${selected.mostTogether} projects`;
  page.legend.hidden = false;

  const table = htmlElement("table");
  table.insertRow().append(htmlElement("th", "Collaborator"), htmlElement("th", "Projects", "count"));
  selected.collaborators.forEach((collaborator, index) => {
    const row = table.insertRow();
    row.className = "row";
    row.dataset.index = index;
    row.append(htmlElement("td", collaborator.name), htmlElement("td", collaborator.together, "count"));
    row.addEventListener("click", () => showSharedProjects(index));
  });
  page.collaborators.replaceChildren(table);
}

export function showSharedProjects(index) {
  state.activeCollaborator = index;
  draw();
  page.collaborators.querySelectorAll("tr.row").forEach(row =>
    row.classList.toggle("active", Number(row.dataset.index) === index));

  const selected = state.selected;
  const collaborator = selected.collaborators[index];
  const titleList = htmlElement("ul");
  for (const [title, year] of collaborator.titles) {
    titleList.append(htmlElement("li", year ? `${title} (${year})` : title));
  }
  const remaining = collaborator.together - collaborator.titles.length;
  page.projects.replaceChildren(
    htmlElement("b", `${selected.name} & ${collaborator.name} · ${collaborator.together} together `),
    imdbLink(collaborator.nid, "(IMDb)"), titleList, remaining > 0 ? `…and ${remaining} more` : "");
}