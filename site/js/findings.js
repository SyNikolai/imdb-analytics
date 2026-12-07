// Fills the article's live numbers and tables from findings.json, so the text never goes stale.
import { siteDataReady } from "./app.js";
import { htmlElement } from "./panel.js";
import { selectPerson } from "./selection.js";
import { state } from "./state.js";

function valueAt(findings, path) {
  return path.split(".").reduce((value, key) => value?.[key], findings);
}

function formatValue(value) {
  if (Array.isArray(value)) return value.join(", ");
  if (typeof value === "number") return value.toLocaleString("en");
  return value ?? "";
}

function personLink(name, nid) {
  // people on the map open beside the text; everyone else links to IMDb
  const personIndex = state.people.nid.indexOf(nid);
  const link = htmlElement("a", name);
  if (personIndex < 0) {
    link.href = `https://www.imdb.com/name/nm${String(nid).padStart(7, "0")}/`;
    link.target = "_blank";
    return link;
  }
  link.href = `map.html?person=${nid}`;
  link.addEventListener("click", event => {
    event.preventDefault();
    selectPerson(personIndex, true);
  });
  return link;
}

function fillTable(container, rows) {
  const shownRows = rows.slice(0, Number(container.dataset.rows) || rows.length);
  const columns = Object.keys(shownRows[0] ?? {}).filter(column => column !== "nid");
  const table = htmlElement("table");
  table.insertRow().append(...columns.map(column => htmlElement("th", column.replaceAll("_", " "))));
  for (const row of shownRows) {
    const tableRow = table.insertRow();
    for (const column of columns) {
      const cell = tableRow.insertCell();
      if (column === "name" && row.nid !== undefined) cell.append(personLink(row.name, row.nid));
      else cell.textContent = formatValue(row[column]);
    }
  }
  container.replaceChildren(table);
}

const response = await fetch("findings.json");
if (response.ok) {
  const findings = await response.json();
  await siteDataReady;
  document.querySelectorAll("[data-value]").forEach(element => {
    element.textContent = formatValue(valueAt(findings, element.dataset.value));
  });
  document.querySelectorAll(".findings-table[data-list]").forEach(container => {
    fillTable(container, valueAt(findings, container.dataset.list) ?? []);
  });
}