// Review-queue UI: fetch triage for every ticket, let a human edit the reply and
// approve/reject. Intentionally minimal — functional over fancy.

async function loadQueue() {
  const res = await fetch("/triage/all");
  const items = await res.json();
  document.getElementById("loading").style.display = "none";
  const queue = document.getElementById("queue");
  queue.innerHTML = "";
  for (const { ticket, triage } of items) {
    queue.appendChild(renderCard(ticket, triage));
  }
}

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}

function renderCard(ticket, triage) {
  const card = el("div", "card");

  const row = el("div", "row");
  const left = el("div");
  left.appendChild(el("strong", null, ticket.subject || "(no subject)"));
  left.appendChild(el("div", "meta", `${ticket.id} · ${ticket.channel} · ${ticket.from}`));
  row.appendChild(left);

  const badges = el("div");
  badges.appendChild(el("span", "badge cat", triage.category));
  badges.appendChild(document.createTextNode(" "));
  badges.appendChild(el("span", `badge pri-${triage.priority}`, triage.priority));
  if (triage.escalate) {
    badges.appendChild(document.createTextNode(" "));
    badges.appendChild(el("span", "badge esc", "escalate"));
  }
  row.appendChild(badges);
  card.appendChild(row);

  card.appendChild(el("div", "summary", triage.summary));
  card.appendChild(el("div", "meta",
    "body: " + (ticket.body ? ticket.body.slice(0, 160) : "(empty)")));
  card.appendChild(el("div", "meta conf", "confidence: " + triage.confidence));

  const ta = el("textarea");
  ta.value = triage.suggested_reply;
  card.appendChild(ta);

  const actions = el("div");
  const approve = el("button", "approve", "Approve");
  const reject = el("button", "reject", "Reject");
  const status = el("span", "status");
  approve.onclick = () => sendReview(ticket.id, "approved", ta.value, status);
  reject.onclick = () => sendReview(ticket.id, "rejected", ta.value, status);
  actions.appendChild(approve);
  actions.appendChild(document.createTextNode(" "));
  actions.appendChild(reject);
  actions.appendChild(status);
  card.appendChild(actions);

  return card;
}

async function sendReview(id, statusValue, reply, statusEl) {
  await fetch("/review", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ id, status: statusValue, reply }),
  });
  statusEl.textContent = " ✓ " + statusValue;
}

loadQueue();
