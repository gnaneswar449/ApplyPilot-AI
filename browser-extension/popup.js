const packetInput = document.getElementById("packet");
const statusBox = document.getElementById("status");

document.getElementById("paste").addEventListener("click", async () => {
  try {
    packetInput.value = await navigator.clipboard.readText();
    statusBox.textContent = "Packet loaded. Check it, then choose Fill current page.";
  } catch {
    statusBox.textContent = "Clipboard access failed. Paste the packet into the box manually.";
  }
});

document.getElementById("fill").addEventListener("click", async () => {
  let packet;
  try {
    packet = JSON.parse(packetInput.value);
    if (!packet || typeof packet !== "object" || Array.isArray(packet)) throw new Error("Expected a JSON object.");
  } catch (error) {
    statusBox.textContent = error.message || "Paste a valid packet JSON object.";
    return;
  }

  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab?.id || !tab.url || !/^https?:/.test(tab.url)) {
    statusBox.textContent = "Open the employer's application page in a regular browser tab first.";
    return;
  }

  try {
    const [result] = await chrome.scripting.executeScript({
      target: { tabId: tab.id },
      func: fillRecognizedBlankFields,
      args: [packet],
    });
    statusBox.textContent = `Filled ${result.result.filled} blank field(s). Skipped ${result.result.skipped} unknown, sensitive, or already-filled field(s). Review all changes and submit yourself.`;
  } catch {
    statusBox.textContent = "The current page blocked the assistant. You can still copy values from your ApplyPilot packet.";
  }
});

function fillRecognizedBlankFields(packet) {
  const normalize = (value) => String(value || "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
  const profile = packet.profile && typeof packet.profile === "object" ? packet.profile : {};
  const answers = packet.form_answers && typeof packet.form_answers === "object" ? packet.form_answers : {};
  const fullName = profile.full_name || packet.full_name || "";
  const nameParts = String(fullName).trim().split(/\s+/).filter(Boolean);
  const data = {
    first_name: profile.first_name || nameParts[0] || "",
    last_name: profile.last_name || nameParts.slice(1).join(" "),
    full_name: fullName,
    email: packet.email || profile.email || "",
    phone: profile.phone || "",
    location: profile.location || "",
    summary: profile.summary || "",
    cover_letter: packet.cover_letter || "",
    linkedin: profile.linkedin_url || "",
    website: profile.website || "",
    ...answers,
  };
  const sensitive = /password|social security|\bssn\b|date of birth|birth date|gender|race|ethnicity|disability|veteran|signature|consent|authorization to work|sponsorship|salary expectation|desired salary/;
  let filled = 0;
  let skipped = 0;

  function valueFor(labels) {
    const label = normalize(labels.join(" "));
    if (!label || sensitive.test(label)) return "";
    const exact = Object.entries(answers).find(([key]) => normalize(key) === label);
    if (exact && exact[1] != null && typeof exact[1] !== "object") return String(exact[1]);
    if (/first name|given name/.test(label)) return String(data.first_name || "");
    if (/last name|family name|surname/.test(label)) return String(data.last_name || "");
    if (/full name|your name|applicant name/.test(label)) return String(data.full_name || "");
    if (/e mail|email/.test(label)) return String(data.email || "");
    if (/phone|mobile|telephone/.test(label)) return String(data.phone || "");
    if (/cover letter|letter to the hiring|message to the hiring/.test(label)) return String(data.cover_letter || "");
    if (/linkedin/.test(label)) return String(data.linkedin || "");
    if (/portfolio|personal website|website url/.test(label)) return String(data.website || "");
    if (/city|location|address/.test(label)) return String(data.location || "");
    if (/summary|about you|professional profile/.test(label)) return String(data.summary || "");
    return "";
  }

  const controls = [...document.querySelectorAll("input, textarea, select")];
  for (const control of controls) {
    const type = (control.getAttribute("type") || "text").toLowerCase();
    if (["hidden", "password", "file", "checkbox", "radio", "submit", "button", "reset", "date"].includes(type)) {
      skipped += 1;
      continue;
    }
    if (control.disabled || control.readOnly || String(control.value || "").trim()) {
      skipped += 1;
      continue;
    }
    const labels = [
      control.getAttribute("aria-label"),
      control.getAttribute("placeholder"),
      control.getAttribute("name"),
      control.id,
      control.labels ? [...control.labels].map((label) => label.innerText || label.textContent).join(" ") : "",
      control.closest("label")?.innerText || control.closest("label")?.textContent,
    ].filter(Boolean).map(String);
    const answer = valueFor(labels);
    if (!answer) {
      skipped += 1;
      continue;
    }
    if (control instanceof HTMLSelectElement) {
      const option = [...control.options].find((item) => normalize(item.text) === normalize(answer) || normalize(item.value) === normalize(answer));
      if (!option) {
        skipped += 1;
        continue;
      }
      control.value = option.value;
    } else {
      const prototype = control instanceof HTMLTextAreaElement ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
      const setter = Object.getOwnPropertyDescriptor(prototype, "value")?.set;
      if (setter) setter.call(control, answer);
      else control.value = answer;
    }
    control.dispatchEvent(new Event("input", { bubbles: true }));
    control.dispatchEvent(new Event("change", { bubbles: true }));
    filled += 1;
  }
  return { filled, skipped };
}
