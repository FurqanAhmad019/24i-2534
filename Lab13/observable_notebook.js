// ===== Cell 1: setup =====
import vegaEmbed from "npm:vega-embed";

async function draw(spec) {
  const box = document.createElement("div");
  await vegaEmbed(box, spec);
  return box;
}

// ===== Cell 2: load data (attach air_quality.csv to the notebook first) =====
const raw = await FileAttachment("air_quality.csv").csv({typed: true});

// ===== Cell 3: clean rows (ISO date strings, pm25 null when missing) =====
const data = raw.map(d => ({
  ...d,
  date: d.date instanceof Date ? d.date.toISOString().slice(0, 10) : String(d.date),
  pm25: (d.pm25 === null || d.pm25 === "" || Number.isNaN(d.pm25)) ? null : +d.pm25
}));

// ===== Cell 4: station dropdown =====
const stations = [...new Set(data.map(d => d.station))].sort();
const station = view(Inputs.select(stations, {label: "Station"}));

// ===== Cell 5: alert-limit slider (30 to 150, starts at 75) =====
const limit = view(Inputs.range([30, 150], {label: "Alert limit", step: 1, value: 75}));

// ===== Cell 6: derived data (reacts to both controls) =====
const selected = data.filter(d => d.station === station && d.pm25 !== null);
const aboveDays = selected.filter(d => d.pm25 > limit);
const missingRows = data.filter(d => d.station === station && d.pm25 === null);

// ===== Cell 7: line chart =====
display(await draw({
  "$schema": "https://vega.github.io/schema/vega-lite/v6.json",
  "title": `${station}: daily PM2.5 (alert limit ${limit})`,
  "width": 700,
  "height": 300,
  "layer": [
    {
      "data": {"values": selected},
      "mark": {"type": "line", "point": true, "color": "steelblue"},
      "encoding": {
        "x": {"field": "date", "type": "temporal", "title": "Date"},
        "y": {"field": "pm25", "type": "quantitative", "title": "PM2.5"},
        "tooltip": [
          {"field": "date", "type": "temporal"},
          {"field": "pm25", "type": "quantitative"},
          {"field": "temperature_c", "type": "quantitative"},
          {"field": "wind_speed_kmh", "type": "quantitative"}
        ]
      }
    },
    {
      "data": {"values": [{"limit": limit}]},
      "mark": {"type": "rule", "color": "red", "strokeDash": [6, 4], "strokeWidth": 2},
      "encoding": {"y": {"field": "limit", "type": "quantitative"}}
    }
  ]
}));

// ===== Cell 8: number of days above the limit =====
display(html`<h3>Days above ${limit}: ${aboveDays.length} (out of ${selected.length} valid readings)</h3>`);

// ===== Cell 9: table of days above the limit =====
display(Inputs.table(aboveDays, {columns: ["date", "station", "pm25", "temperature_c", "wind_speed_kmh"]}));

// ===== Cell 10: table of missing readings for the selected station =====
display(html`<h3>Missing PM2.5 readings for ${station}: ${missingRows.length}</h3>`);
display(Inputs.table(missingRows, {columns: ["date", "station", "pm25", "temperature_c", "wind_speed_kmh"]}));
