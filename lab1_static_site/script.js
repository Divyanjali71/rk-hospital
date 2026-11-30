// Lab Program 2 - JavaScript interactivity (10 features, 4 required)
const $ = id => document.getElementById(id);

// 1. Button click + counter update + show/hide section (index.html)
if ($("toggle-more")) {
  $("toggle-more").addEventListener("click", () => {
    const more = $("more"); more.hidden = !more.hidden;
    $("toggle-more").textContent = more.hidden ? "Show more" : "Show less";
  });
  let count = 0;
  $("visit-btn").addEventListener("click", () => { count++; $("visitor-count").textContent = count; });
}

// 2. Search / filter table (services.html)
if ($("search")) {
  $("search").addEventListener("input", e => {
    const q = e.target.value.toLowerCase();
    document.querySelectorAll("#doctor-table tbody tr").forEach(r => {
      r.style.display = r.textContent.toLowerCase().includes(q) ? "" : "none";
    });
  });
}

// 3. Read input values + calculate result (services.html)
if ($("bill-form")) {
  $("bill-form").addEventListener("submit", e => {
    e.preventDefault();
    const days = Number($("days").value), rate = Number($("rate").value);
    if (days < 1 || rate < 1) { $("bill-result").textContent = "Enter positive numbers."; return; }
    const total = days * rate, gst = total * 0.05;
    $("bill-result").textContent = `Room charges: Rs. ${total} + GST Rs. ${gst.toFixed(2)} = Rs. ${(total + gst).toFixed(2)}`;
  });
}

// 4. Validation + add elements dynamically + alert/confirm (contact.html)
if ($("appt-form")) {
  $("date").min = new Date().toISOString().split("T")[0];
  $("msg").addEventListener("input", () => { $("chars").textContent = `(${$("msg").value.length}/100)`; });
  $("appt-form").addEventListener("submit", e => {
    e.preventDefault();
    const errors = [];
    ["name", "phone", "date"].forEach(id => $(id).classList.remove("invalid"));
    if ($("name").value.trim().length < 3) { errors.push("Name must have at least 3 letters."); $("name").classList.add("invalid"); }
    if (!/^\d{10}$/.test($("phone").value)) { errors.push("Mobile must be 10 digits."); $("phone").classList.add("invalid"); }
    if (!$("dept").value) errors.push("Select a department.");
    if (!$("date").value) { errors.push("Choose a date."); $("date").classList.add("invalid"); }
    if (errors.length) { $("form-status").style.color = "#b3261e"; $("form-status").textContent = errors.join(" "); return; }
    if (!confirm("Confirm this appointment?")) return;
    const li = document.createElement("li");
    li.textContent = `${$("name").value} - ${$("dept").value} on ${$("date").value} `;
    const del = document.createElement("button"); del.textContent = "Remove"; del.className = "btn";
    del.onclick = () => li.remove();
    li.appendChild(del); $("appointments").appendChild(li);
    $("form-status").style.color = "#0b2150"; $("form-status").textContent = "Appointment requested!";
    alert("Thank you! We will call you on " + $("phone").value);
    $("appt-form").reset(); $("chars").textContent = "(0/100)";
  });
}
