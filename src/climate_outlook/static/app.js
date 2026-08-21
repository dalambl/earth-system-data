const app = document.querySelector("#app");
const params = new URLSearchParams(location.search);
const tab = params.get("tab") || "forecasts";
const region = params.get("region") || (tab === "europe" ? "europe" : "north-america");
const forecastTab = region === "europe" ? "europe" : "forecasts";

const escapeHtml = (value) => String(value)
  .replaceAll("&", "&amp;")
  .replaceAll("<", "&lt;")
  .replaceAll(">", "&gt;")
  .replaceAll('"', "&quot;");

const link = (values) => `?${new URLSearchParams(values)}`;
const forecastLink = (values) => link({ tab: forecastTab, region, ...values });

const sourceCard = (source) => `
  <article class="source-card">
    <p class="eyebrow">${escapeHtml(source.provider)}</p>
    <h2>${escapeHtml(source.name)}</h2>
    <p>${escapeHtml(source.description)}</p>
    <dl>
      <dt>Status</dt><dd>${escapeHtml(source.status)}</dd>
      <dt>Resolution</dt><dd>${escapeHtml(source.native_resolution)}; delivered at ${escapeHtml(source.delivery_resolution)}</dd>
      <dt>Cadence / horizon</dt><dd>${escapeHtml(source.cadence)} · ${escapeHtml(source.horizon)}</dd>
      <dt>Ensemble</dt><dd>${escapeHtml(source.ensemble)}</dd>
      <dt>Map construction</dt><dd>${escapeHtml(source.aggregation)}</dd>
      <dt>Mean anomaly</dt><dd>${escapeHtml(source.mean_anomaly)}</dd>
      <dt>Probability</dt><dd>${escapeHtml(source.probability)}</dd>
      <dt>Member agreement</dt><dd>${escapeHtml(source.agreement)}</dd>
      <dt>Wind</dt><dd>${escapeHtml(source.wind)}</dd>
      <dt>Climatology</dt><dd>${escapeHtml(source.climatology)}</dd>
      <dt>Climatology definition</dt><dd>${escapeHtml(source.climatology_definition)}</dd>
      <dt>Variables</dt><dd>${source.available_variables.length ? source.available_variables.map(escapeHtml).join(", ") : "Recorded from the latest local CDS request."}</dd>
    </dl>
    <p class="links"><a href="${escapeHtml(source.source_url)}">Data source</a> <a href="${escapeHtml(source.documentation_url)}">Documentation</a></p>
  </article>`;

const renderSources = (catalog) => {
  app.innerHTML = `
    <section class="intro">
      <p class="eyebrow">Catalog</p>
      <h1>Forecast sources</h1>
      <p>Source metadata and the exact method used to turn ensemble information into local maps.</p>
    </section>
    <section class="source-grid">${catalog.sources.map(sourceCard).join("")}</section>`;
};

const renderForecasts = (catalog) => {
  const variable = params.get("variable") || "temperature";
  const view = params.get("view") || "anomaly";
  const regionName = region === "europe" ? "Europe" : "North America";
  const variableArtifacts = catalog.artifacts.filter(
    (artifact) => artifact.region === region && artifact.variable === variable,
  );
  const issueMonths = [...new Set(variableArtifacts.map((artifact) => artifact.issue_month))]
    .sort()
    .reverse();
  const europeIssue = [...issueMonths].sort((left, right) => {
    const sourceCount = (issueMonth) => new Set(
      variableArtifacts
        .filter((artifact) => artifact.issue_month === issueMonth)
        .map((artifact) => artifact.source_id),
    ).size;
    return sourceCount(right) - sourceCount(left) || right.localeCompare(left);
  })[0];
  const issuesForView = issueMonths.filter((item) => variableArtifacts.some(
    (artifact) => artifact.issue_month === item && artifact.view === view,
  ));
  const issue = params.get("issue") || issuesForView[0] || (region === "europe" ? europeIssue : issueMonths[0]);
  const issueArtifacts = variableArtifacts.filter((artifact) => artifact.issue_month === issue);
  const viewMonths = [...new Set(
    issueArtifacts
      .filter((artifact) => artifact.view === view)
      .map((artifact) => artifact.valid_month),
  )].sort();
  const month = params.get("month") || viewMonths[0];
  const artifacts = issueArtifacts.filter(
    (artifact) => artifact.valid_month === month && artifact.view === view,
  );
  const title = variable === "temperature" ? "Temperature" : "Precipitation";
  const issueLinks = issueMonths.map((item) => `<a class="${item === issue ? "selected" : ""}" href="${forecastLink({ variable, issue: item, view })}">${item}</a>`).join("");
  const pageLinks = viewMonths.map((item) => `<a class="${item === month ? "selected" : ""}" href="${forecastLink({ variable, issue, month: item, view })}">${item}</a>`).join("");
  const viewLinks = ["forecast", "anomaly", "probability", "agreement", "wind"].map((item) => {
    const label = item === "forecast" ? "Mean forecast" : item === "anomaly" ? "Mean anomaly" : item === "probability" ? "Probability" : item === "agreement" ? "Member agreement" : "Mean anomaly + wind";
    const targetIssue = issueArtifacts.some((artifact) => artifact.view === item)
      ? issue
      : issueMonths.find((candidate) => variableArtifacts.some(
        (artifact) => artifact.issue_month === candidate && artifact.view === item,
      )) || issue;
    const targetMonths = variableArtifacts
      .filter((artifact) => artifact.issue_month === targetIssue)
      .filter((artifact) => artifact.view === item)
      .map((artifact) => artifact.valid_month);
    const targetMonth = targetMonths.includes(month) ? month : targetMonths.sort()[0] || month;
    return `<a class="${item === view ? "selected" : ""}" href="${forecastLink({ variable, issue: targetIssue, month: targetMonth, view: item })}">${label}</a>`;
  }).join("");
  const artifactBySource = new Map(artifacts.map((artifact) => [artifact.source_id, artifact]));
  const displayedSources = view === "forecast"
    ? catalog.sources.filter((source) => artifactBySource.has(source.id))
    : catalog.sources;
  const cards = displayedSources.map((source) => {
    const artifact = artifactBySource.get(source.id);
    if (!artifact) {
      const latestSourceIssue = variableArtifacts
        .filter((item) => item.source_id === source.id)
        .map((item) => item.issue_month)
        .sort()
        .at(-1);
      const availability = latestSourceIssue && issue > latestSourceIssue
        ? `Awaiting provider publication for ${escapeHtml(issue)}.`
        : `No ${escapeHtml(view)} map is installed for ${escapeHtml(month || "this month")}.`;
      return `<article class="map-card unavailable">
        <div><p class="eyebrow">${escapeHtml(source.provider)}</p><h2>${escapeHtml(source.name)}</h2></div>
        <p>${availability}</p>
        <p>${escapeHtml(source.status)}</p>
        <p class="muted">${escapeHtml(source.member_treatment)}</p>
        <p><a href="${link({ tab: "sources" })}">View source details</a></p>
      </article>`;
    }
    return `<article class="map-card">
      <div><p class="eyebrow">${escapeHtml(source.provider)}</p><h2>${escapeHtml(source.name)}</h2></div>
      <img src="${escapeHtml(artifact.path)}" alt="${escapeHtml(title)} forecast map from ${escapeHtml(source.name)} for ${escapeHtml(month)}">
      <p>${escapeHtml(artifact.member_treatment)}</p>
      <p class="muted">Issued: ${escapeHtml(artifact.issue_month)} · Run: ${escapeHtml(artifact.initialization)} · Climatology: ${escapeHtml(artifact.climatology)}</p>
    </article>`;
  }).join("");
  app.innerHTML = `
    <section class="intro">
      <p class="eyebrow">Latest local refresh: ${new Date(catalog.generated_at).toLocaleString()}</p>
      <h1>${regionName} ${title.toLowerCase()} forecasts</h1>
      <p>Compare climate forecasts for one issue time and valid period.</p>
    </section>
    <nav class="subnav" aria-label="Forecast variable">
      <div class="control-label"><strong>Variable</strong><span>Choose the quantity being forecast: 2 m air temperature or precipitation rate.</span></div>
      <a class="${variable === "temperature" ? "selected" : ""}" href="${forecastLink({ variable: "temperature", issue, view })}">Temperature</a>
      <a class="${variable === "precipitation" ? "selected" : ""}" href="${forecastLink({ variable: "precipitation", issue, view })}">Precipitation</a>
    </nav>
    <nav class="subnav months" aria-label="Forecast issue month">
      <div class="control-label"><strong>Issue month</strong><span>Select the forecast release year and month.</span></div>
      <select aria-label="Issue year and month" onchange="location.href=this.value">${issueMonths.map((item) => `<option value="${forecastLink({ variable, issue: item, view })}" ${item === issue ? "selected" : ""}>${item}</option>`).join("")}</select>
      ${issueLinks || "No locally refreshed issues yet."}
    </nav>
    <nav class="subnav months" aria-label="Valid month">
      <div class="control-label"><strong>Valid month</strong><span>The calendar month the forecast describes. Some products, such as CFSv2 probability, cover only the next month.</span></div>
      ${pageLinks || "No locally refreshed maps yet."}
    </nav>
    <nav class="subnav" aria-label="Forecast view">${viewLinks}</nav>
    ${view === "probability" ? `<p class="probability-note"><strong>Reading probability:</strong> the sign gives the direction, not a negative chance: +70% means 70% above normal; −70% means 70% below normal. For CFSv2, 0 (gray) means near normal is most likely; other sources show the share of members above or below model climate.</p>` : ""}
    <section class="map-grid">${cards || `<p class="empty">No locally refreshed maps are available yet.</p>`}</section>`;
};

fetch("catalog.json")
  .then((response) => response.json())
  .then((catalog) => {
    document.querySelector(`[data-tab="${tab}"]`).classList.add("selected");
    if (tab === "sources") renderSources(catalog);
    else renderForecasts(catalog);
  })
  .catch((error) => {
    app.innerHTML = `<p class="empty">Unable to load the local catalog: ${escapeHtml(error.message)}</p>`;
  });
