// RK Hospital - front-end behaviour (vanilla JavaScript)
document.addEventListener("DOMContentLoaded", () => {
  const csrfMeta = document.querySelector('meta[name="csrf-token"]');
  const csrf = csrfMeta ? csrfMeta.content : "";
  const esc = s => String(s).replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));

  // Highlight the active sidebar link
  document.querySelectorAll(".sidebar nav a").forEach(a => {
    if (a.pathname === location.pathname) a.classList.add("active");
  });

  // Flash messages fade out
  document.querySelectorAll(".msg.success").forEach(el => {
    setTimeout(() => { el.style.transition = "opacity .6s"; el.style.opacity = "0"; }, 5000);
  });

  const toast = (text, type) => {
    let box = document.querySelector(".messages");
    if (!box) { box = document.createElement("ul"); box.className = "messages"; document.querySelector("main").prepend(box); }
    const li = document.createElement("li");
    li.className = "msg " + type; li.textContent = text; box.appendChild(li);
    setTimeout(() => li.remove(), 4000);
  };

  // Show selected doctor's availability on the patient registration form
  const doctorSelect = document.getElementById("id_doctor");
  const box = document.getElementById("availability-box");
  if (doctorSelect && box && window.DOCTOR_AVAIL) {
    doctorSelect.addEventListener("change", () => {
      box.textContent = window.DOCTOR_AVAIL[doctorSelect.value] || "Select a doctor to see availability.";
    });
  }

  // Simple table search / filter (works on the page, no reload)
  const filter = document.getElementById("table-filter");
  if (filter) {
    filter.addEventListener("input", () => {
      const q = filter.value.toLowerCase();
      document.querySelectorAll(filter.dataset.target + " tbody tr").forEach(tr => {
        tr.style.display = tr.textContent.toLowerCase().includes(q) ? "" : "none";
      });
    });
  }

  // Confirm before deleting from list pages
  document.querySelectorAll("a[href$='/delete/']").forEach(a => {
    a.addEventListener("click", e => { if (!confirm("Delete this record?")) e.preventDefault(); });
  });

  // Appointment date cannot be in the past
  document.querySelectorAll("input[type=date][name$='date']").forEach(d => {
    d.min = new Date().toISOString().split("T")[0];
  });

  // FETCH + JSON: live patient search (debounced)
  const search = document.getElementById("patient-search");
  if (search) {
    const tbody = document.getElementById("patient-rows");
    const info = document.getElementById("live-info");
    let timer;
    search.addEventListener("input", () => {
      clearTimeout(timer);
      timer = setTimeout(async () => {
        try {
          const res = await fetch(search.dataset.liveUrl + "?q=" + encodeURIComponent(search.value),
                                  { headers: { "X-Requested-With": "XMLHttpRequest" } });
          if (!res.ok) throw new Error("Search failed");
          const data = await res.json();
          info.textContent = data.count + " patient(s) found" + (data.count > 25 ? " (showing first 25)" : "");
          const cols = data.can_delete ? 7 : 6;
          tbody.innerHTML = data.results.length ? data.results.map(p =>
            `<tr><td>${esc(p.name)}</td><td>${esc(p.age)}</td><td>${esc(p.gender)}</td><td>${esc(p.blood_group)}</td>` +
            `<td>${esc(p.phone)}</td><td>${esc(p.address)}</td>` +
            (data.can_delete ? `<td><a href="${data.delete_base}${p.pk}/delete/">Delete</a></td>` : "") + `</tr>`
          ).join("") : `<tr><td colspan="${cols}">No patients found.</td></tr>`;
        } catch (err) { toast("Could not search right now.", "error"); }
      }, 300);
    });
  }

  // FETCH POST with CSRF header: change appointment status without reloading the page
  document.querySelectorAll(".js-status").forEach(btn => {
    btn.addEventListener("click", async () => {
      const verb = btn.dataset.status === "Cancelled" ? "cancel" : "complete";
      if (!confirm("Do you want to " + verb + " this appointment?")) return;
      btn.disabled = true;
      try {
        const body = new FormData();
        body.append("status", btn.dataset.status);
        const res = await fetch(btn.dataset.url, { method: "POST", headers: { "X-CSRFToken": csrf }, body });
        const data = await res.json();
        if (!data.ok) throw new Error(data.error || "Update failed");
        const cell = btn.closest("tr").querySelector("[data-status-cell]");
        cell.textContent = data.label;
        cell.className = "pill " + data.label.toLowerCase();
        toast("Appointment marked " + data.label.toLowerCase() + ".", "success");
      } catch (err) { toast(err.message, "error"); }
      btn.disabled = false;
    });
  });

  // FETCH GET: show booked slots of the chosen doctor / date on the booking forms
  const doc = document.getElementById("id_doctor");
  const day = document.getElementById("id_date") || document.getElementById("id_appointment_date");
  const slotInfo = document.getElementById("slotInfo");
  if (doc && day && slotInfo) {
    const loadSlots = async () => {
      if (!doc.value || !day.value) { slotInfo.textContent = "Choose a doctor and date to see the booked times."; return; }
      try {
        const res = await fetch(`/api/slots/?doctor=${doc.value}&date=${day.value}`);
        const data = await res.json();
        slotInfo.textContent = data.booked.length
          ? "Already booked on this day: " + data.booked.join(", ")
          : "No bookings yet for this doctor on this day.";
      } catch (e) { slotInfo.textContent = ""; }
    };
    doc.addEventListener("change", loadSlots);
    day.addEventListener("change", loadSlots);
    loadSlots();
  }
});
