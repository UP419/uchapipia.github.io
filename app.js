async function loadResume() {
  const response = await fetch("./data/resume.json");
  if (!response.ok) throw new Error("Could not load resume.json");
  const resume = await response.json();

  const setText = (selector, value) => {
    const node = document.querySelector(selector);
    if (node) node.textContent = value || "";
  };
  const escapeHTML = value => String(value ?? "").replace(/[&<>"']/g, ch => ({
    "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"
  }[ch]));

  setText("#name", resume.name);
  setText("#headline", resume.headline);
  setText("#location", resume.location);
  setText("#email", resume.email);
  setText("#phone", resume.phone);

  const emailLink = document.querySelector("#email-link");
  if (emailLink) emailLink.href = `mailto:${resume.email}`;
  const phoneLink = document.querySelector("#phone-link");
  if (phoneLink && resume.phone) phoneLink.href = `tel:${resume.phone.replace(/[^\d+]/g, "")}`;

  document.querySelector("#experience").innerHTML = resume.experience.map(job => `
    <article class="job">
      <div class="date">${escapeHTML(job.period)}</div>
      <div>
        <h3>${escapeHTML(job.company)}</h3>
        <div class="position">${escapeHTML(job.position)}</div>
        <ul>${job.highlights.map(item => `<li>${escapeHTML(item)}</li>`).join("")}</ul>
      </div>
    </article>`).join("");

  document.querySelector("#skills").innerHTML = Object.entries(resume.skills).map(([group, items]) => `
    <div class="skill-group"><h3>${escapeHTML(group)}</h3><p>${items.map(escapeHTML).join(", ")}</p></div>
  `).join("");

  document.querySelector("#projects").innerHTML = resume.projects.map(project => `
    <article class="project">
      <h3>${escapeHTML(project.name)}</h3>
      <p>${escapeHTML(project.description)}</p>
      <div class="stack">${project.stack.map(escapeHTML).join(" · ")}</div>
    </article>`).join("");

  document.querySelector("#education").innerHTML = resume.education.map(item => `
    <div class="school"><h3>${escapeHTML(item.institution)}</h3>
    <p>${escapeHTML(item.qualification)}</p><small>${escapeHTML(item.period)}</small></div>
  `).join("");

  document.querySelector("#achievement").innerHTML = resume.achievements.map(item => `
    <div class="highlight"><div><h3>${escapeHTML(item.title)}</h3>
    <p>${escapeHTML(item.description)}</p></div><span class="label">Achievement</span></div>
  `).join("");
}

loadResume().catch(error => {
  console.error(error);
  const status = document.querySelector("#load-error");
  if (status) status.hidden = false;
});
