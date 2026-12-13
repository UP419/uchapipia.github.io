async function loadResume() {
  const [response, aboutResponse] = await Promise.all([
    fetch("./data/resume.json"),
    fetch("./data/about.md")
  ]);
  if (!response.ok) throw new Error("Could not load resume.json");
  if (!aboutResponse.ok) throw new Error("Could not load data/about.md");
  const [resume, aboutText] = await Promise.all([response.json(), aboutResponse.text()]);

  const setText = (selector, value) => {
    const node = document.querySelector(selector);
    if (node) node.textContent = value || "";
  };
  const phoneLink = document.querySelector("#phone-link");
  const aboutContainer = document.querySelector("#about-text");
  aboutText.trim().split(/\n\s*\n/).forEach(block => {
    const lines = block.split("\n").map(line => line.trim()).filter(Boolean);
    if (!lines.length) return;
    if (lines.every(line => line.startsWith("- "))) {
      const list = document.createElement("ul");
      lines.forEach(line => {
        const item = document.createElement("li");
        item.textContent = line.slice(2);
        list.append(item);
      });
      aboutContainer.append(list);
    } else {
      const paragraph = document.createElement("p");
      paragraph.textContent = lines.join(" ");
      aboutContainer.append(paragraph);
    }
  });
  const escapeHTML = value => String(value ?? "").replace(/[&<>"']/g, ch => ({
    "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"
  }[ch]));

  setText("#name", resume.name);
  setText("#headline", resume.headline);
  setText("#headline-label", resume.headline.split(/[|·]/)[0].trim());
  setText("#location", resume.location);
  setText("#email", resume.email);
  setText("#brand", resume.name);
  setText("#contact-text", resume.contact_message || "");
  setText("#footer-location", resume.location);
  setText("#copyright", `© ${new Date().getFullYear()} ${resume.name}`);
  document.title = `${resume.name} — ${resume.headline}`;
  document.querySelector('meta[name="description"]').content = `${resume.name} — ${resume.headline}`;

  const cvUrl = `./${resume.source}`;
  document.querySelectorAll("#cv-download, #cv-view").forEach(link => link.href = cvUrl);

  const emailLink = document.querySelector("#email-link");
  if (emailLink && resume.email) emailLink.href = `mailto:${resume.email}`;
  if (phoneLink && resume.phone) {
    phoneLink.href = `tel:${resume.phone.replace(/[^\d+]/g, "")}`;
    phoneLink.textContent = resume.phone;
  } else if (phoneLink) {
    phoneLink.hidden = true;
  }
  const footerEmail = document.querySelector("#email-link-footer");
  if (footerEmail && resume.email) {
    footerEmail.href = `mailto:${resume.email}`;
    footerEmail.textContent = resume.email;
  }

  const experienceYears = resume.experience_years;
  const skillNames = Object.values(resume.skills).flat();
  const featuredSkills = skillNames.filter(skill => /java|node\.js/i.test(skill)).slice(0, 2);
  const achievement = resume.achievements[0]?.title || "";
  document.querySelector("#meta").innerHTML = [
    experienceYears ? `<span><strong>${escapeHTML(experienceYears)}</strong> EXPERIENCE</span>` : "",
    featuredSkills.length ? `<span><strong>${featuredSkills.map(escapeHTML).join(" & ")}</strong></span>` : "",
    achievement ? `<span><strong>${escapeHTML(achievement)}</strong></span>` : "",
    resume.email ? `<span>${escapeHTML(resume.email)}</span>` : ""
  ].filter(Boolean).join("");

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
